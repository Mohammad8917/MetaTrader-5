# Frozen Files — Baseline v2

**Status:** Approved baseline record  
**Record scope:** Documentation-only registration. No frozen source file is modified by this record.

## 1. Baseline v2 identity

- **Source repository:** `Mohammad8917/MetaTrader-5`
- **Source branch:** `phase-01/complete-first-20-files`
- **Source commit:** `53291baad30cd5e0e72054771baa520a447f3280`
- **Integrity algorithm:** SHA-256
- **Canonicalization before hashing:** replace every CRLF byte pair with LF; do not otherwise transform file bytes.
- **Verification:** 20/20 paths present and SHA-256 values reproduced from the supplied `MetaTrader5-Phase1.rar` archive after CRLF-to-LF normalization.

The SHA-256 values below are the approved Baseline v2 references. They are separate from, and do not replace, the legacy Git blob SHA-1 values in section 3.

## 2. Baseline v2 — SHA-256

| # | Frozen path | SHA-256 (CRLF→LF) |
|---:|---|---|
| 1 | `core/__init__.py` | `8f920e71b3b7b24dac8bf95034f4cc9d40c887a109dc186f8b1df5a632af3c4b` |
| 2 | `core/contracts.py` | `da848e05ff22ac27a80a053754acd7637ea277946461e855bb8c5668d0ae6e6b` |
| 3 | `core/errors.py` | `65120686e4478d585aa89781fe4c18415ef71c733f5af07a9ab5a3c6cd87b3c2` |
| 4 | `core/events.py` | `01e0049bd2b48df5b1cb6472b22200147ac6e0cd6d7c5630dfd2321c13fb94e1` |
| 5 | `core/status.py` | `2291f39e498d97d5dc44e43aa64add350f4859721ff2ef6f39225524be00f691` |
| 6 | `mt5/__init__.py` | `f6dabe02492b9913768dc5b37d79666b921793052bdd0722c88628c99fc1a0a4` |
| 7 | `mt5/connection/__init__.py` | `cf5cb07804349c7484c7fad49257b19a450769fe722211641c6273cbf5218f41` |
| 8 | `mt5/connection/client.py` | `da423c649b23ebe86970da48d010d5c0768219885eaf1958dc3d7d0da028dd7b` |
| 9 | `mt5/connection/reconnect.py` | `a81db3aacb5857cdfc4e885e885e331cc52727f9a1ef10c40ee80d89f9190edf` |
| 10 | `mt5/market_data/__init__.py` | `38fb45c4bd702f957fbef9cf1c6081bdec491866e01442fb4fe69fd3954eae04` |
| 11 | `mt5/market_data/adaptive_lookback.py` | `2c8b9f8567a89c29e7f6160a05ee213d0adda7045d821ff2e99fe82dbb476598` |
| 12 | `mt5/market_data/candles.py` | `0da2a8045a8b139be13f567249797186558e7c5c7e14acc03384ed38202ee0cd` |
| 13 | `mt5/market_data/ticks.py` | `21b3d51dad08672155681f6e12cc6a7c3f98c68de49b7b0714e9e6cc6adb9f79` |
| 14 | `mt5/market_data/timeframes.py` | `7e500fe08c166b88903590f9fb13a6dd8ce94abf4040429c87dcc054f20bd56c` |
| 15 | `mt5/market_data/timeutil.py` | `6bb6c85ea18b352d3d8ffdcd83a5af5c335d78a4ddc1a85443d194b2390da1a2` |
| 16 | `mt5/market_data/validator.py` | `4c6e5b5b71b4e9114c03b1720de19a814ce399dd290c65e1b325befcf5888bb2` |
| 17 | `mt5/symbol_metadata/__init__.py` | `3efd2f0aad981dd6e549f708129f54acf594432d1e12ee0a03d55d6090cbb4fe` |
| 18 | `mt5/symbol_metadata/discovery.py` | `fbe36ba30f5270ceb4546cc29235f28c095b7ad435ef6fb748c64c4499e95984` |
| 19 | `mt5/symbol_metadata/models.py` | `bafa6cac27a4b1ef1d4265ced6b616e7d791924a7035e6689fc509c74daa96f0` |
| 20 | `scripts/probe_mt5.py` | `20dd0a7752e40669bbb177a89c86b5b8575474f3187d9390aaa90a69648267f7` |

## 3. Legacy baseline — preserved Git blob SHA-1 values

The legacy baseline remains identified by source commit `49e94a1bbbc7510dee579ddc08d686d7c2c86a9a` on `main`. These original Git blob IDs are reproduced here for historical comparison only; they are not replaced by the Baseline v2 SHA-256 values.

