# Flowise: anonymised event order (no payload, renamed identifiers, seconds from the first event)


## Qwen2.5-7B screening (replica_strict), batch 1 (2 requests)
    0.00  client request R2 starts
    0.00  client request R1 starts
    0.44  model request M1 sent
    0.44  model request M2 sent
   59.82  model reply M1: 1 proposal(s) p1
   59.87  tool call c1 sent (lookup...)
   60.09  model reply M2: 1 proposal(s) p2
   60.12  tool call c2 sent (lookup...)
   61.89  tool result of c1 readable
   61.90  model request M3 sent (returns result of p1)
   62.12  tool result of c2 readable
   62.13  model request M4 sent (returns result of p2)
  138.89  model reply M3: 1 proposal(s) p3
  138.92  tool call c3 sent (search...)
  139.14  model reply M4: 1 proposal(s) p4
  139.16  tool call c4 sent (search...)
  140.93  tool result of c3 readable
  140.94  model request M5 sent (returns result of p3)
  141.17  tool result of c4 readable
  141.18  model request M6 sent (returns result of p4)
  205.85  model reply M5: final text
  205.90  client response R1 ends
  206.15  model reply M6: final text
  206.18  client response R2 ends

## Qwen2.5-7B screening (replica_strict), batch 2 (2 requests)
    0.00  client request R1 starts
    0.00  client request R2 starts
    0.24  model request M1 sent
    0.24  model request M2 sent
   60.78  model reply M1: 1 proposal(s) p1
   60.83  tool call c1 sent (lookup...)
   61.09  model reply M2: 1 proposal(s) p2
   61.11  tool call c2 sent (lookup...)
   62.83  tool result of c1 readable
   62.84  model request M3 sent (returns result of p1)
   63.11  tool result of c2 readable
   63.13  model request M4 sent (returns result of p2)
  124.79  model reply M3: 1 proposal(s) p3
  124.82  tool call c3 sent (search...)
  125.08  model reply M4: 1 proposal(s) p4
  125.11  tool call c4 sent (search...)
  126.83  tool result of c3 readable
  126.83  model request M5 sent (returns result of p3)
  127.11  tool result of c4 readable
  127.13  model request M6 sent (returns result of p4)
  192.12  model reply M5: 1 proposal(s) p5
  192.15  tool call c5 sent (lookup...)
  192.38  model reply M6: 1 proposal(s) p6
  192.40  tool call c6 sent (lookup...)
  194.15  tool result of c5 readable
  194.16  model request M7 sent (returns result of p5)
  194.41  tool result of c6 readable
  194.42  model request M8 sent (returns result of p6)
  274.95  model reply M7: final text
  275.03  client response R1 ends
  275.36  model reply M8: final text
  275.40  client response R2 ends

## Qwen2.5-7B collection (Arm A), batch 1 (2 requests)
    0.00  client request R1 starts
    0.00  client request R2 starts
    0.33  model request M1 sent
    0.34  model request M2 sent
   65.04  model reply M1: 1 proposal(s) p1
   65.10  tool call c1 sent (lookup...)
   65.30  model reply M2: 1 proposal(s) p2
   65.32  tool call c2 sent (lookup...)
   67.11  tool result of c1 readable
   67.13  model request M3 sent (returns result of p1)
   67.33  tool result of c2 readable
   67.34  model request M4 sent (returns result of p2)
  142.61  model reply M3: 1 proposal(s) p3
  142.65  tool call c3 sent (search...)
  142.84  model reply M4: 1 proposal(s) p4
  142.86  tool call c4 sent (search...)
  144.65  tool result of c3 readable
  144.66  model request M5 sent (returns result of p3)
  144.86  tool result of c4 readable
  144.87  model request M6 sent (returns result of p4)
  218.50  model reply M5: final text
  218.56  client response R1 ends
  218.82  model reply M6: final text
  218.85  client response R2 ends

