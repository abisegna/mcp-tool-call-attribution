# Private reference (recovered Phase 9 procedure; identical for the three applications: all are Node.js processes)
Hook (tenB/work/instrumentation/task_hook.js, preloaded in the application) keeps the incoming request in an AsyncLocalStorage context.
Signal 1: inside that context it records the local socket port of each outgoing MCP POST; the B proxy records the client port of each
flow (k-th POST on a port = k-th flow). Signal 2: inside the same context it records the JSON-RPC id at serialisation and the MCP
session at send; matched to the flow's body and header, without socket order. The incoming request is linked to view C by its peer port.
Chat UI has a local TCP forwarder before the proxy; the hook records the port mapping.
strong = both signals name the same request; weak = signal 1 only; conflict = disagreement (no label); none. Only strong enters the
primary comparison; a sensitivity includes weak.
Limit: both signals rest on the application's asynchronous context for the step incoming request -> send. They are independent in the
step send -> captured flow, not in the first step. A server-side log cannot identify the task. No label comes from the rules evaluated,
and nothing is injected into the traffic.
