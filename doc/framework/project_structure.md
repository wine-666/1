# Project Structure and Code Map

## Entry Point

- `main.py`: generic profile, user-requirement, and optional LLM-coordinator design entry.
- `scripts/cli.py`: stable operator command map for design, validation, release, and maintenance tasks.
- `requests/mission_request.txt`: editable sandbox mission-intent input created without overwriting user content.
- `requests/design_decision.json`: optional eligible-candidate override for a repeatable trade decision.
- `requests/guided_session_state.json`: generated interruption-recovery state containing hashes, stages, decisions, and artifact paths but no credentials.
- `spacecraft_design/`: all reusable implementation code.
- `scripts/`: categorized executable commands.
- `configs/`: declarative workflow, Agent, gate, interface, environment, validation, and mission settings.
- `tests/`: deterministic validation programs categorized by implementation responsibility.
- `rag/`: knowledge extraction, indexing, evidence policy, and retrieval.
- `tasks/`: mission inputs, current outputs, reports, CAD, simulation results, and versioned deliveries.
- `doc/`: knowledge evidence, generated indexes, framework documentation, and release packages.

## Implementation Package

Each implementation subpackage contains a local `README.md` that defines its responsibilities, primary modules, and prohibited dependency directions.

### Workflow

`spacecraft_design/workflow/` contains requirement-to-artifact orchestration support:

- architecture and design-space safety;
- mission-family capability routing and engineering-model selection;
- iterative design-loop control;
- incremental execution and cache invalidation;
- candidate proposal generation;
- recoverable two-pass candidate confirmation and delivery acceptance;
- requirement compilation; and
- natural-language mission design entry support.

### Agents

`spacecraft_design/agents/` contains:

- `agent_context.py`: stable mission input, Agent context, traceability, and configuration helpers;
- `workflow_agents.py`: reusable specialist and subsystem Agent adapters;
- `release_agents.py`: final verification, convergence assessment, and report rendering;
- `design_review.py`: optional advisory LLM review with evidence-path validation;
- `multi_agent.py`: compatibility facade, Agent registry, recovery coordination, workflow execution, operations transport, and state persistence;
- specialist negotiation;
- capability resource arbitration;
- cross-domain coupling; and
- cross-domain product routing.

### Gates

`spacecraft_design/gates/` contains:

- physical and conservation-law constraints;
- mission design contracts and open-item closure;
- knowledge sufficiency and uncertainty gates;
- product evidence and parameter promotion; and
- reusable capability-promotion policy.

### Integration

`spacecraft_design/integration/` contains:

- project settings and path integration;
- centralized chat and embedding Provider protocols plus secret-free readiness audit;
- per-run artifact manifests with provider identity and SHA-256 metadata;
- external-tool fingerprints;
- message transports, CCSDS packets, retry, and delivery failure;
- payload and product interfaces;
- product assembly, geometry, and installation contracts; and
- electrical interface integrity.

### Engineering

`spacecraft_design/engineering/` contains mission-independent models for:

- orbit and celestial environment;
- observation and communications performance;
- payload portfolios and operating modes;
- mass, volume, platform resizing, and internal CAD layout;
- material properties;
- `cad_geometry.py`: form factors, component-envelope state, materials, route centerlines, supports, and connectors;
- `cad_validation.py`: STEP publication, payload, array, symmetry, and internal-containment gates;
- `cad_assembly.py`: mission-independent subsystem geometry and deployed/stowed assembly construction;
- `spacecraft_cad.py`: stable detailed-CAD compatibility API;
- `simulation_backends.py`: backend discovery, GMAT execution, and numerical orbit conservation;
- `structural_screening.py`: equivalent-structure strength, buckling, modal, and deck-joint screening;
- `structural_fem.py`: Gmsh/CalculiX mesh generation, solver decks, execution, parsing, and correlation;
- `engineering_simulation.py`: stable compatibility API and simulation-result orchestration;
- thermal, attitude, solar power, and array deployment;
- propulsion architecture, nozzle, and transient behavior;
- operations scheduling, long-horizon planning, runtime, and event handling; and
- telecom antenna sizing and deployment.

### Missions

`spacecraft_design/missions/` contains mission profiles and the compatibility export for the workflow-owned capability router. Mission code supplies mission-family data and composes generic engineering models; it does not own subsystem equations.

### Validation

`spacecraft_design/validation/` contains importable validation support, including the AST architecture dependency gate. Executable validation remains under `scripts/validation/`.

The architecture gate enforces these one-way boundaries:

- reusable implementation never imports `scripts`, `tasks`, or `tests`;
- engineering models never import mission composition;
- production modules never import task-instance code; and
- migrated implementation never uses legacy flat-root imports.

## Script Categories

