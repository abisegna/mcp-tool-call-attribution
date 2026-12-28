# Protocol - attribution extension (E1 identifiability, E2 false certainty, E3 evidence), version 1

Written on 28 December 2026 (UTC 00:xx) after the development pass on Study 4 and before any confirmatory analysis of
Studies 3 and 6. Local document, not a public preregistration. All analyses here are offline re-analyses of traces
already collected; they are retrospective with respect to those collections. Phases 9-16 are read-only.

## Data and splits
| Split | Traces | Batches | Use |
|---|---|---|---|
| development | Study 4 (phase12/study/B/units) | 60 | writing and debugging every script, choosing parameters |
| confirmatory A | Study 6 (phase14/study/units) | 60 | primary: multi-step, multi-proposal |
| confirmatory B | Study 3 main workload (phase11/study/units, units main-*) | 120 | secondary: mostly one call per request, up to 8 concurrent |
| fault traces | Study 3 fault arm (units fault-*) | 90 | E2 condition C4 |
A batch is the independent unit. Calls of one batch are never split across development and confirmation.
Reference G: phase12/private/reference_B.csv, phase14/private/reference.csv, phase11/reference_private.csv (strong =
both routes agree). The blind scripts never open these files; scoring scripts join them after the sets are written and
hashed (SEALED.txt). tests/test_no_leak.py checks that blind scripts do not reference reference or register paths.

## Observation model (view V0, as in the paper)
O = for each client request at C: start and end times, request body, response stream; for each model exchange at B:
start, end, request messages (including the trailing block of tool results and the echoed assistant message), reply
(text, proposals with identifier, name, arguments, finish reason); for each MCP exchange at ports 9700/9710: start, time of
the parseable result, tool name, arguments. Timestamps are the proxy's, microsecond resolution, compared with a 50 ms
tolerance at the client boundary. Not in O: any link between a client request and a model exchange or a tool call, hook
records, port maps, server registers. Groups = connected client windows (50 ms padding), as in the frozen code.
C(O) = joint reconstructions (calls -> returned proposals, histories -> requests) satisfying phase13/METHOD.md.
S(c,O) = requests that own c in at least one element of C(O).

## E1 - identifiability
H1.1 The frozen strict implementation returns exactly the classes and candidate sets of an independently written
     exhaustive enumerator (scripts/enum_e1.py) on every call. Any disagreement is reported call by call.
H1.2 Every unattributed call falls in exactly one class: multiple origins; no admissible reconstruction; out of model
     (reason); missing result; enumeration truncated; outside every client window. No class is merged into "ambiguous".
H1.3 Removing constraint families one at a time (reply test; chaining of proposals into histories; all model evidence)
     never yields fewer origins for a call, and the true origin stays in S whenever the full model keeps it.
Measures per split, application and mode: counts per class, distribution of |S|, calls with unique origin / N (the
conditional ceiling of exact consensus under that model), true origin in S, unique and wrong (false consensus).
Paired differences between modes in points of N with 95% percentile intervals, 10,000 resamples of whole batches within
application x concurrency x steps (Study 6) or application x conversation x tasks x profile (Study 3), seed 17091.
Enumeration limit 2,000,000 assignments per group; a truncated group certifies nothing.
Exploratory, labelled as such: mode full_relaxed_result (a call without parseable result must only start after its
proposal), to see what the 24 "missing" calls of Study 6 would give and at what risk.
Witness pairs: for every call with several origins in confirmatory A, two reconstructions of C(O) that differ on its
owner are written to results/witness_pairs/ with anonymised identifiers and re-verified by an independent checker
against the same O. They certify indistinguishability within the model, not that both executions are realisable.
Synthetic space (scripts/e1_synth.py): executions generated from an explicit runtime semantics over the grid
requests {2,3,4} x proposals per reply {1,2,3} x turns {1,2,3} x arguments {identical, distinct} x final answers
{identical, distinct} x client windows {nested, staggered}, all interleavings of the abstract schedule up to a cap of
5,000 per cell (cap reported). For each execution O is derived by deleting ownership; the classes are computed in the
four modes; the true owner must be in S (checked). Two executions with equal O and different owners form a realisable
witness pair in this semantics; one witness is minimised by deleting events while the pair stays valid.

## E2 - false certainty (offline part)
Condition C3, controlled censoring of recorded traces (a projection of the capture, not a real fault):
 C3a every single event removed in turn (one MCP exchange, one model exchange, or one client request);
 C3b every unordered pair of events of a group;
 C3c capture outage at B: all model and MCP exchanges that start inside an interval are removed; intervals of
     1, 2, 5 and 10 s, 20 start offsets per batch and duration, uniform over the batch span, seed 17092;
 C3d outage at both capture points (client requests starting in the interval are removed too).
Condition C4: the 90 recorded fault batches of Study 3 (time-out with resend, HTTP 500, malformed arguments), as collected.
Methods, all blind: strict (frozen); sequential (frozen); ranking forced and with the Study 2 threshold on strict
histories (frozen); strict with a continuity guard (below). Privileged reference: strict on the uncensored trace.
Continuity guard (designed on the development split only, then fixed): abstain on a group when the observation itself
shows incompleteness, i.e. (i) a tool result or assistant tool call present in the message list of a captured model
request has no captured producing reply or no captured MCP exchange with that name and arguments before it, or (ii) a
client response carries an answer or identifier that no captured model reply produced. Only fields of O are used.
Metrics per condition and method, on calls with strong reference that remain in the censored view: correct; false
consensus FC (unique origin different from G), FC/N and FC/A; abstention by class; local truth-exclusion (G(c) not in
S(c)); global truth-exclusion (no joint reconstruction equals G on all calls of the group; computed by fixing G in the
enumerator); views with at least one FC. Intervals: resampling batches (seed 17091). A censoring rate is conditional on
the injected loss and says nothing about how often captures lose events.
Live conditions C1/C2 (real restarts) are outside this version: a feasibility pilot decides whether they can be run;
until then the restart result is "counterexample in the model".

## E3 - evidence views (after E1 and E2)
V0 as above; V1 reply boundaries (already in V0: reported as the ablation of E1, not as new evidence); V2 link proposal
-> MCP invocation (emulated from the private send records: each call is told its proposal identifier); V3 link tool
result -> model message (already in V0 through the returned identifiers: ablation); V4 continuity signal (which events
were lost, for the censored views); V5 request identifier on every event (oracle). Views are built by a privileged
script from the hook records and given to the enumerator as extra constraints; budgets 0, 5, 10, 25, 50, 100% of the
candidate links, uniform random (20 seeds) and ambiguity-targeted (calls with |S| > 1 first). Reported as information
cost, not as production overhead. Hindsight-optimal subsets are labelled as lower bounds.

## Reporting rules
Unit: executed tool call observed at the MCP ports. N = calls with strong reference in the stated cohort. A = unique
origin. E = unique and different from G. Coverage A/N, risk E/A (undefined when A = 0), E/N. Calls without strong
reference are counted and kept out of N. No batch, group or call is dropped after seeing results; out-of-model, missing
and truncated cases stay in N as abstentions. Zero observed errors are reported with the number of batches and the
bound 1 - 0.05^(1/b) under independent batches. Runtime p50/p95 per group and peak memory of the enumerator are logged.
Anything added after this version is listed in results/analysis.md as post hoc.
