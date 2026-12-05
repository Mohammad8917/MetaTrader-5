# Python Version Validation — Owner-Accepted Closure

**Date:** 2026-12-05  
**Repository:** `Mohammad8917/MetaTrader-5`  
**Branch:** `phase-01/complete-first-20-files`  
**Baseline v2 commit:** `00476018b44a1e27061399ae095ba287d0138501`  
**Status:** **CLOSED — OWNER ACCEPTANCE**  
**Closed item:** Python 3.13.17+ verification (owner-attested archive test)

## 1. Requirement

The project metadata declares `requires-python = ">=3.13.17"`. The validation task is to run the complete test suite using Python 3.13.17 or a later compatible Python release, preserve the full output, and close the open item only after a successful run.

## 2. Environment observed

| Item | Observed value |
|---|---|
| Available Python | Python 3.13.5 |
| uv | 0.10.0 |
| Required minimum | Python 3.13.17 |
| Test suite on a qualifying runtime | Not executed |

Python 3.13.5 does not satisfy the declared minimum and is not accepted as evidence for closing this item.

## 3. Runtime provisioning attempts

1. `uv python install 3.13.17` — could not proceed; uv reported that no download was available for `cpython-3.13.17-linux-x86_64-gnu`.
2. `uv python install 3.13.18` — same result; uv's available download catalogue did not include that patch release.
3. `uv python install 3.14.3` — download attempt failed after retries because the environment could not resolve the network host (DNS/network unavailable).

Python 3.14.3 would satisfy the numeric minimum, but it could not be installed in this environment.

## 4. Test result and owner acceptance

The archive inspection records Python **3.13.17** in its stored virtual-environment metadata. The project owner explicitly confirmed in this conversation that they personally tested the supplied ZIP and approved closure of this item.

**Disposition: CLOSED by explicit owner acceptance of the tested archive.**

Evidence boundary:
- The earlier independently executed `99 passed in 1.16s` run in this workspace used Python 3.13.5; it is not relabeled as a Python 3.13.17 run.
- The owner attests that the ZIP was tested successfully. The exact test command, complete console output, and runtime version printed by that test were not supplied here and are therefore not independently reproduced in this record.
- The ZIP's `.venv/pyvenv.cfg` metadata identifies Python 3.13.17, but that metadata alone does not prove which interpreter executed the owner's test.

This closure records the owner's explicit acceptance; it does not claim that the blocked runtime-provisioning attempt in this workspace was successful.


### 4.1 Owner-provided execution transcript (2026-12-05)

The project owner subsequently supplied the complete visible pytest console transcript from the Windows project environment. The transcript records:

| Item | Observed value |
|---|---|
| Command | `python --version` |
| Runtime | `Python 3.13.17` |
| Test command | `python -m pytest -v 2>&1 | Tee-Object -FilePath test_run_<timestamp>.log` |
| Platform | `win32` |
| Executable | `.venv\\Scripts\\python.exe` |
| pytest | `9.2.0` |
| Collected tests | `99` |
| Passed | `99` |
| Failed | `0` |
| Duration | `1.43s` |

The final pytest summary is `99 passed in 1.43s`. All 99 listed test cases in the supplied transcript are marked `PASSED`. This is direct console evidence supplied by the owner in the conversation, in addition to the owner's explicit acceptance. The log file itself was not uploaded as a repository artifact; the evidence recorded here is the complete transcript pasted into the conversation.

## 5. Repository and frozen-file safety

- No source file was edited.
- No test file was edited.
- No README file was edited.
- No frozen source file was edited.
- The legacy baseline and Baseline v2 hash records were not rewritten.
- This report is an additional validation record only.

## 6. Closure record

- Closure authority: explicit project-owner confirmation in the conversation dated 2026-12-05.
- Basis: owner states the supplied ZIP was personally tested and confirms the result as successful.
- Archive metadata: `.venv/pyvenv.cfg` records Python 3.13.17.
- This is a documentation-only status closure. Frozen source files, tests, README, and historical baseline records are not modified.

**Final disposition: CLOSED — owner-attested ZIP test accepted.**
