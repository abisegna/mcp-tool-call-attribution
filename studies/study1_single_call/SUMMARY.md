# Phase 9 - summary

152/152 planned units completed (20 receipt operations, 12 control operations, 120 attribution batches), no retried unit, no paid
resource. Lab applications, synthetic data, one small local model (Qwen2.5-3B, CPU). JISA_v11_4.pdf was not available.

## 1. What decides whether a cancelled operation had an effect? (E9-A: AnythingLLM and RAGFlow, 10 operations each, 5 with effect)
| view (+30 s) | correct / operations | decided | false "no effect" |
|---|---|---|---|
| A0 ordinary traffic; A1 + ids and cancel acceptance | 0/20 | 0/20 | 0 |
| A2 authenticated final state; A3 stored signed receipt | 20/20 | 20/20 | 0 |
| naive rule ("no success result = no effect") | 10/20 | 20/20 | **10/20** |

**Verdict: supported, with a limit.** A final state from the provider avoids the dangerous decision. **The receipt added no decision
information over the authenticated status read** (A2 = A3 in all 80 operation-deadline cells); it adds offline verification later.
- Cost: provider cooperation, ids added in the request path, 4 status requests per operation (about 1.7 kB of responses; receipt about 0.5 kB).
- Nothing was decided before the +5 s query (PENDING at 0 and +1 s). Under the frozen rule +5 s also shows 0/20: its answers arrived
  6-24 ms after the cut. Post hoc: all 20 answers to the +5 s query were already final and correct.
- Control client: blind retry duplicated the effect in 3/6 operations; retry after a status read in 0/6.
- Pairs with opposite effect had identical observer labels and identical normalised content (10/10); timed traces differed (10/10),
  which was not tested as evidence of order. RAGFlow signalled cancellation by disconnect (separate stratum) and its client task ended
  in HTTP 500 (10/10). The hidden order was imposed by design, so these are not natural frequencies.

## 2. Does attribution of identical calls hold on new data? (E9-B: 360 calls; primary: 2 s delay, shared conversation, 90 calls)
| app | historical window + arguments | frozen exploratory method | wrong |
|---|---|---|---|
| AnythingLLM | 0/30 | 18/30 | 0 |
| Chat UI | 0/30 | 30/30 | 0 |
| Flowise | 0/30 | 14/30 | 0 |
| pooled | 0/90 | **62/90** | 0 |

Paired difference +68.9 points (95% batch bootstrap 60.0 to 77.8). **Verdict: it stays useful, unevenly by application**; 28/90 remain
ambiguous. Over all four conditions: 294/360 assigned, 0 wrong, all references confirmed by two signals. Content alone resolved 0;
app-specific rules changed nothing. Zero observed errors is not a guarantee: with per-call random delays (secondary) results rise to
88/90, and a timing assumption used by the supplement's T and M excluded the truth in 5/120 batches (reported as no solution).

## 3. Comparison with Das (E9-C, offline)
**Verdict: only conceptually like-for-like.** Shared: cancel request differs from applied cancel; effect is a separate fact; missing
evidence is not success. The transcribed evaluator, with unmapped fields left unknown, returned UNRESOLVED in 80/80 case-views. Our
reduced adaptation gives CONSISTENT for existing effects in A2/A3 and UNRESOLVED otherwise: it never states "no effect". 71/71 vectors
reconstructed from the document agree; this is not a replication of the author's tests.
