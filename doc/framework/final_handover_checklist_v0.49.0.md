# Final Handover Checklist v0.49.0

## Baseline

- Workflow: `0.49.0`.
- Git engineering baseline: tag `v0.49.0`, commit `42b70d2dd3244a9e5b145ddd8a706cbdd509a0f3`.
- Freeze contract: `1.1`.
- Frozen logical interfaces: `22`, zero drift.
- Accepted scope: `reproducible_multi_mission_autonomous_pdr_support`.

## Delivery Profiles

- Core archive: `dist/cubesat_sandbox_v0.49.0_core.zip`.
- Knowledge archive: `dist/cubesat_sandbox_v0.49.0_knowledge.zip`.
- Each archive has a matching `.manifest.json` and `.sha256` sidecar.
- `dist/final_delivery_index_v0.49.0.json` records final archive identities after packaging.
- Credentials, `.env`, Git metadata, caches, generated tasks, and quarantined sources are excluded.

## Required New-User Sequence

1. Extract core and knowledge archives into one parent directory.
2. Create or select a Python 3.11 environment from `environment.yml`.
3. Run `scripts/cli.py sandbox-acceptance` offline.
4. Run `scripts/cli.py sandbox-init` and replace local `.env` provider placeholders.
5. Run `scripts/cli.py sandbox-validate`.
6. Edit `requests/mission_request.txt` and run `scripts/cli.py sandbox-design --llm-review`.
7. Confirm only eligible trade choices; never treat an LLM recommendation as a gate override.

## Acceptance Evidence

- Project acceptance: `project_final_acceptance.md`.
- Reproducibility evidence: `convergence_release_v0.49.0/`.
- External engineering closures: `task_capability_closure_plan.md`.
- Offline onboarding proof: `sandbox_delivery_acceptance.md`.
- Distribution description: `sandbox_distribution.md`.
- Development summary: `project_development_summary_v0.49.0.md`.

## Change Rule

The `v0.49.0` engineering tag is immutable. Documentation, presentation assets, or future capability work must use a later commit or tag. Any frozen-interface change requires an approved change request, validation evidence, and explicit controlled rebaseline.
