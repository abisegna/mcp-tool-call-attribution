# Phase 16 - problems and limits
1. No scientific sample exists: every figure comes from twelve technical checks of two requests each.
2. The checks used a smoke-only wording, not the two formulations of Study 6.
3. Models were screened for the capability under study (declared before the tests); two candidates failed, none passed.
4. Mistral's failure to call tools was not diagnosed (model behaviour or engine parsing of its syntax).
5. Machine: the local one only; no cloud machine was used.
6. Disk: two unused Qwen copies from the first pilot and an old scanner cache, outside Phases 9-15.1, were deleted to
   make room; the Mistral weights (4.4 GB) stay in the working area and are not redistributed.
7. No FROZEN16.json: the freeze was to precede the first scientific batch, which never ran. Local commits record the
   order plan -> checks -> addendum -> checks.