## Qwen2.5-7B collection (Arm A), batch 2 (2 requests)
    0.00  client request R1 starts
    0.00  client request R2 starts
    0.23  model request M1 sent
    0.23  model request M2 sent
   58.67  model reply M1: 1 proposal(s) p1
   58.71  tool call c1 sent (lookup...)
   58.97  model reply M2: 1 proposal(s) p2
   58.99  tool call c2 sent (lookup...)
   60.72  tool result of c1 readable
   60.72  model request M3 sent (returns result of p1)
   60.99  tool result of c2 readable
   61.00  model request M4 sent (returns result of p2)
  113.59  model reply M3: 1 proposal(s) p3
  113.61  tool call c3 sent (search...)
  113.76  model reply M4: 1 proposal(s) p4
  113.78  tool call c4 sent (search...)
  115.62  tool result of c3 readable
  115.62  model request M5 sent (returns result of p3)
  115.78  tool result of c4 readable
  115.79  model request M6 sent (returns result of p4)
  162.41  model reply M5: final text
  162.46  client response R1 ends
  162.62  model reply M6: final text
  162.64  client response R2 ends

## Llama 3.2 3B screening (Arm B), batch 1 (2 requests)
    0.00  client request R2 starts
    0.00  client request R1 starts
    0.66  model request M1 sent
    0.66  model request M2 sent
   33.16  model reply M2: 1 proposal(s) p2
   33.20  tool call c1 sent (lookup...)
   33.28  model reply M1: 1 proposal(s) p1
   33.30  tool call c2 sent (lookup...)
   35.20  tool result of c1 readable
   35.21  model request M3 sent (returns result of p2)
   35.31  tool result of c2 readable
   35.32  model request M4 sent (returns result of p1)
   66.81  model reply M3: 1 proposal(s) p3
   66.84  tool call c3 sent (search...)
   66.92  model reply M4: 1 proposal(s) p4
   66.94  tool call c4 sent (search...)
   68.84  tool result of c3 readable
   68.85  model request M5 sent (returns result of p3)
   68.94  tool result of c4 readable
   68.95  model request M6 sent (returns result of p4)
   97.36  model reply M5: 1 proposal(s) p5
   97.39  tool call c5 sent (lookup...)
   97.47  model reply M6: 1 proposal(s) p6
   97.49  tool call c6 sent (lookup...)
   99.39  tool result of c5 readable
   99.40  model request M7 sent (returns result of p5)
   99.49  tool result of c6 readable
   99.50  model request M8 sent (returns result of p6)
  132.68  model reply M7: 1 proposal(s) p7
  132.72  tool call c7 sent (order...)
  132.79  model reply M8: 1 proposal(s) p8
  132.81  tool call c8 sent (order...)
  134.72  tool result of c7 readable
  134.73  model request M9 sent (returns result of p7)
  134.82  tool result of c8 readable
  134.82  model request M10 sent (returns result of p8)
  166.68  model reply M9: 1 proposal(s) p9
  166.70  tool call c9 sent (check...)
  166.80  model reply M10: 1 proposal(s) p10
  166.81  tool call c10 sent (check...)
  168.71  tool result of c9 readable
  168.72  model request M11 sent (returns result of p9)
  168.82  tool result of c10 readable
  168.83  model request M12 sent (returns result of p10)
  205.62  model reply M11: 1 proposal(s) p11
  205.64  client response R1 ends
  205.79  model reply M12: 1 proposal(s) p12
  205.81  client response R2 ends

## Llama 3.2 3B screening (Arm B), batch 2 (2 requests)
    0.00  client request R2 starts
    0.00  client request R1 starts
    0.24  model request M1 sent
    0.24  model request M2 sent
   33.09  model reply M2: 1 proposal(s) p2
   33.13  tool call c1 sent (lookup...)
   33.23  model reply M1: 1 proposal(s) p1
   33.25  tool call c2 sent (lookup...)
   35.14  tool result of c1 readable
   35.15  model request M3 sent (returns result of p2)
   35.25  tool result of c2 readable
   35.26  model request M4 sent (returns result of p1)
   65.74  model reply M3: 1 proposal(s) p3
   65.77  tool call c3 sent (search...)
   65.88  model reply M4: 1 proposal(s) p4
   65.89  tool call c4 sent (search...)
   67.78  tool result of c3 readable
   67.78  model request M5 sent (returns result of p3)
   67.90  tool result of c4 readable
   67.91  model request M6 sent (returns result of p4)
  102.06  model reply M5: 1 proposal(s) p5
  102.09  tool call c5 sent (lookup...)
  102.18  model reply M6: 1 proposal(s) p6
  102.20  tool call c6 sent (lookup...)
  104.10  tool result of c5 readable
  104.10  model request M7 sent (returns result of p5)
  104.21  tool result of c6 readable
  104.21  model request M8 sent (returns result of p6)
  158.54  model reply M7: final text
  158.58  client response R1 ends
  158.66  model reply M8: final text
  158.69  client response R2 ends