- `scripts/design/`: guided natural-language design, candidate confirmation, resume, and delivery acceptance.
- `scripts/missions/`: task runners, mission evidence collection, and detailed report generation.
- `scripts/validation/`: unified regressions, encoding checks, product comparison, and final acceptance.
- `scripts/release/`: cross-family matrix, convergence package, drift audit, closure plan, and dual-track baseline.
- `scripts/maintenance/`: exports, knowledge staging, sanitization, and console helpers.
- `scripts/visualization/`: presentation-only CAD coloring and rendering; no engineering geometry or gate authority.

Common commands:

```powershell
F:\conda\envs\cubesat_env\python.exe scripts\cli.py --list
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-design --llm-review
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-tests quick
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-tests core
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-tests full
F:\conda\envs\cubesat_env\python.exe scripts\cli.py release-matrix
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-acceptance --full-validation
```

Direct script paths remain compatible. `scripts/README.md` lists the stable command map and operational boundaries.

`--allow-pending-rebaseline` is restricted to an approved layout migration. Ordinary validation must not use it.

## Test Categories

- `tests/workflow/`: requirement compilation, design-loop, architecture-space, and mission-entry behavior.
- `tests/agents/`: Agent composition, negotiation, coupling, and recovery transactions.
- `tests/gates/`: physics, evidence, promotion, and open-item closure.
- `tests/integration/`: product interfaces, routing, electrical integrity, transports, and tool fingerprints.
- `tests/engineering/`: subsystem equations, operations, sizing, simulation, structure, and CAD.
- `tests/missions/`: mission profiles and capability routing.
- `tests/validation/`: configuration, architecture, convergence, release, acceptance, and smoke checks.
- `tests/knowledge/`: ingestion, reasoning, and retrieval-cache behavior.

The unified runner stores explicit ordered paths. Categorization must not introduce discovery-order dependence.

## Configuration Responsibilities

- Workflow: `workflow.yaml`, `design_loop.yaml`, `design_space.yaml`, `architecture_space.yaml`, and `incremental_execution.yaml`.
- Agents: `agents.yaml`.
- Gates: `constraints.yaml`, `knowledge_reasoning.yaml`, `source_policy.yaml`, and `capability_promotion.yaml`.
- Interfaces and environment: `interfaces.yaml`, `model_api.yaml`, `units.yaml`, `subsystems.yaml`, `simulation.yaml`, `materials.yaml`, `celestial_bodies.yaml`, and `operations_runtime.yaml`.
- Validation and release: `verification_rules.yaml`, `release_freeze.yaml`, and `post_freeze_change_control.yaml`.
- Missions: `mission_families.yaml` and `configs/missions/`.

Configuration files remain in one directory because they are declarative contracts, not Python implementation. Their responsibility map is explicit and their logical IDs are frozen independently of physical path.

`configs/configuration_registry.yaml` is the bootstrap registry for these contracts. Reusable production code resolves stable IDs such as `workflow.main`, `agents.catalog`, `gates.constraints`, `integration.simulation`, `validation.verification_rules`, and `missions.families` instead of hardcoding physical filenames. Compatibility aliases retain concise historical names where needed.

The registry validates path containment, complete YAML coverage, unique IDs, aliases, and paths, required root keys, and links to frozen interfaces. It intentionally does not register itself. Existing configuration files remain at their current paths, and registry introduction does not change any schema values, engineering equations, or gate thresholds.

## Knowledge Base

The knowledge base remains unchanged:

- `doc/document_manifest.yaml`: source-of-truth ingestion registry.
- `doc/raw/` and `doc/production_raw/`: registered source evidence.
- `doc/case_quarantine/`: evaluation-only mission cases.
- `doc/extracted/`: normalized text and metadata.
- `doc/chunks/chunks.jsonl`: retrieval chunks.
- `doc/indexes/keyword_index.json`: lexical index.
- `doc/indexes/constraint_cards.jsonl`: engineering constraint cards.
- `doc/indexes/vector_index.json`: embedding index.

## Freeze and Change Control

Freeze contract `1.1` assigns each interface a stable logical ID. A moved implementation keeps the same identity while the audit separately records baseline path, current path, relocation status, and old/new SHA-256. Relocation or content drift still blocks release until approved and explicitly rebaselined.

- Current release: `doc/framework/convergence_release_v0.49.0`.
- Change-control configuration: `configs/post_freeze_change_control.yaml`.
- v0.47 migration record: `doc/framework/change_requests/PF-2026-002-v047-code-layout.yaml`.

## Task Outputs

The three accepted reference tasks are:

- `tasks/large_earth_observation_stage_test/`;
- `tasks/lunar_12u_stage_test/`; and
- `tasks/leo_communications_demo/`.

Machine-readable `outputs/state/design_state.json` is authoritative. Reports are user-readable renderings of state. CAD and simulation outputs remain task artifacts rather than reusable source code.
