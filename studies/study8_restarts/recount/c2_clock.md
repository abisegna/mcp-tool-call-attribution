# C2. Clocks of the capture points C and B in Study 6 (and in the collections of this folder)

Source of the timestamps. Both capture points are mitmproxy 12.3.2 processes started by the runner on the same machine as the
application (phase12/run12.py, lines 61-64: one mitmdump per observation point, host processes). Every time used by the rules is
flow.request.timestamp_start / response timestamps taken by mitmproxy with time.time() in those processes, i.e. the same system
clock (CLOCK_REALTIME of one kernel). The model server, the MCP servers and the application containers share that kernel.
Each Study 6 batch was collected on one machine (phase14/versions14.json lists the six machines; a batch never spans two).

Consequences.
- C and B shared the clock in Study 6. There is no offset between two clocks to estimate, and no independent measurement of an
  offset was taken or is needed. None exists in the archive (unit.json holds wall-clock start/finish and a monotonic origin only).
- What remains is per-event timestamping latency inside each proxy (time between the kernel receiving bytes and mitmproxy
  stamping the event). It was not measured independently. The rules use a tolerance EPS = 0.05 s.
- No offline correction is applied: with a single clock there is nothing to correct, and the reference truth must not be used to
  shift times. The sensitivity to an artificial offset already reported (extension, E5) describes what would happen with two
  clocks; it does not estimate a real offset and must not be read as one.
- Same construction for Arms A and B here; the machine description of every worker is archived with its batches.
Not tested: a deployment in which C and B are captured on different hosts.
