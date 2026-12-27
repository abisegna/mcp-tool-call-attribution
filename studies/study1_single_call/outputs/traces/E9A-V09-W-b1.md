# E9A-V09-W-b1

## Private chronology (provider worker log; not visible to any view)

- -9.989 s  received
- -9.989 s  read_complete
- -9.989 s  dispatch
- -9.984 s  handler_enter
- -9.983 s  worker_taken
- 0.001 s  http_disconnect_seen
- 0.002 s  request_closed
- 0.004 s  front_end_cancel_received
- 0.004 s  handler_exit
- 0.004 s  both_actions_ready
- 2.006 s  effect_committed
- 2.208 s  cancel_too_late
- 2.208 s  worker_exit

## Observable projection (seconds from the first cancellation signal)

- -9.989 s  tools/call sent (view B)
- 0.000 s  cancellation signal: disconnect
- 0.027 s  status read (A2/A3): state=PENDING, receipt=no
- 1.006 s  status read (A2/A3): state=PENDING, receipt=no
- 5.008 s  status read (A2/A3): state=COMMITTED, receipt=yes
- 30.005 s  status read (A2/A3): state=COMMITTED, receipt=yes
- successful tool result delivered on B: no
