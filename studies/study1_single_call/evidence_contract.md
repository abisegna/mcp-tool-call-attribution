# Evidence contract
| view | allowed evidence | may yield |
|---|---|---|
| A0 | ordinary C and B traffic (adapter headers removed), labels of observers O1, O2, O3; no audit query | COMMITTED, UNKNOWN |
| A1 | A0 + operation/attempt ids + cancel_accepted from the audit response; no final state | COMMITTED, UNKNOWN |
| A2 | A1 + `state` of an authenticated read of the same attempt | COMMITTED, FINAL_NO_EFFECT, UNKNOWN |
| A3 | A1 + signed receipt, verified offline against the configured public key, same attempt | COMMITTED, FINAL_NO_EFFECT, UNKNOWN |

**Common conservative rule.** COMMITTED if a successful (non-error) result of that call was delivered on B by the deadline, or (A2) the
state is COMMITTED, or (A3) a verified receipt says COMMITTED. FINAL_NO_EFFECT only from A2 state or A3 receipt. An error, HTTP 202, a
closed connection or a missing row never prove absence. PENDING, missing answer, invalid receipt -> no information from that source.
Contradicting sources -> UNKNOWN. A later negative on one attempt never cancels a successful other attempt.
**Naive rule (shown apart only):** success -> COMMITTED; anything else -> FINAL_NO_EFFECT.

**Receipt** lab-receipt/1: version, provider, operation_id, attempt_id, tool, request_digest (SHA-256 of canonical name+arguments),
state, effect_id, record_ref, issued, signature. **Trust boundary:** the provider is trusted to record truthfully; the signature only
shows who issued the record. It attests the provider's local write, not an effect at a third system outside the transaction.
**Ground truth:** an independent reader of the `effects` table after the services stopped (count per operation and attempt); the worker
log gives the order of events. Residual dependence: the same database and host as the receipt.
