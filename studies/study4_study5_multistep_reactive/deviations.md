# Phase 12 - deviations and decisions (chronological, UTC 2026-12-26)

D0. Before the author's Phase 12 brief arrived, a preliminary offline script (prelim/calibrated/) applied a Study-2 threshold
    (margin > 0.4102702236341429 s^2) to Study 3 and showed 526 correct / 0 wrong. Preliminary manifest, protocol and smokes
    are kept in prelim/ and smoke_prelim/ and are not used. 12A on Study 3 is post hoc in any case.
D1. 12B design changed before the freeze, by the author's decision (question asked ~23:20 UTC). With the brief's task
    (availability, then price, then supplier of the same product, "one call at a time") the model proposed all calls in its
    first reply in 7/7 smoke batches (AnythingLLM, Flowise; smoke_prelim/, smoke_v1_parallel/): the sequential rule is
    inapplicable to parallel proposals by construction. New task: supplier of the product -> catalogue search with the
    supplier's name -> availability of the first product found, so that each call needs the previous result.
    Prompts were changed for this technical reason only; no accuracy of any method on the new prompts was used.
D2. 12C design changed before the freeze, by the author's decision. First client-visible response event arrives 49-150 s
    after the request (Study 3, 4 tasks: Chat UI first content >= 49 s; AnythingLLM and Flowise answer only at the end,
    >= 84 s), so with focal delays 0.25-2.25 s and a 1 s wait the adaptive policy could only time out. Delays and the
    maximum wait are rescaled to the measured response times of each application (values in protocol.md).
D3. Local images for Chat UI (mongo:7, huggingface/chat-ui:sha-cac5329) were missing (Phase 11 ran Chat UI on other
    machines): four smoke attempts ended setup_failed before any request (smoke_failed/). Pulled by digest with pull11.sh.
D4. Collection on three cloud machines of the same type, one application each (author's request for speed).
D5. Feasibility smokes with the final prompts (not scored): 12B, 6 batches (smoke/, local; Chat UI repeated on a worker):
    2 fully sequential, 4 with at least one model reply proposing several calls (the model guessed the argument). The prompts
    were not changed again: the mix is part of what 12B measures. 12C, 7 batches on three workers (their presmoke/ directories):
    branches timeout, event and available all observed, control open loop works; in one late shared-conversation batch the
    focal request and the copy made no tool call (answer already in the conversation) - such pairs are non-evaluable.
D6. 23:43 UTC: the six workers stopped at the freeze check before any batch: the bundle had carried the four manifest CSVs
    with LF line ends (frozen files have CRLF). Workers regenerated them with the frozen make_manifest12.py (byte-identical,
    hash-checked). No frozen file changed; the pre-freeze worker smokes used the same rows.
D7. 23:45 UTC: on the workers dockerd had died while the machines were idle between set-up and collection (idle cloud machines
    are suspended). The single worker smoke ended setup_failed before any request on every machine (kept as wsmoke_failed1);
    dockerd restarted detached, worker started once more. No scientific batch had been run.
D8. 00:55 UTC 27 Dec: worker12.sh packed the batches without adapter_B, evidence_*, flows_*, egress_* files, which the reference
    procedure reads (same packaging slip as Phase 11, deviation 1). First reference run for 12B therefore returned no label
    (475 rows "none", kept as private/reference_B_incomplete.csv); no score was produced from it. The workers sent the missing
    files of the same batches in a supplementary archive (nothing re-run). 12B predictions had been sealed at 00:53:53 UTC,
    before, and read only raw_B, raw_C, adapter_C, which were complete.
D9. Post-freeze correction of the scoring code (score12.py, score12C.py; frozen versions in frozen_originals/, their outputs in
    results_frozen_code/): the "group" column took the component label from the last prediction row of a call (a tracing row,
    empty) instead of the sequential row. Only the group columns and group counts change; every outcome count is identical
    (checked by diff below).
D10. 12C, Chat UI: the reactive policy took the "timeout" branch in 10/10 batches (first content after more than 1 x T with four
    requests). For Chat UI the adaptive arm is therefore a fixed offset of T + 0.2 s, not evidence of adaptivity.
    Chat UI 12C batches lasted ~6 min each; collection ended 01:38 UTC.
