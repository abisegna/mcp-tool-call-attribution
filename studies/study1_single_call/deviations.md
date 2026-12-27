# Deviations
## Before the freeze (technical choices, documented)
1. JISA_v11_4.pdf not available in the workspace; the Appendix B text was not checked. Method = Phase 8 code.
2. RAGFlow sends no cancellation notification: disconnect used as a separate, non-pooled stratum (protocol.md).
3. "Immediate" deadline defined as origin+0.5 s; a deadline uses only responses already received.
4. Ids added by an active adapter in the proxy (request headers).
5. Development: the first RAGFlow smoke units failed because free disk was below Elasticsearch's flood-stage watermark; images pulled by
   Phase 9 itself are removed per block to keep space. No pre-existing image or data is removed.
6. First AnythingLLM smoke: the auditor did not fire (adapter log bypassed by a later addon); the auditor now reads view B only.
7. Collection order by application block (A-AnythingLLM, B-AnythingLLM, control, A-RAGFlow, B-Chat UI, B-Flowise) to fit the disk.
## After the freeze
1. No unit was retried, added or removed; no frozen file changed.
2. Post hoc: `posthoc_deadline.py` reports the answer to each scheduled status query regardless of arrival time, because answers to the +5 s
   query arrived 6-24 ms after the frozen cut. The frozen tables are unchanged and primary.
3. Written after the freeze (read-only on the data): export9.py, reproduce_tables.py, reproduce_full.sh, the Das scripts (mapping fixed
   before E9-A scoring) and the documents. The supplement plan and code were recorded before any E9-B unit completed.
4. TraceWeaver full text not retrieved (publisher bot check); matrix column limited to abstract and metadata.

