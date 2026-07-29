# Workflow Package

This package converts mission intent into an executable, incrementally repeatable design process.

## Responsibilities

- Compile user requirements into traceable mission configuration.
- Route mission families to reusable capabilities.
- Define architecture and continuous design spaces.
- Generate and evaluate bounded engineering proposals.
- Control iterative and incremental workflow execution.

## Boundaries

- Workflow modules may compose Agents, gates, integration contracts, and engineering services.
- Mission-specific constants belong in registered mission configuration, not workflow source.
- Workflow code must not import `scripts`, `tasks`, or `tests`.
- Physical closure remains owned by engineering models and gates; orchestration must not override failures.

Primary entry modules are `user_mission_design.py`, `design_loop.py`, `incremental_execution.py`, and `capability_routing.py`.

`request_localization.py` is the explicit bilingual input boundary. Internal workflow state and contracts remain English; localized matching and user-facing requirement labels must not spread into engineering modules.

`trade_decisions.py` aggregates design-loop, solar-array topology, propulsion architecture, and product-evidence decisions as auditable JSON and Markdown. A user override may choose only an eligible domain candidate and always triggers downstream engineering re-evaluation. Product-evidence preference never promotes unverified engineering parameters.

`guided_session.py` coordinates the recoverable two-pass operator flow. It persists no credentials, rejects request or review-mode drift during resume, confirms only eligible candidates, invokes incremental recalculation, and verifies the required report, state, traceability, CAD, manifest, physics, and final-verification outputs before accepting delivery.
