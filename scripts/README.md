# Operator Scripts

Scripts are executable adapters around reusable `spacecraft_design` modules. They are grouped by operational responsibility and must not become dependencies of production code.

## Unified Entry

List stable command names:

```powershell
F:\conda\envs\cubesat_env\python.exe scripts\cli.py --list
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-init
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-validate
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-acceptance
```

Examples:

```powershell
F:\conda\envs\cubesat_env\python.exe scripts\cli.py design-profile lunar_orbiter
F:\conda\envs\cubesat_env\python.exe scripts\cli.py design-requirements "Design a lunar observation spacecraft"
F:\conda\envs\cubesat_env\python.exe scripts\cli.py design-interactive --request-file requests\mission_request.txt --llm-review
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-design --llm-review
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-design --accept-defaults --llm-review
F:\conda\envs\cubesat_env\python.exe scripts\cli.py sandbox-design --resume --llm-review
F:\conda\envs\cubesat_env\python.exe scripts\cli.py review-design --state tasks\generated\REQUEST_ID\outputs\state\design_state.json
F:\conda\envs\cubesat_env\python.exe scripts\cli.py validate-tests quick --allow-pending-rebaseline
F:\conda\envs\cubesat_env\python.exe scripts\cli.py release-matrix --use-existing
F:\conda\envs\cubesat_env\python.exe scripts\cli.py release-audit
F:\conda\envs\cubesat_env\python.exe scripts\cli.py release-sandbox
```

Use `--show-command` before a stable command to inspect its resolved target without execution. Existing direct script paths remain supported for compatibility.

The sandbox design command produces a detailed report, STEP CAD, trade-decision record, design state, and secret-free run manifest. `--llm-review` additionally writes JSON and Markdown self-evaluation artifacts plus an optional rendered PDF. User candidate overrides come from `requests/design_decision.json`; supported keys are `design_loop_candidate`, `solar_array_topology`, `propulsion_architecture`, and `product_candidate:<EVIDENCE_ID>`. Every selection remains subject to downstream deterministic gates, and product choices are evidence priorities rather than parameter promotion.

`sandbox-design` is the guided operator path. Its first pass discovers deterministic candidates; its second pass replays confirmed choices through incremental engineering evaluation. `requests/guided_session_state.json` records only hashes, stages, decisions, and artifact paths so interrupted sessions can resume without credentials. The final task state contains a hashed `guided_design_session.json` acceptance receipt.

`sandbox-acceptance` verifies distribution readiness without reading `.env` or performing a network probe. It writes JSON and Markdown evidence under `doc/framework` and validates that a fresh initialization creates exactly the three user-owned files while a second initialization preserves them.

## Categories

- `design/`: guided user-facing design sessions and trade confirmation.
- `missions/`: reference mission execution, evidence collection, and task reports.
- `validation/`: regression profiles, encoding, architecture, evidence comparison, and acceptance.
- `release/`: cross-family matrix, freeze audit, convergence package, and closure planning.
- `maintenance/`: exports, knowledge staging promotion, and evidence sanitization.

`--allow-pending-rebaseline` is valid only during an approved migration. `release-package --rebaseline` requires explicit change approval and completed validation evidence.
