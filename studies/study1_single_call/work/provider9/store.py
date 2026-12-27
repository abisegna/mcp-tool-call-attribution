"""Phase 9 provider prototype (NOT part of MCP): attempts and non-idempotent effects in one SQLite database.
Invariant: an effect row is written in the same transaction that sets the attempt to COMMITTED, and only from PENDING;
FINAL_NO_EFFECT is set only from PENDING. So a final negative can never be followed by a write of that attempt."""
import fcntl, hashlib, json, os, sqlite3, time

def digest(tool, arguments):
    return hashlib.sha256(json.dumps({"name": tool, "arguments": arguments or {}}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

class Store:
    def __init__(self, path, event=lambda name, **kw: None):
        self.path, self.event = str(path), event
        self.lock = open(self.path + ".lock", "w"); fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)   # single writer process
        self.db = sqlite3.connect(self.path, isolation_level=None, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL"); self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS attempts(attempt_id TEXT PRIMARY KEY, operation_id TEXT, tool TEXT, request_digest TEXT, state TEXT, "
                        "cancel_accepted INTEGER DEFAULT 0, effect_id INTEGER, created REAL, decided REAL, closed_by TEXT)")
        self.db.execute("CREATE TABLE IF NOT EXISTS effects(effect_id INTEGER PRIMARY KEY AUTOINCREMENT, operation_id TEXT, attempt_id TEXT, tool TEXT, request_digest TEXT, written_at REAL)")
        # recovery: the lock proves that no worker of an earlier process is alive, so an open attempt can no longer write
        n = self.db.execute("UPDATE attempts SET state='FINAL_NO_EFFECT', decided=?, closed_by='recovery' WHERE state='PENDING'", (time.time(),)).rowcount
        if n: self.event("recovered_open_attempts", count=n)

    def open_attempt(self, attempt, operation, tool, request_digest):
        self.db.execute("INSERT INTO attempts(attempt_id, operation_id, tool, request_digest, state, created) VALUES(?,?,?,?, 'PENDING', ?)",
                        (attempt, operation, tool, request_digest, time.time()))

    def accept_cancel(self, attempt):
        self.db.execute("UPDATE attempts SET cancel_accepted=1 WHERE attempt_id=?", (attempt,))

    def apply_cancel(self, attempt):
        self.db.execute("BEGIN IMMEDIATE")
        n = self.db.execute("UPDATE attempts SET state='FINAL_NO_EFFECT', decided=?, closed_by='cancel' WHERE attempt_id=? AND state='PENDING'", (time.time(), attempt)).rowcount
        self.db.execute("COMMIT")
        self.event("cancel_applied" if n else "cancel_too_late", attempt_id=attempt)

    def write_effect(self, attempt):
        self.db.execute("BEGIN IMMEDIATE")
        row = self.db.execute("SELECT operation_id, tool, request_digest, state FROM attempts WHERE attempt_id=?", (attempt,)).fetchone()
        if not row or row[3] != "PENDING":
            self.db.execute("ROLLBACK"); self.event("write_refused", attempt_id=attempt); return False
        cur = self.db.execute("INSERT INTO effects(operation_id, attempt_id, tool, request_digest, written_at) VALUES(?,?,?,?,?)", (row[0], attempt, row[1], row[2], time.time()))
        self.db.execute("UPDATE attempts SET state='COMMITTED', effect_id=?, decided=?, closed_by='commit' WHERE attempt_id=?", (cur.lastrowid, time.time(), attempt))
        if os.environ.get("LAB_CRASH") == "before_commit": os._exit(9)
        self.db.execute("COMMIT")
        if os.environ.get("LAB_CRASH") == "after_commit": os._exit(9)
        self.event("effect_committed", attempt_id=attempt, effect_id=cur.lastrowid)
        return True