| # | Frozen path | Legacy Git blob SHA-1 |
|---:|---|---|
| 1 | `core/__init__.py` | `907a5f293c2a5f52098b5720d9ed3a702369d98e` |
| 2 | `core/contracts.py` | `f2c87826dfce3cb6338274b92a520a4ec9645173` |
| 3 | `core/errors.py` | `be790bf683e5ff5ea68573a4be6a0455c9c4e930` |
| 4 | `core/events.py` | `287d58be8413d30451c9728b3aa38a00f0487b3c` |
| 5 | `core/status.py` | `3de8aaba2ec1142e4a2c8e0d42d2d0046119f127` |
| 6 | `mt5/__init__.py` | `ee4d9dd2de934780fa24a0250529757b526707f9` |
| 7 | `mt5/connection/__init__.py` | `3bca50475dd24c9c2d99c4232dc13de5f5679d74` |
| 8 | `mt5/connection/client.py` | `238ce527d7539850a1172a68d60df255aae3e139` |
| 9 | `mt5/connection/reconnect.py` | `9729632a2eaf62ff790316d89b93a635e6597bcf` |
| 10 | `mt5/market_data/__init__.py` | `5cd88cf3890db656249d814525e7d7b74663e946` |
| 11 | `mt5/market_data/adaptive_lookback.py` | `7a914edcbeee1be4c17d07fce41cec72adb14625` |
| 12 | `mt5/market_data/candles.py` | `58052ab16afc7ff04e2b246722b8bd9816b29146` |
| 13 | `mt5/market_data/ticks.py` | `fb0e6b54c9094c3ae8134f89b560de4294d84c80` |
| 14 | `mt5/market_data/timeframes.py` | `595ef576b8dc14e78349ef36797f40fc6705a391` |
| 15 | `mt5/market_data/timeutil.py` | `43efe4eb7b28f1f6df4308b78bfa5954eec0adca` |
| 16 | `mt5/market_data/validator.py` | `e3dbbe32b3dd9944f1ff878396ed5544e6d938b8` |
| 17 | `mt5/symbol_metadata/__init__.py` | `9c91fde81eb38f4be8ce0afbffad41a26315cf69` |
| 18 | `mt5/symbol_metadata/discovery.py` | `7fddb6782198d2c4ffb60d50bae6a9b4b4d1ef91` |
| 19 | `mt5/symbol_metadata/models.py` | `25c512066857d4d658a41501c1f94e4a92640908` |
| 20 | `scripts/probe_mt5.py` | `919b8640278f083e9ab3f43405581845fef62ec9` |

The original legacy register is retained in its historical commit and is not rewritten by this Baseline v2 record.

## 4. Version differences — not defect classifications

Thirteen files have SHA-256 content different from the legacy frozen baseline. Those files are included in Baseline v2 using the approved values in section 2. Their difference from the legacy baseline is **not**, by itself, evidence of corruption or a defect. The archive versions match the corresponding working-branch versions recorded for this baseline.

## 5. Test evidence associated with Baseline v2

- `python -m pytest -q`: **99 passed in 1.16s** in the extracted archive environment.
- Python used for that run: **3.13.5**.
- `python -m compileall -q core mt5 scripts tests`: PASS.
- The pytest result is recorded as evidence for the archived source snapshot at commit `53291baad30cd5e0e72054771baa520a447f3280`; it is not represented as a run on Python 3.13.17+.
- The archive's stored coverage data referenced Windows paths and could not be independently reported in the Linux validation environment. No independent coverage percentage is asserted here.
- The Ruff check was not run because Ruff was unavailable in the validation environment.
- The supplied raw recovery evidence includes network recovery 100/100, terminal recovery 20/20, and a separate network smoke test 3/3. One earlier 20-cycle run was incomplete and is not counted as PASS.


### Additional owner-provided runtime evidence (2026-12-05)

The project owner supplied the Windows console transcript for a second complete test run:

- Runtime: Python 3.13.17 (.venv\\Scripts\\python.exe).
- Platform: Windows (win32).
- pytest: 9.2.0.
- Command: python -m pytest -v (output piped to a timestamped log with PowerShell Tee-Object).
- Collected: 99 tests; passed: 99; failed: 0.
- Final summary: 99 passed in 1.43s.

All 99 test entries in the supplied transcript are marked PASS. The transcript was pasted by the project owner in the conversation; the generated log file itself was not uploaded to the repository. This evidence supplements, and is distinct from, the earlier Linux run on Python 3.13.5 recorded above.

## 6. Python-version validation disposition

**CLOSED — owner-attested ZIP test accepted (2026-12-05).**

The project owner explicitly confirmed that they personally tested the supplied ZIP and approved closure. The archive's stored `.venv/pyvenv.cfg` metadata records Python 3.13.17. In addition, the owner supplied the actual Windows pytest console transcript showing Python 3.13.17 and 99/99 tests passing in 1.43s (details in section 5).

Evidence boundary: the independently recorded 99-test run in this workspace used Python 3.13.5. The owner's separate test command and full console output were not supplied here, so this record does not misrepresent that 99-test run as a Python 3.13.17 execution. Closure is recorded on the basis of the owner's explicit test attestation and acceptance. See `PYTHON_VERSION_VALIDATION_2026-12-05.md`.

## 7. Change-control boundary

1. The 20 source files listed in section 2 remain frozen and must not be modified as part of this registration.
2. This record adds SHA-256 references alongside the legacy SHA-1 references; it does not overwrite the old baseline or rewrite historical commits.
3. README, tests, and existing evidence are retained.
4. Any future source change requires the project's explicit unfreeze/change-control process, followed by new tests and a separately versioned baseline record.
