# Problems
- Arm A, AnythingLLM block 1: two four-request batches (rep-V06-s3-n4-b1, rep-V06-s2-n4-b1) ended with all four requests failing ("remote end closed connection" after 600 s, the client time-out); 8 calls each were captured and scored. Kept, not rerun. Same machine; its other two batches completed.
- Arm A, Chat UI: 48 of 60 requests did not follow the expected sequence (the model proposed dependent steps together, with placeholder arguments).
- Arm B: Llama 3.2 3B never grouped proposals; Flowise returned HTTP 500 to both clients in one check; Chat UI looped on single calls.
- No derivation script exists for the 70 / 31 / 54 s time units; the Chat UI value does not correspond to "first content" as worded.
- No capture, reference or freeze failure; 0 conflicting references.
