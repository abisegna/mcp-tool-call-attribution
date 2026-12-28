# Deviations and post hoc elements
- D1. gateway19.py differs from the Phase 18 gateway by on-disk cap counters (declared in the protocol, frozen before collection).
- D2. Code fixtures before the freeze reused the two independent screening batches of Phase 18 under Phase 19 names; they are in no estimate.
- D3. Four machines instead of one: randomised block order holds within each application (declared in the protocol).
- D4. Written after collection, without touching frozen files: ing19.sh (ingestion wrapper), manifest_executed.csv, costs_actual.csv,
  software_versions_observed.csv, RESULTS.md and the other reports, reproduce.sh, make_packages19.py.
- D5. No batch repeated or replaced; no analysis choice changed after seeing data; no sensitivity analysis was needed.
- D6. Local freeze only (commit and SHA-256); no public preregistration.
- D7. The shareable package omits cloud/worker19.sh and ing19.sh because they contain machine-internal paths; both are in the private package
  and worker19.sh is hashed in FROZEN19.json.
