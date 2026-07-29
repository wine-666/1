# Test Structure

The validation suite is organized by the responsibility under test. Every test remains a directly executable deterministic Python program.

- `workflow/`: requirements, design-space safety, design-loop, incremental execution, and user mission compilation.
- `agents/`: capability composition, specialist negotiation, cross-domain coupling, and robustness transactions.
- `gates/`: physics, evidence, parameter-promotion, and task-open-item gates.
- `integration/`: product interfaces, routing, electrical integrity, transports, and external-tool fingerprints.
- `engineering/`: orbit, payload, operations, sizing, propulsion, thermal, ADCS, structure, FEM, and CAD models.
- `missions/`: mission profiles and capability routing.
- `validation/`: architecture, configuration, release, convergence, final acceptance, and end-to-end smoke checks.
- `knowledge/`: document ingestion, reasoning, and retrieval-cache behavior.
- `support/`: shared deterministic fixtures; support modules are not standalone tests.

Use the stable unified commands from the project root:

```powershell
F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py quick
F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py core
F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py full
```

During an approved restructuring transition only, `--allow-pending-rebaseline` excludes strict zero-drift and project-final-acceptance checks. It does not weaken engineering, physics, evidence, robustness, CAD, or mission tests.

Tests use explicit ordered paths in the unified runner. Filesystem enumeration order must not control release validation.
