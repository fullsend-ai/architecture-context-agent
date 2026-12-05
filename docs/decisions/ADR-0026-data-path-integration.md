# ADR-0026: Anchor Pipeline Data Locations With `--data-path`

## Status

Accepted

## Date

2026-12-05

## Context

After the data split ([ADR-0025](ADR-0025-data-repository-split.md)), the
pipeline code lives in this repository while its inputs and outputs —
`platforms.yaml`, `overlays/` and `architecture/` — live in
`opendatahub-io/architecture-context`.

Every data location was a current-directory-relative default
(`platforms.yaml`, `overlays`, `architecture`, `checkouts`). The pipeline
therefore only worked when run from inside a data checkout. Its natural
runtime directory is now this repository, where the code, the `uv`
environment and the Makefile live.

Two further problems made this unreliable:

- Only `generate-index` and `pipeline` exposed `--platforms-file`. Every other
  phase loaded `platforms.yaml` from the current directory regardless.
- `all` hardcoded `architecture` for each phase and for the `--clean` step. It
  had no `--architecture-dir` flag, so its output location could not be moved.
  It also lacked `--platforms-file` and `--overlays-dir`.

The follow-up fix commit closed these gaps: `all` now declares
`--architecture-dir`, `--platforms-file` and `--overlays-dir`, and routes them
to every phase.

## Decision

- Every subcommand accepts `--data-path <dir>`. In `lib/cli.py`,
  `parse_args()` resolves the data locations in one place, before dispatch:
  - platform config → `<dir>/platforms.yaml`
  - `--overlays-dir` → `<dir>/overlays`
  - `--architecture-dir` → `<dir>/architecture`
- A location flag passed explicitly takes precedence. To detect explicit
  values reliably, these flags default to `None` and are resolved by
  `apply_data_path()`. An explicit value equal to the old default, such as
  `--overlays-dir overlays`, therefore still counts as explicit.
- Without `--data-path`, unset locations get their previous
  current-directory defaults, so existing invocations are unchanged.
- `platforms_file` is attached to every subcommand when `--data-path` is set.
  Phases that load platform configuration (`fetch`, `discover-components`,
  `static-analysis`, `generate-architecture`,
  `generate-platform-architecture`, `check-eligibility`, `all`, `pipeline`)
  read it via `getattr(args, "platforms_file", "platforms.yaml")`.
- `all` gains `--architecture-dir`. It routes the architecture directory,
  platform config and overlays directory through the parsed arguments to
  every phase, the clean step and the final summary.
- `parse_args()` fails fast on an incomplete data checkout: an empty
  `--data-path` is rejected, and so is a *rebased* (not user-set)
  `<dir>/platforms.yaml` or `<dir>/overlays/` that does not exist. Without
  this, a wrong directory silently produced a degraded index, because the
  loaders return empty results for missing inputs. `<dir>/architecture/` is
  output and may not exist yet, so it is not checked; `--clean` treats a
  missing architecture root as nothing to clean.
- `checkouts/` and `logs/` intentionally stay in the runtime directory (this
  repository, where both are gitignored). `--data-path` does not rebase
  `--checkouts-dir`, because:
  - discovery resolves organization checkouts as `checkouts/<org>.<suffix>`
    relative to the current directory;
  - `discover-components --checkouts-dir` means a single organization
    directory, not the checkout root;
  - cloned sources should never land in the data checkout, which is
    delivered back by pull request.

## Consequences

Positive:

- The pipeline runs from this repository against any data checkout:
  `uv run python main.py all --data-path ../architecture-context --platform rhoai-3.7`.
- `--architecture-dir` is honored by `all`, including `--clean`.
- Running from inside a data checkout without `--data-path` keeps working.

Negative:

- Generated `architecture/` changes must be committed in the data checkout and
  delivered as a branch and pull request there. This repository does not
  automate that delivery.
- Generation sidecar state (`.generation/`, `.analyzer/`) lands in the data
  checkout alongside `architecture/`. Whether it is tracked is the data
  repository's `.gitignore` policy: `.generation/structured*` is covered
  there, `.analyzer/` is not yet (tracked in a separate data-repository
  change).
- `component-map.json` stores absolute checkout paths, so the first run after
  migrating to the split layout needs `--force` to rediscover components.
- `--platforms-file` and `--overlays-dir` exist only on `generate-index`,
  `pipeline` and `all`; `--checkouts-dir` exists only on some subcommands.
  Other config-consuming subcommands get platform config solely through
  `--data-path`.
- `build-embedded` (`src/arch-query`) still embeds `../../architecture`
  relative to itself and has no data-directory override (possible follow-up).
- No CI contract test yet checks this repository's loader against the data
  repository's `platforms.yaml` (possible follow-up).
