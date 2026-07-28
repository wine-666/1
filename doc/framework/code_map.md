# Code Map

The project keeps executable domain models at the repository root and separates configuration, tests, scripts, knowledge assets, and mission products into dedicated directories.

## Primary entry points

- `main.py`: configured mission workflow entry point.
- `user_mission_design.py`: natural-language mission compilation entry point.
- `multi_agent.py`: workflow orchestration, Agent registry, ephemeris discovery, and requirements traceability.
- `design_loop.py`: candidate generation, bounded revision, and convergence control.

## Domain groups

- Mission and requirements: `mission_routing.py`, `mission_design_contract.py`, `requirements_engine.py`, `capability_resource_arbitration.py`.
- Product integration: `product_evidence.py`, `evidence_parameter_promotion.py`, `product_assembly_integration.py`, `product_interface_budget.py`, `product_geometry_allocation.py`, `product_installed_interface.py`, `cross_domain_routing.py`, `electrical_interface_integrity.py`.
- Operations: `timeline_simulation.py`, `operations_schedule.py`, `long_horizon_planning.py`, `schedule_optimization.py`, `operations_event_bus.py`, `operations_runtime.py`.
- Physics and subsystems: `physics_constraints.py`, `physical_sizing.py`, `platform_resizing.py`, payload, power, thermal, ADCS, communications, propulsion, and orbit modules.
- Telecom antenna engineering: `telecom_antenna.py` owns link-driven aperture, beamwidth, pointing, focal, mass-allocation, and stowed-protrusion closure; `telecom_antenna_deployment.py` owns ground-segment evidence and reflector deployment physics; `spacecraft_cad.py` owns physical reflector/feed/gimbal representation and CAD gates.
- CAD and simulation: `spacecraft_cad.py`, `cad_layout.py`, `engineering_simulation.py`, `material_model.py`, and external-tool fingerprinting.
- Messaging: `message_transports.py`, `ccsds_packets.py`, `transport_plugins.py`, and `delivery_failure.py` remain separate because they define independently replaceable protocol boundaries.

## Generated and retained data

- `tasks/generated/` is runtime output and may be cleared at any time.
- Named task directories are regression or engineering baselines and must not be deleted without updating their tests and documentation.
- `tasks/staging/` is temporary evidence intake. Delete an item only after byte-identical or explicitly promoted copies exist in a named task input directory.
- `doc/production_raw/`, `doc/extracted/`, `doc/chunks/`, `doc/indexes/`, and `rag/` are the active knowledge assets and indexing code; synthetic benchmark records must never be indexed.
- Python bytecode and `__pycache__` directories are disposable and excluded from source review.

## Consolidation rule

Merge a module only when it has one owning workflow, no independent backend contract, and no benefit from isolated testing. Keep independently replaceable physics models, external-tool adapters, evidence gates, and transport protocols separate even when this produces additional files.
