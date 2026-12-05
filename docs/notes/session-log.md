# Session log

## 2026-11-23 — Data Registry architecture status

Verified the merged Feast module-operator PR #27 and platform operator PR #4232 against current upstream code. Updated overlay 0031 from in review to merged with direct provenance and a release-availability qualification. The overlay linter passed for all 37 overlays; `git diff --check` passed.

## 2026-12-05 — `--data-path` integration with the data repository

Added `--data-path` to every subcommand (issue #4, ADR-0026). It rebases unset `platforms.yaml`, `overlays/` and `architecture/` locations onto a data checkout; explicit flags win, and unset behavior is unchanged. Threaded the platform config path into every phase that loads it. Fixed `all` ignoring the architecture directory in phase arguments, the `--clean` step and the summary. `checkouts/` and `logs/` stay in the runtime directory. Added README/AGENTS.md integration notes and unit tests for normalization and orchestration routing.
