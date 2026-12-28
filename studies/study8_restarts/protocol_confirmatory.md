# Live fault study - confirmatory protocol (written 28 December 2026, before any of its batches; local, not public)

Question. When a component restarts during concurrent multi-step requests, does strict consensus ever return a unique
wrong origin, and how much does it still attribute? The 30-batch pilot (pilot/) is not part of this sample.
Design (manifest_live.csv, seed 18002): AnythingLLM 1.21.0, Chat UI cac5329, Flowise 3.1.4 x fault {application
restart, MCP server restart, backend capture proxy restart, model server restart} x {2, 4} concurrent requests x 10
batches = 240, plus 30 controls without fault (5 per application and concurrency). Qwen2.5-3B-Instruct Q4_K_M, 4 slots,
temperature 0.2, three dependent steps, the two three-step formulations of Study 6, block seeds 701-761, shared
conversation, common start, 2 s tool delay, runner phase12/run12.py and laboratory phase11/work unchanged.
Fault: injected by fault_watch.py, outside the runner, at an offset drawn in advance uniformly on [0.5, 8.0] s after the
first executed tool call: SIGKILL and relaunch after 1 s with the same command line (docker restart -t 0 for the
application). The controller's log (fault_log.json) is out of band and is never read by a method.
Machines: six cloud machines, two per application, 45 batches each in the manifest order. One batch at a time.
No batch is repeated or replaced. A batch whose fault was not injected (no tool call seen) is kept and reported apart.
Methods (blind): frozen strict consensus (phase14/lib) and, for reference, sequential consensus and the two rankings on
strict histories. Reference: phase11/reference11.py; only calls with both routes agreeing are scored.
Views (same executions): C2 = as captured (the analyst does not know about the restart); C1 = the analyst is told the
restart interval and withholds every group that overlaps it.
Outcomes per fault and application: batches; batches with an error visible to a client; scored calls; correct; false
consensus (unique origin different from the reference); withheld by class; batches with at least one false consensus.
With zero false consensus in b faulty batches with at least one scored call: one-sided 95% bound 1 - 0.05^(1/b) on the
probability that a batch contains one, assuming independent batches with a common risk. Coverage with intervals from
10,000 resamples of batches within application x fault x concurrency (seed 18091).
Stop rule: none on results. A machine is suspended after three consecutive set-up failures.
Any batch with a false consensus is documented with a minimal anonymised trace.
