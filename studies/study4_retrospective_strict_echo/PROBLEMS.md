# Phase 13 - problems, missing data and limits of the checks
1. Retrospective on the same 60 batches whose aggregates were known; rule variants were shaped by the observed formats.
   No prospective evidence for the extended rule.
2. Main variant: AnythingLLM returns one proposal per multi-proposal reply, so all 102 of its cohort calls stay
   inapplicable (partial_return). They are attributed only by the secondary echo variant, which trusts the echoed
   assistant message. Whether other applications echo faithfully is unknown.
3. Remaining undecided calls on 468: main 64 ambiguous + 102 inapplicable + 13 missing; echo 78 ambiguous + 13 missing.
   The 13 missing are Chat UI calls in groups with a call without parseable result (unchanged rule).
4. One model (Qwen2.5-3B), one tool server in use (9710 read, no call), three applications, shared conversation,
   two or four tasks, synthetic records. 0 wrong links in 46 (main) and 59 (echo) deciding batches bounds the batch error
   rate only below 6.3% and 5.0% under a binomial assumption.
5. The reference has two routes sharing the application context; 7 weak calls are outside N (5 assigned, 2 missing).
6. "Task unique but slot not unique" never occurred: every assigned call had one supported slot. The property is covered
   by a unit test only.
7. Observed structure per task comes from the private hook timeline of Phase 12 (order of model requests, sends and
   decoded results); it describes HTTP exchanges, not execution inside the server, and not whether the agent used a result.
8. The call-level link to multi-proposal replies ("direct" / "other turn of the group") uses the supported slots of the
   echo variant; no call was indeterminate.
9. Oracle limit 2,000,000 assignments: no group skipped. Groups decided by the historical path were not enumerated;
   on them the general code equals the historical rule (26 of 26; Study 3: 120 of 120).
10. Study 3 regression: no group of Study 3 has a multi-proposal reply, so the check shows no regression but exercises
    only the compatibility path and the general code in diagnostic mode.
11. Missing data: none. All proposals, identifiers, arguments, trailing result blocks and timestamps are in raw_B.
    Five final replies ended with finish_reason "length" (no proposal in them).
12. reproduce.sh needs the private package for scoring and recomputation; the shareable package regenerates figures,
    claim map and recount from the call-level table.
