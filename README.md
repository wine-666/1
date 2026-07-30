# Generic Autonomous Spacecraft Design System

## Project Status

This project is complete and accepted for the scope `reproducible_multi_mission_autonomous_pdr_support`.

- Workflow version: `0.49.0`
- Freeze contract: `1.1`
- Capability-promotion policy: `1.1`
- Required runtime: Python `3.11`
- Final acceptance: `accepted_for_project_convergence`
- Frozen logical interfaces: `22`, with zero drift at final acceptance
- Unified quick regression: `66/66` passed in strict release mode
- Formal LLM self-evaluation coverage: `3/3`
- Offline sandbox handover acceptance: `10/10`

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
# First-time sandbox setup and offline configuration audit
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-init
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-validate
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-acceptance

# Build secret-free core and knowledge handover archives
F:\conda\envs\cubesat_env\python.exe scripts\cli.py release-sandbox

# List stable design, validation, release, and maintenance commands
F:\conda\envs\cubesat_env\python.exe scripts\cli.py --list

# Generic design from a registered mission profile
F:\conda\envs\cubesat_env\python.exe scripts\cli.py design-profile lunar_orbiter

# Generic design from user requirements
F:\conda\envs\cubesat_env\python.exe scripts\cli.py design-requirements "Design a lunar observation spacecraft"

# Generic design from an editable request file or terminal prompt
F:\conda\envs\cubesat_env\python.exe scripts\cli.py design-interactive --request-file requests\mission_request.txt --llm-review

# Recommended guided two-pass sandbox flow
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-design --llm-review

# Non-interactive confirmation of deterministic recommendations
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-design --accept-defaults --llm-review

# Resume an interrupted session without repeating a completed baseline
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-design --resume --llm-review

# Re-run after selecting an eligible candidate from docs\trade_decisions.md
F:\conda\envs\cubesat_env\python.exe scripts\cli.py design-interactive --request-file requests\mission_request.txt --decision-file requests\design_decision.json --incremental --llm-review

# Run advisory LLM review against an existing design state
F:\conda\envs\cubesat_env\python.exe scripts\cli.py review-design --state tasks\generated\REQUEST_ID\outputs\state\design_state.json

# Final project acceptance and full validation
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-acceptance --full-validation

# Formal mission self-evaluation coverage gate
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-self-reviews

# Unified regression profiles
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-tests quick
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-tests core
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-tests full

# Cross-family release matrix
F:\conda\envs\cubesat_env\python.exe scripts\cli.py release-matrix

# Frozen-interface drift audit
F:\conda\envs\cubesat_env\python.exe scripts\cli.py release-audit

# UTF-8 gate
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-encoding
```

Existing direct script paths remain supported. Use `scripts\cli.py release-package --rebaseline` only after an approved post-freeze change. Ordinary release generation must not overwrite the immutable baseline.

`sandbox-init` never overwrites an existing `.env` or mission request. Provider selection, endpoint URLs, model names, and credentials remain local in `.env`; reusable code accesses them only through `spacecraft_design/integration/providers.py`.

The first design writes `docs/trade_decisions.md`. Selectable decision IDs include `design_loop_candidate`, `solar_array_topology`, `propulsion_architecture`, and `product_candidate:<EVIDENCE_ID>`. Only candidates that pass deterministic domain rules are eligible. Product selections set evidence-review priority only and never promote supplier values into the engineering state. A user choice never overrides downstream physics, robustness, simulation, CAD, evidence, or final-verification gates.

LLM self-evaluation is advisory. Every accepted finding must cite an existing design-state path; unsupported citations are retained in a rejected-findings section. The workflow preserves authoritative JSON and Markdown and optionally renders `docs/llm_self_evaluation.pdf` through LibreOffice. LibreOffice discovery uses `LIBREOFFICE_PATH`, `PATH`, or the configured F-drive installation; its temporary user profile stays under the task QA directory. Missing PDF tooling does not block deterministic design release. The LLM cannot change the design or grant PDR, CDR, manufacturing, qualification, or flight authority.

`sandbox-design` is the recommended new-user entry. It runs an automatic deterministic baseline, displays only eligible trade candidates, persists confirmed choices, incrementally recalculates affected domains, and writes `guided_design_session.json` as a secret-free acceptance receipt. `requests/guided_session_state.json` permits interruption recovery only when both the request hash and LLM-review mode still match.

`sandbox-acceptance` is the offline handover gate. It never reads `.env` or contacts external services. It verifies the replaceable provider template, secret exclusion, idempotent cold start, editable request files, operator entry points, and active release checksums. The step-by-step operator contract is `doc/framework/sandbox_handover_guide.md`.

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
- `scripts/`: categorized operator commands, including presentation-only visualization tools.
- `tasks/`: active mission states, reports, CAD, simulation results, and historical deliveries.

The detailed source map is in `doc/framework/project_structure.md`.

Presentation-only CAD post-processing is isolated under `scripts/visualization/`; it does not replace the authoritative CAD generation and validation path under `spacecraft_design/engineering/`.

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
doc/framework/convergence_release_v0.49.0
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
4. `doc/framework/project_development_summary_v0.49.0.md`
5. `doc/framework/final_handover_checklist_v0.49.0.md`
6. `PROJECT_MEMORY.md`
7. `CHANGELOG.md`

Significant future changes must update both `PROJECT_MEMORY.md` and `CHANGELOG.md`.
