# Generic Autonomous Spacecraft Design System

## Project Status

This project is complete and accepted for the scope `reproducible_multi_mission_autonomous_pdr_support`.

- Workflow version: `0.47.0`
- Freeze contract: `1.1`
- Capability-promotion policy: `1.1`
- Required runtime: Python `3.11`
- Final acceptance: `accepted_for_project_convergence`
- Frozen logical interfaces: `22`, with zero drift at final acceptance
- Unified quick regression: `55/55` passed

The workflow has demonstrated reproducible closure for:

- a hundred-kilogram-class Earth-observation spacecraft;
- a constrained lunar 12U observation spacecraft; and
- an unconstrained-volume LEO communications spacecraft.

All three reference missions pass physics, engineering simulation, final verification, workflow convergence, and PDR-support gates. CDR, manufacturing, procurement, regulatory, qualification, and flight release remain blocked until real external evidence is supplied.

## Purpose and Engineering Boundary

The system converts user mission requirements into a traceable preliminary spacecraft design through mission-family routing, shared-state multi-Agent negotiation, physics and energy closure, engineering simulation, report generation, and interface-aware CAD envelope generation.

The workflow must not:

- copy a detailed reference spacecraft as a generated design;
- impose arbitrary mass or volume ceilings unless the user explicitly requires them;
- weaken physics, robustness, uncertainty, evidence, or verification gates to force a pass;
- fabricate supplier, manufacturing, regulatory, qualification, or test evidence; or
- represent PDR-support output as unattended CDR or flight-release authority.

Physical correctness and conservation laws take priority over optimization targets.

## Runtime

Project root:

```text
F:\cubeset\cubesat_mvp
```

Use only the existing Python 3.11 interpreter:

```text
F:\conda\envs\cubesat_env\python.exe
```

API and model credentials are stored locally in `.env`. Do not copy secrets into documentation, reports, task states, or source code.

## Main Commands

```powershell
# Final project acceptance and full validation
F:\conda\envs\cubesat_env\python.exe scripts\validation\run_project_final_acceptance.py --full-validation

# Unified regression profiles
F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py quick
F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py core
F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py full

# Cross-family release matrix
F:\conda\envs\cubesat_env\python.exe scripts\release\run_cross_family_release_matrix.py

# Frozen-interface drift audit
F:\conda\envs\cubesat_env\python.exe scripts\release\audit_post_freeze_changes.py

# UTF-8 gate
F:\conda\envs\cubesat_env\python.exe scripts\validation\check_text_encoding.py
```

Use `scripts\release\generate_convergence_release.py --rebaseline` only after an approved post-freeze change. Ordinary release generation must not overwrite the immutable baseline.

## Architecture Map

- `spacecraft_design/workflow/`: requirement compilation, design loops, proposals, and orchestration support.
- `spacecraft_design/agents/`: workflow coordination, Agent registration, negotiation, and cross-domain routing.
- `spacecraft_design/gates/`: knowledge, evidence, physics, robustness, and publication gates.
- `spacecraft_design/integration/`: product, transport, tool, and environment interfaces.
- `spacecraft_design/engineering/`: reusable orbit, payload, power, thermal, propulsion, structure, telecom, operations, simulation, and CAD models.
- `spacecraft_design/missions/`: mission profiles, mission-family routing, and task construction support.
- `spacecraft_design/validation/`: importable validation support.
- `rag/`: document extraction, indexing, evidence policy, and hybrid retrieval.
- `configs/`: workflow contracts, mission families, constraints, materials, and simulation configuration.
- `tests/`: focused regression and workflow tests.
- `tasks/`: active mission states, reports, CAD, simulation results, and historical deliveries.

The detailed source map is in `doc/framework/project_structure.md`.

## Knowledge Base

The document manifest is the only source-of-truth for ingestion:

```text
doc/document_manifest.yaml
```

Knowledge directories have distinct roles and are not duplicate databases:

- `doc/raw/`: retained legacy production-approved sources registered by the manifest.
- `doc/production_raw/`: preferred location for production-eligible source documents.
- `doc/case_quarantine/`: evaluation-only mission cases that cannot enter production retrieval.
- `doc/extracted/`: generated normalized text and metadata.
- `doc/chunks/chunks.jsonl`: generated retrieval chunks.
- `doc/indexes/keyword_index.json`: lexical retrieval index.
- `doc/indexes/constraint_cards.jsonl`: explicit engineering constraint cards.
- `doc/indexes/vector_index.json`: embedding index.

Source files must not be deleted merely because extracted text or index records exist. Before removing a source, update the manifest, rebuild all derived artifacts, and run knowledge and encoding validation.

## Release and Change Control

The converged release package is:

```text
doc/framework/convergence_release_v0.47.0
```

Post-freeze changes are governed by:

- `configs/post_freeze_change_control.yaml`
- `doc/framework/post_freeze_change_control.md`
- `doc/framework/change_requests/`

Any frozen-file hash drift blocks release until it has an exact approval record, required validation evidence, and an explicit controlled rebaseline.

## Handover Documents

Read in this order when starting a new development task:

1. `doc/framework/project_completion_status.md`
2. `doc/framework/project_final_acceptance.md`
3. `doc/framework/task_capability_closure_plan.md`
4. `PROJECT_MEMORY.md`
5. `CHANGELOG.md`

Significant future changes must update both `PROJECT_MEMORY.md` and `CHANGELOG.md`.
