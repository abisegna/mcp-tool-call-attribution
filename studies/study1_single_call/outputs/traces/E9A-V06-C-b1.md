# E9A-V06-C-b1

## Private chronology (provider worker log; not visible to any view)

- -60.005 s  received
- -60.005 s  read_complete
- -60.005 s  dispatch
- -60.001 s  handler_enter
- -60.001 s  worker_taken
- 0.001 s  cancel_notification_received
- 0.003 s  front_end_cancel_received
- 0.003 s  handler_exit
- 0.004 s  both_actions_ready
- 0.004 s  response_produced
- 0.004 s  response_handed_to_transport
- 0.004 s  http_disconnect_seen
- 0.005 s  request_closed
- 2.005 s  cancel_applied
- 2.207 s  write_refused
- 2.207 s  worker_exit

## Observable projection (seconds from the first cancellation signal)

- -60.006 s  tools/call sent (view B)
- 0.000 s  cancellation signal: notification
- 0.068 s  status read (A2/A3): state=PENDING, receipt=no
- 1.011 s  status read (A2/A3): state=PENDING, receipt=no
- 5.012 s  status read (A2/A3): state=FINAL_NO_EFFECT, receipt=yes
- 30.005 s  status read (A2/A3): state=FINAL_NO_EFFECT, receipt=yes
- successful tool result delivered on B: no
