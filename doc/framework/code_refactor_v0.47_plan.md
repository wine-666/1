# Code Layout Refactor Plan for v0.47.0

## Completion

Status: complete and accepted.

Sixty flat root implementation modules were migrated into the seven responsibility packages, executable scripts were divided into mission, validation, release, and maintenance namespaces, all Python imports use package-qualified paths, and the root retains only `main.py` as the command entry. Freeze contract `1.1` now identifies interfaces by stable logical IDs and records implementation-path relocation separately from content hashes.

The controlled transition is recorded by `PF-2026-002-v047-code-layout.yaml`. All 53 migration-mode behavioral checks, the three-family matrix, all 55 strict quick regressions, 46 release checks, eight final acceptance checks, and the UTF-8 gate pass. The v0.47 baseline contains 22 logical frozen interfaces with zero drift.

## Objective

Replace the flat implementation layout with explicit responsibility packages while preserving generic multi-mission behavior, physical gate semantics, accepted task outputs, and reproducible release validation.

The refactor is organizational. It must not change engineering equations, mission requirements, physical limits, uncertainty policy, evidence maturity, or publication decisions.

## Target Package Layout

```text
spacecraft_design/
  workflow/       # requirement-to-artifact orchestration
  agents/         # Agent coordination and negotiation
  gates/          # admission, evidence, physics, and release gates
  integration/    # product, transport, tool, and environment interfaces
  engineering/    # generic reusable engineering models
  missions/       # mission compilation and task construction
  validation/     # acceptance, audit, release, and regression support
```

`rag/` remains a separate knowledge subsystem during this refactor because the knowledge base and ingestion paths are explicitly out of scope.

The seventh `engineering` category is required in addition to the six user-proposed categories. Generic orbit, thermal, structural, propulsion, power, telecom, payload, operations, and CAD models must not be placed under mission-specific generation code. Keeping them independent prevents Earth-observation, lunar, or communications assumptions from becoming workflow defaults.

## Root Module Migration

### Workflow

- `architecture_space.py`
- `design_loop.py`
- `design_space.py`
- `incremental_execution.py`
- `proposal_engine.py`
- `requirements_engine.py`
- `user_mission_design.py`

`main.py` remains a minimal root command entry and delegates to the package implementation.

### Agents

- `multi_agent.py`
- `specialist_negotiation.py`
- `capability_resource_arbitration.py`
- `cross_domain_coupling.py`
- `cross_domain_routing.py`

### Admission and Gates

- `physics_constraints.py`
- `mission_design_contract.py`
- `knowledge_engine.py`
- `capability_promotion.py`
- `product_evidence.py`
- `evidence_parameter_promotion.py`

### Integration and Environment Interfaces

- `settings.py`
- `tools.py`
- `external_tool_fingerprints.py`
- `message_transports.py`
- `transport_plugins.py`
- `ccsds_packets.py`
- `delivery_failure.py`
- `product_interface_budget.py`
- `product_assembly_integration.py`
- `product_geometry_allocation.py`
- `product_installed_interface.py`
- `payload_interfaces.py`
- `electrical_interface_integrity.py`

### Generic Engineering Models

- `attitude_payload_dynamics.py`
- `cad_layout.py`
- `celestial_environment.py`
- `communications_capacity.py`
- `engineering_simulation.py`
- `long_horizon_planning.py`
- `material_model.py`
- `observation_performance.py`
- `operations_event_bus.py`
- `operations_runtime.py`
- `operations_schedule.py`
- `orbit_environment.py`
- `payload_modes.py`
- `payload_portfolio.py`
- `physical_sizing.py`
- `platform_resizing.py`
- `propulsion_architecture.py`
- `propulsion_nozzle.py`
- `propulsion_transient.py`
- `schedule_optimization.py`
- `solar_array_architecture.py`
- `solar_power_coupling.py`
- `spacecraft_cad.py`
- `telecom_antenna.py`
- `telecom_antenna_deployment.py`
- `timeline_simulation.py`
- `transient_thermal.py`

### Mission Construction

- `mission_profiles.py`
- `mission_routing.py`
- task runner and report generator scripts
- `configs/missions/`

Mission construction selects and composes generic models. It must not contain subsystem equations that should be reused by other mission families.

### Validation and Release

Validation remains split between importable support code under `spacecraft_design/validation`, executable entry points under `scripts`, and regression cases under `tests`.

- Cross-family matrix generation
- Convergence release generation
- Post-freeze drift audit
- Task capability closure planning
- Project final acceptance
- Unified regression runner
- Encoding gate

## Script Layout

```text
scripts/
  missions/       # task runners, evidence collection, report generation
  validation/     # tests, encoding, acceptance, comparison
  release/        # release matrix, package, drift audit, closure plan
  maintenance/    # exports, sanitization, staging promotion
```

Small root script shims may be retained for one compatibility release only when an external command is already documented or frozen. New implementation must live in the categorized directory.

## Configuration Layout

```text
configs/
  workflow/
  agents/
  gates/
  integration/
  validation/
  missions/
  rag.yaml
```

Configuration migration requires one centralized path registry and explicit legacy-path fallback during the transition. The fallback must emit an audit record and must not silently select two conflicting files.

## Test Layout

Tests should mirror implementation responsibilities:

```text
tests/
  workflow/
  agents/
  gates/
  integration/
  engineering/
  missions/
  validation/
  knowledge/
```

The unified runner remains the stable command interface and must resolve categorized paths without depending on filesystem enumeration order.

## Frozen-Interface Transition

The current baseline freezes 22 paths, including nine configuration files, six core/release Python entry points, and seven additional workflow scripts or interfaces. This refactor therefore requires a controlled `v0.47.0` transition:

1. Preserve a code-only pre-refactor snapshot outside the project tree.
2. Add package structure and centralized path resolution.
3. Move implementation and update imports without changing engineering behavior.
4. Retain only documented compatibility entry points.
5. Run compilation and targeted tests after each category.
6. Run the complete quick, core, cross-family, encoding, acceptance, and checksum validation set.
7. Record exact old and proposed hashes in post-freeze change records.
8. Explicitly rebaseline only after every required check passes.

The pre-refactor snapshot is:

```text
F:\cubeset\archives\code_refactor\cubesat_mvp_pre_v0.47_code_layout_2026-07-28.zip
```

Snapshot SHA-256:

```text
c1aaa752dacce0ab0ff84d84bf40b4094665a520bc6658b5919c2fbee308f4fc
```

The snapshot excludes `.env`, `doc`, and `tasks`; it contains source, configuration, tests, scripts, RAG code, and root project metadata needed to restore the pre-refactor code layout without copying credentials or large mission artifacts.

## Acceptance Criteria

- No root implementation modules remain except documented command or compatibility entry points.
- All imports use the package namespace; no `sys.path` injection or `sitecustomize` workaround is allowed.
- All three accepted mission families retain core closure `1.0` and final verification `pass`.
- Physics, engineering simulation, CAD, report, and evidence gates retain their current meaning.
- The unified quick and core regression profiles pass.
- Cross-family release matrix and final project acceptance pass.
- UTF-8 validation passes and no bytecode or temporary files remain.
- Frozen-interface drift is resolved only through explicit approved rebaseline.
