# Additional derived data for Appendix C

Run `python3 extensions/check.py` from the repository root. The script checks internal consistency and recomputes counts from anonymised records. It cannot regenerate predictions, bootstrap intervals or altered traffic from aggregates. No raw messages, user identifiers, private reference maps or third-party software are included.

| Table | Files | Interpretation |
|---|---|---|
| C.1 | ablation.csv | Counts by sample, application and set of constraints. Use scope = all for pooled rows. Study 3 main and fault samples are separate. The independent enumeration used a common parser. The CSV reports aggregate outcomes, not candidate sets. |
| C.2 | evidence_loss.csv | C0 is the original Study 6 sample. C3a and C3b remove one and two events. C3c interrupts backend observation and C3d interrupts both observation points. C3e removes the client record of one request and the backend events of another. These are constructed views, not independent incidents. |
| C.3 | trusted_links.csv, clock_sensitivity.csv | Selected summaries transcribed from the offline analysis tables. Trusted links use reference evidence. Timing tests change one parameter at a time in milliseconds. Floor is the timestamp resolution. Percentages are rounded. |
| C.4 | restart_batches.csv, restart_summary.csv | One derived record per batch, excluding the pilot. Controls have fault = none. ref_strong counts scored calls. The two one-sided bounds assume independent batches with common risk and use different denominators. The deciding-batch analysis was retrospective. |
| C.5 | nemo_by_app.csv, nemo_methods.csv, nemo_turns.csv | Mistral Nemo Instruct 2407, 12B, descriptive evaluation after failed screening. Grouped counts replies with multiple proposals, including partial returns. This is not a successful replication of the main workload. |

V06 denotes AnythingLLM, V07 Chat UI and V08 Flowise. The tables count calls unless a column explicitly refers to batches, views, requests, proposals or replies. A wrong unique assignment is recorded as false_consensus. Empty fields denote unavailable or inapplicable quantities. Code is MIT licensed and the derived data and documentation use CC BY 4.0, as in the repository root.
