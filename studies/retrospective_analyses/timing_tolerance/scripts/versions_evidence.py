"""Phase 17.1 B. Run-time evidence of versions from the archived captures (read-only): MCP initialize exchanges (client and server identity, protocol
version), HTTP server/user-agent headers at B, per study. versions_evidence.py OUT_JSON"""
import json, pathlib, re, sys, collections as C
X = pathlib.Path(__file__).resolve().parents[3]
SRC = {"Study 3": X / "study3_sequential/study/units", "Study 6": X / "study6_validation/study/units", "Study 7": X / "study7_heterogeneous_requests/B/study/units", "Study 8": X / "study8_restarts/out/units"}
out = {}
for name, d in SRC.items():
    ci, si, pv, ua, sv, n = C.Counter(), C.Counter(), C.Counter(), C.Counter(), C.Counter(), 0
    for u in sorted(d.iterdir()) if d.exists() else []:
        f = u / "raw_B.jsonl"
        if not f.exists(): continue
        n += 1; app = next((p for p in u.name.split("-") if p in ("V06", "V07", "V08")), "?")
        for line in open(f, errors="replace"):
            if '"initialize"' in line or "serverInfo" in line:
                for m in re.finditer(r'clientInfo\\?":\s*\{[^}]*?name\\?":\s*\\?"([^"\\]+)\\?"[^}]*?version\\?":\s*\\?"([^"\\]+)', line): ci[app, m.group(1), m.group(2)] += 1
                for m in re.finditer(r'serverInfo\\?":\s*\{[^}]*?name\\?":\s*\\?"([^"\\]+)\\?"[^}]*?version\\?":\s*\\?"([^"\\]+)', line): si[m.group(1), m.group(2)] += 1
                for m in re.finditer(r'protocolVersion\\?":\s*\\?"([0-9-]+)', line): pv[m.group(1)] += 1
            if "user-agent" in line:
                for m in re.finditer(r'\["user-agent", "([^"]+)"\]', line): ua[app, m.group(1)[:60]] += 1
            for m in re.finditer(r'\["server", "([^"]+)"\]', line): sv[m.group(1)[:40]] += 1
    out[name] = dict(batches=n, mcp_client_info=[[*k, v] for k, v in ci.most_common()], mcp_server_info=[[*k, v] for k, v in si.most_common()], mcp_protocol_version=pv.most_common(), user_agents_at_B=[[*k, v] for k, v in ua.most_common(12)], server_headers_at_B=sv.most_common(8))
json.dump(out, open(sys.argv[1], "w"), indent=1)
for k, v in out.items(): print(k, v["batches"], v["mcp_client_info"][:6], v["mcp_server_info"], v["mcp_protocol_version"], v["user_agents_at_B"][:6], v["server_headers_at_B"][:4])
