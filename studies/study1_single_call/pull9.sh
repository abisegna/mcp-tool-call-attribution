#!/usr/bin/env bash
# pull9.sh APP... : images of the frozen Phase 3.2 baseline, by repository digest (public registry mirror)
cd "$(dirname "$0")/.."
for app in "$@"; do
  python3 -I -c "import json
for i in json.load(open('phase3_2/work/baseline/$app/images.json')): print(i['ref'], i['repo_digests'][0])" | while read ref dig; do
    docker image inspect "$ref" >/dev/null 2>&1 && continue
    for t in 1 2 3 4 5; do docker pull -q "$dig" >/dev/null && break; sleep 30; done; docker tag "$dig" "$ref"; echo "pulled $ref"; done
  df -h / | tail -1
done
