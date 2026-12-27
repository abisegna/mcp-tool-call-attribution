# Problems and weak points (Phase 11)

## Unfavourable or limiting results
1. **Faults: the rules protect by refusing everything.** In all 90 faulted batches the sequential and single-call rules made no link
   (390 calls), also for the three tasks not hit by the fault. No wrong link, but zero coverage. One missing or unparseable result
   withholds the whole batch. The predeclared fallback recovers links in 2 of 9 cells only (77 of 390 calls), with no wrong link.
2. **The v20 counterexample was not reproduced in the applications.** No application restarted a task with a new model history under
   bad JSON, timeout or HTTP 500. The warning in the paper stays a constructed case; its frequency in these applications under these
   three faults is 0 of 90. Other faults or applications are untested.
3. **Adversarial arm: no effect at all.** 80/80 correct for every rule, including forced ranking. With two tasks in separate
   conversations the content links resolve everything; the arm does not stress the method. It does not support a claim of robustness to
   an adaptive adversary, and it contradicts the size of the effect in the v20 simulation (ranking errors, abstentions).
4. **Ranking beats consensus in correct links** (570 vs 524) at 12 wrong links (2.1%); CrossTrace with the frozen threshold reaches 451
   with 3 wrong. The sequential rule is ahead of both thresholded tracing baselines in this study (+12.5 points over CrossTrace), but
   forced CrossTrace has about the same number of correct links (518) with 44 wrong.
5. **Single-call vs sequential: small prospective gain.** +4.8 points, interval [0.0, 10.4]: multiple calls appeared in only 3 of 120
   main batches. The 113 links of v20 came from a workload (Study 2 formulations) that produces extra calls; step 4 shows this directly.
6. **Second model: lower coverage** (77.8% vs 90.0% overall for the first model; same condition not isolated for the first model here),
   0 wrong. Only 30 batches; one model family more, same harness.
7. Coverage depends on application and delay profile: Flowise 80%, fixed delay 81%, variable delay 99%.

## Protocol and execution
8. Collection ran on **nine machines** instead of one or five; machine is confounded with arm (and block for step 4). Timing rules
   could be sensitive to machine differences; all machines were of the same type (4 CPUs), not verified beyond that.
9. **Two Flowise batches were repeated** after machine restarts, against the frozen no-retry rule (author's instruction). Both are in
   the main arm (shared and separate, 8 tasks, fixed delay). Interrupted captures are kept in study/interrupted.
10. Predictions sealed in two parts (21:36 and 22:02 UTC), both before any label.
11. Four pre-freeze defects found by an independent review were fixed before the freeze; the bad-JSON injector was re-smoked on Flowise
    and AnythingLLM only. Chat UI was first exercised after the freeze (smoke on the workers passed).
12. Step 3 behaviour labels are produced automatically from traffic and the private hook; the "restart with a new history" branch of
    that classifier never fired and was never tested on a positive case. Chat UI under bad JSON shows extra calls without results that
    are not fully characterised.
13. TraceWeaver pooled variant fails (KeyError) in several pools, as in Phase 10; TraceWeaver role fails in two fault pools.
14. Reference: 18 of 1,770 calls lack a strong label (14 weak, 4 none), 12 of them in the Chat UI fault cells. The two association routes
    still share the application's asynchronous context (unchanged limitation).
15. The lab code was passed to the worker sessions through a private artifact; workers returned captures the same way. Nothing was
    made public. Worker archives and SHA-256 are in incoming/.

## Text of v20 that these results touch
- "exploratory extension ... requires prospective validation": now validated prospectively (step 1), with the caveat of item 5.
- Appendix B simulation numbers (staggered, adversary): replace by measured arms or keep clearly as simulation; they do not agree in size.
- "Our parallel model check exercised an additional backend in a small harness": replace by step 5.
- "did not isolate which change caused them" (extra calls): step 4 isolates the formulations.
