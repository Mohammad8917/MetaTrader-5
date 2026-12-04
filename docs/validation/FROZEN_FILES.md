# FROZEN FILE REGISTER

> **FROZEN — DO NOT MODIFY WITHOUT FORMAL UNFREEZE APPROVAL.**
>
> These exact file contents are frozen at baseline commit
> `49e94a1bbbc7510dee579ddc08d686d7c2c86a9a` on `main`.
> Any change, deletion, or rename requires an explicitly approved unfreeze process.
> The SHA values below are Git blob IDs and are the integrity references for this baseline.

## Validation status and scope

- Recorded test outcomes: see [MT5_TEST_RESULTS.md](./MT5_TEST_RESULTS.md).
- Evidence register: see [MT5_TEST_EVIDENCE.md](./MT5_TEST_EVIDENCE.md).
- The reports record successful listed test runs, including the accepted two-hour stability run and 100-cycle network recovery run.
- These results are **not** an independently verified, project-wide final acceptance. The exact source revision used for the local test runs and raw machine-generated artifacts remain pending traceability.
- The first 20 code files were described by the project README as an initial scaffold. Freezing them preserves the exact baseline; it does not certify that their implementation is complete.

## Frozen baseline

| # | Path | Git blob SHA at baseline |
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
| 21 | `docs/validation/MT5_TEST_RESULTS.md` | `2eeb4d280321bf2390aa3515b5f3ea3b0e4d07e3` |
| 22 | `docs/validation/MT5_TEST_EVIDENCE.md` | `d194ad5f9236237ee5a9ccb0cd5a46784854c72d` |

## Change-control policy

1. Do not edit, reformat, rename, move, or delete any listed file as part of routine work.
2. Any proposed change must first identify the exact requirement, reason, impact, tests, and rollback plan.
3. The freeze must be explicitly lifted through a reviewed and approved pull request before a listed file is changed.
4. After an approved change, rerun the required tests and create a new freeze baseline with refreshed blob SHAs. Do not silently overwrite this register.
5. The pull-request guard workflow rejects changes to the frozen paths. Repository administrators must also enable branch protection and require that check; a workflow alone cannot prevent direct pushes that bypass pull-request checks.

## Important distinction

This is a **content baseline freeze**, not a claim that GitHub has made the files technically immutable for repository administrators. Branch protection/rulesets are required to enforce the pull-request path for everyone with write access. Repository administrators with bypass permissions may still be able to override controls.
