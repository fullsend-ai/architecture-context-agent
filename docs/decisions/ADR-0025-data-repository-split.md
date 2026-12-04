# ADR-0025: Split Generated Data Into a Data-Only Repository

## Status

Accepted

## Date

2026-12-04

## Context

This repository historically bundled the pipeline that generates the
architecture corpus with the corpus itself (`architecture/`, `overlays/`,
`platforms.yaml`). Consumer agents only need the generated data, and had to
look through the generating code to get it. External contributors submit
overlay PRs against the data, not the pipeline.

The repository was mirrored to `fullsend-ai/architecture-context-agent`
(full history, 2026-12-04) to become the pipeline/meta-harness side of the
split, while `opendatahub-io/architecture-context` was reduced to the
generated data only (PR #100 there).

## Decision

- This repository keeps the pipeline code and agent skills only.
- The generated data (`overlays/`, `architecture/`, `platforms.yaml`) stays
  in `opendatahub-io/architecture-context`, which runs the data-side
  validators (`lint_overlays.py`, `lint_platforms.py`) in its own CI.
- The data-side lint/build jobs and make targets are removed from this
  repository's CI (`check-architecture-changes`, `lint-overlays`,
  `lint-platforms`, `lint-architecture-docs`, `build`/`build-embedded`),
  and a `no-data-paths` CI job rejects pull requests that add or modify
  the data paths here.
- The embedded-binary build (`build-embedded`) requires the corpus and
  therefore runs where the data is available, not in this repository's CI.

This supersedes the CI-gate portions of ADR-0005, ADR-0006 and ADR-0012:
those validators are no longer part of this repository's CI.

## Consequences

Positive:

- Consumer agents read the data repo without the generating code in the way.
- Each repository's CI checks exactly what it contains.
- Data paths cannot silently reappear here (guarded in CI).

Negative:

- The embedded-binary build is no longer exercised in this repository's CI.
- The validator unit tests that loaded `scripts/lint_platforms.py` and
  `scripts/lint_overlays.py` were removed with them; the data repository
  runs the validators directly in CI but has no pytest runner for their
  unit tests (they can be migrated there if wanted).
