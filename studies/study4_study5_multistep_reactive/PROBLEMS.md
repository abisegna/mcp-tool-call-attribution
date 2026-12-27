# Phase 12 - problems and limits
1. 12A on Study 3 is post hoc; a preliminary script had already shown the Study 3 outcome of a Study-2 threshold (deviation D0).
2. 12B task changed before the freeze (D1): with the brief's task the model proposed all calls at once in 7/7 smokes. Even with
   dependent calls, 279 of 468 calls were in groups with a multi-proposal reply. The sequential rule cannot handle them.
3. 12B: 13 Chat UI calls had no parseable result (missing); 7 calls had a weak label and are outside N.
4. 12C time scale changed before the freeze (D2). Chat UI always took the timeout branch (D10). In 3 AnythingLLM shared pairs
   the focal request made no call in at least one arm (answer already in the conversation): not evaluable, not "no error".
5. 12C is underpowered for rare errors: 0 wrong links in 30 batches per arm bounds the batch error rate only below ~10%.
6. Six machines of one type, one application and arm each: machine is confounded with application x arm. Host pseudonyms are
   identical (same container hostname), so machines are identified by worker session only.
7. Worker archives first lacked the evaluator-side files (D8); labels were built after the supplement. Predictions were sealed
   before in both arms (12B 00:53:53Z, 12C 01:39:24Z) and read only raw_B, raw_C, adapter_C.
8. Scoring code corrected after the freeze for the group label only (D9); outcome counts identical.
9. Technical stops before any scientific batch: manifest line ends (D6), dockerd down on idle machines (D7), missing local
   Chat UI images (D3). All failed smokes are kept (smoke_failed/, incoming/*/wsmoke_failed1*).
10. One model (Qwen2.5-3B), one tool server in use, synthetic records, laboratory network. The reference routes share the
    application's asynchronous context and are not independent verification.
11. reproduce.sh regenerates all tables only with the private package; the shareable package regenerates curves, figures,
    claim map and the recount from call-level tables.
