# Offline checks before the freeze (no API request, no application started)
1. Completion classifier: 10 synthetic cases (fixtures/classifier_cases.txt): order-independent exact_two, extras and retries, missing result,
   wrong product in argument or result, error result, duplicate of one operation, no call. 10 of 10 as expected.
2. Unit names, application filter, manifest-prediction-reference correspondence: the two independent screening batches of Phase 18 (already
   collected; used only as code fixtures, excluded from every estimate) were presented under Phase 19 names (ind-V07-n2-b01, ind-V08-n2-b01) to the
   whole pipeline: predictor (opaque names carry only the application), frozen reference script, frozen scorer, tasks19.py, analysis19.py.
   Every call had one reference row and one prediction per policy; application read correctly from the name; 4 of 4 requests exact_two.
3. Gateway cap persistence: with the upstream call replaced by a local stub, cap 3: two requests, restart, third accepted, fourth and fifth refused (429).
   The forwarded body differs from the original only in model, max_completion_tokens (renamed) and parallel_tool_calls.
4. Method hashes equal to Study 6; threshold file hash equal to Study 2; frozen scorer identical to the Phase 18 copy.
5. Manifest: 40 batches, 120 requests; 40 products and 40 batch identifiers absent from every earlier manifest; price and specifications served for each.
