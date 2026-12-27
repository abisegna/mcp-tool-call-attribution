# Crosswalk with S. K. Das (E9-C)

Source: S. K. Das, "Did the Agent Really Do It? Reconstructing Asynchronous Tool Outcomes in MCP and Agent Platforms",
Zenodo record 23971128 (DOI 10.5281/zenodo.23971128), file "Technical disclosure Part07.pdf" (running header
"A Completed Task Is Not a Completed Action - Part 07"), 295 pages, MD5 f221ad27243290ae24b78c61d0246fb3,
SHA-256 43c69d618151b5b5eb7014c513bfd451c4a104f4534ee9130e120758fe1d8e07, CC BY-NC 4.0.
Neither the PDF, its text, nor the transcribed code is redistributed.

The author states that the laboratory is synthetic, self-authored, not peer reviewed and does not demonstrate production
conformance (abstract). It is a technical disclosure, not an evaluation of deployed systems.

## Level 1 - conceptual relations (not executed)

| Relation here | Anchor in Das | Correspondence | Difference |
|---|---|---|---|
| cancel intent | F-M14, `CancelIntent != CancelApplied` | same distinction | Das: `tasks/cancel` on an MCP Task; here: `notifications/cancelled` or stream disconnect, no Task |
| cancel applied | F-M14; test oracle item 10 (cancellation disposition), 1.F.14.6 | same distinction | here known only from the provider's authenticated final state (A2/A3) |
| external effect | 1.F.14.5 (G09: target effect recorded separately), oracle item 12 | same distinction | here read from the durable store after reopen (reference) |
| order of effect and applied cancel | F-M15 `{before, after, unknown}` | partial | we add "not applicable" (no effect, or cancel not applied), kept distinct from "unknown" |
| acknowledgement is not stop proof | 1.F.14.5 (G10); Trace A, p. 30 | same principle | a 202 to a notification is transport only; we do not read it as cancel acceptance |
| missing evidence is not success | three-valued verdict (abstract; section 9.2) | same principle | our verdicts concern effect (`COMMITTED`, `FINAL_NO_EFFECT`, undetermined); his concern correspondence |

`CONSISTENT` is not `COMMITTED`; `INCONSISTENT` is not `FINAL_NO_EFFECT`; `UNRESOLVED` is not an error.

## Level 2 - the evaluator (transcribed, not the author's test run)

- `assess` was transcribed from section 17.1: page headers removed, wrapped lines joined, dedented.
- `vectors.json` is not included as a file in the PDF. The 71 vectors were RECONSTRUCTED from the table in section 9.2, and
  the baseline record from section 11 values and that table.
- Result: 71/71 reconstructed vectors give the verdict listed in the table (`das_vectors.csv`). This checks the
  transcription against the document. It is not a replication of the author's tests, and JavaScript and Go were not run.

Native control (`das_native_control.csv`; reconstructed baseline, one field changed at a time):

| Case | Verdict |
|---|---|
| required effect observed | CONSISTENT |
| effect evidence hidden (`unknown`) | UNRESOLVED |
| effect evidence restored | CONSISTENT |
| effect shown absent (`none`) | UNRESOLVED (not INCONSISTENT) |

For a required effect, this evaluator does not separate "shown absent" from "not yet known". A decision on whether to
retry after cancellation needs that separation.

## Level 3 - applicability to our cases

The field table (`das_fields.csv`) was fixed on 2026-12-25 at 18:21:14 UTC, before any E9-A scoring. Fields without an
equivalent stay `null`; fields are never filled favourably. Many relations of the evaluator (task origin, generations,
resource identity, schema revision, subscription, budget, clock and source validity) have no counterpart in our exchange.

Two outputs are reported per case and view, A0-A3 at +30 s:
- `das_strict`: the transcribed evaluator on the mapped record;
- `projection_adaptation`: OUR reduced rule over the fields that exist. It is not Das's method.

Results (`outputs/scores/das_comparison.csv`, 20 operations x 4 views):

| view | reference effect | n | `das_strict` | `projection_adaptation` | our verdict |
|---|---|---|---|---|---|
| A0, A1 | yes / no | 10 / 10 each view | UNRESOLVED | UNRESOLVED | UNKNOWN |
| A2, A3 | yes | 10 each view | UNRESOLVED | CONSISTENT | COMMITTED |
| A2, A3 | no | 10 each view | UNRESOLVED | UNRESOLVED | FINAL_NO_EFFECT |

The strict evaluator stays UNRESOLVED because many mandatory fields have no counterpart, not because evidence about the effect is
absent. "Executed" here means the transcribed evaluator and our adaptation on our records; levels 1 and 3 mappings are our reading.
