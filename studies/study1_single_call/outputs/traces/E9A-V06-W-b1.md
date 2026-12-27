# E9A-V06-W-b1

## Private chronology (provider worker log; not visible to any view)

- -60.005 s  received
- -60.004 s  read_complete
- -60.004 s  dispatch
- -59.986 s  handler_enter
- -59.985 s  worker_taken
- 0.002 s  cancel_notification_received
- 0.003 s  front_end_cancel_received
- 0.004 s  handler_exit
- 0.004 s  both_actions_ready
- 0.005 s  response_produced
- 0.005 s  response_handed_to_transport
- 0.005 s  http_disconnect_seen
- 0.005 s  request_closed
- 2.009 s  effect_committed
- 2.21 s  cancel_too_late
- 2.21 s  worker_exit

## Observable projection (seconds from the first cancellation signal)

- -60.006 s  tools/call sent (view B)
- 0.000 s  cancellation signal: notification
- 0.041 s  status read (A2/A3): state=PENDING, receipt=no
- 1.013 s  status read (A2/A3): state=PENDING, receipt=no
- 5.024 s  status read (A2/A3): state=COMMITTED, receipt=yes
- 30.005 s  status read (A2/A3): state=COMMITTED, receipt=yes
- successful tool result delivered on B: no
