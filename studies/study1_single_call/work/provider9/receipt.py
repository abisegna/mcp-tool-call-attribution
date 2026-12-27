"""Signed outcome receipt (Ed25519) and offline verifier. A signature does not prove that the provider is honest; it lets a third
party check, without contacting the provider again, that the saved record was issued by the holder of the key."""
import base64, json
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization as S
from cryptography.hazmat.primitives.asymmetric import ed25519

FIELDS = ("version", "provider", "operation_id", "attempt_id", "tool", "request_digest", "state", "effect_id", "record_ref", "issued")
FINAL = ("COMMITTED", "FINAL_NO_EFFECT")
canon = lambda r: json.dumps({k: r.get(k) for k in FIELDS}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

def keygen(private_path, public_path):
    k = ed25519.Ed25519PrivateKey.generate()
    private_path.write_bytes(k.private_bytes(S.Encoding.PEM, S.PrivateFormat.PKCS8, S.NoEncryption())); private_path.chmod(0o600)
    public_path.write_bytes(k.public_key().public_bytes(S.Encoding.PEM, S.PublicFormat.SubjectPublicKeyInfo))

def sign(record, private_path):
    k = S.load_pem_private_key(private_path.read_bytes(), None)
    return {**{f: record.get(f) for f in FIELDS}, "signature": base64.b64encode(k.sign(canon(record))).decode()}

def check(receipt, public_path, operation_id, attempt_id, request_digest):
    """'valid' or the reason of rejection."""
    if not isinstance(receipt, dict) or "signature" not in receipt: return "missing"
    try:
        S.load_pem_public_key(public_path.read_bytes()).verify(base64.b64decode(receipt["signature"]), canon(receipt))
    except (InvalidSignature, ValueError):
        return "bad_signature"
    if receipt.get("version") != "lab-receipt/1" or receipt.get("state") not in FINAL: return "bad_content"
    if receipt.get("operation_id") != operation_id: return "other_operation"
    if receipt.get("attempt_id") != attempt_id: return "other_attempt"
    if receipt.get("request_digest") != request_digest: return "other_request"
    return "valid"

def decide(receipts, public_path, operation_id, attempt_id, request_digest):
    """(verdict, notes) from every receipt at hand. Conflicting valid records give UNKNOWN."""
    notes = [check(r, public_path, operation_id, attempt_id, request_digest) for r in receipts]
    states = {r["state"] for r, n in zip(receipts, notes) if n == "valid"}
    if len(states) == 1:
        if notes.count("valid") > 1: notes.append("harmless_duplicate")
        return states.pop(), notes
    if len(states) > 1: notes.append("conflict")
    return "UNKNOWN", notes
