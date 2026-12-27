# Phase 9 protocol (local freeze before the definitive data; NOT a public preregistration)
Target manuscript: JISA_v11_4.pdf. **It was not available in the workspace**: nothing here was checked against its text. The attribution
method is the Phase 8 code (dev/chain_analysis.py), which reproduces 66/90 and 64/90 on the Phase 8 data (development data, never in a
Phase 9 denominator).

## Common
CPU only, local services, synthetic data, mitmproxy views C (client->application) and B (backend egress, model included), one
application at a time, Qwen2.5-3B-Instruct Q4_K_M, temperature 0.2, application images by the digests of Phase 3.2. Zero paid resources.
Order: blocks (application, replicate), cells shuffled inside a block (manifest seed 20261226); llama seeds 101,103,107,109,113.
A unit is repeated once only for a setup or capture failure; the failed copy is kept. Application errors, missing cancellation, missing
calls, lack of overlap are results. Smoke and recovery tests are separate (dev/) and never counted. New products (EXP-1xx, EXP-2xx) and
four new formulations; EXP-9xx reserved for development.

## E9-A (provider prototype, outside MCP)
Server A writes one persistent, non-idempotent effect per attempt (SQLite WAL, synchronous=FULL). A worker separate from the request
handler performs it. Attempt states PENDING -> COMMITTED (same transaction as the effect) or FINAL_NO_EFFECT (only from PENDING).
After the front end has received the cancellation (notification or disconnect), the worker waits 2 s, then serves two ready actions 0.2 s
apart: order C = apply cancellation, then write (refused); order W = write, then apply cancellation (too late). Same code, only the
hidden order differs; the order is imposed, not a natural frequency. Longest wait for a cancellation: 120 s, then the write happens and the
case is reported as "no cancellation". Response to the client is produced by the SDK at cancellation receipt, before the worker acts.
- Main: AnythingLLM and RAGFlow x order C/W x 5 matched blocks = 20 operations, 10 pairs (same product and prompt inside a pair).
- Control client: order C/W x strategy R1/R2 x 3 blocks = 12 operations. The first attempt is interrupted after 5 s without a result.
  R1 retries once after 1 s. R2 reads the receipt at interruption+30 s, retries once on FINAL_NO_EFFECT, stops on COMMITTED, suspends on UNKNOWN.
- Ids: an ACTIVE adapter in the B proxy adds x-lab-operation-id and x-lab-attempt-id (random) to every MCP POST to server A; the control
  client sets its own. Cost: one component in the request path. No deduplication is triggered.
- Audit: GET /v1/attempts on a separate port through its own proxy view Q; one response carries status and, if final, an Ed25519 receipt
  (key pair generated before the freeze; public key work/config/receipt_pub.pem).
- Cancellation signal (time origin): first notifications/cancelled seen in B. RAGFlow sends none (Phase 8): for it the origin is the
  disconnect of the tools/call flow. **This departs from the request's wording**, so it is a separate stratum: the primary paired comparison
  contains notification-origin pairs only; disconnect-origin pairs are reported separately and never pooled silently.
- Queries at origin+0, +1, +5, +30 s. A deadline uses only responses already received at origin+D. "Immediate" is D=0.5 s. Primary D=30 s.

## E9-B (prospective attribution)
AnythingLLM, Chat UI, Flowise x shared/separate conversation x 2/4 tasks x profile P1 (2 s handler delay) / P2 (per-call delays 0.5-3.5 s
from a plan drawn before collection, consumed in arrival order) x 5 = 120 batches, 360 planned tasks. Same product and identical prompt
inside a batch, clean conversations, 4 model slots, start barrier. No receipts, no operation ids, no audit service in E9-B.

## E9-C
Offline only, after collection, when the Das document can be retrieved. No application run.
