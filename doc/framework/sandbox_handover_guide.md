# Sandbox Handover Guide

This guide is the minimum operator contract for a new user. Reusable implementation remains English; natural-language mission input and generated user reports may use Chinese.

For a packaged handover, extract both the core and knowledge archives described in `doc/framework/sandbox_distribution.md` into the same parent directory before continuing.

## 0. Prepare Python 3.11

Enter the extracted `cubesat_mvp` directory and select a Python 3.11 interpreter.

On the original workstation:

```powershell
$python = "F:\conda\envs\cubesat_env\python.exe"
```

On another computer, create the environment from the packaged contract:

```powershell
conda env create -f environment.yml
conda activate cubesat_env
$python = (Get-Command python).Source
& $python --version
```

The reported version must begin with `Python 3.11`. Do not use Python 3.12 or a system interpreter with unknown dependencies. LibreOffice is optional for PDF rendering. GMAT, Gmsh, CalculiX, PrePoMax, or ANSYS are optional integrations unless the user needs to reproduce the corresponding external simulation evidence.

## 1. Verify the Delivery Offline

```powershell
& $python scripts\cli.py sandbox-acceptance
```

This command does not read `.env`, expose credentials, or contact chat, embedding, or search services. It verifies the provider substitution surface, secret-safe template, ignored local environment, operator entries, editable request contract, idempotent initialization, and active release checksums.

## 2. Create User-Owned Files

```powershell
& $python scripts\cli.py sandbox-init
```

The command creates only missing files:

- `.env`: local chat, embedding, and optional search settings.
- `requests/mission_request.txt`: natural-language mission requirements.
- `requests/design_decision.json`: optional eligible-candidate selections.

Running initialization again preserves all three files. `.env` is excluded by `.gitignore` and must never be committed or included in a delivery archive.

## 3. Replace Provider Settings

Edit `.env` and replace the placeholders for chat, embedding, and optional search providers. Then validate local readiness without a network call:

```powershell
& $python scripts\cli.py sandbox-validate
```

## 4. Enter One Natural-Language Mission

Edit only `requests/mission_request.txt`. State mission purpose, orbit or central body when known, payload performance, lifetime, communications, and any real hard constraints. Do not add an arbitrary mass or volume limit unless it is an actual mission requirement.

## 5. Run the Guided Design

```powershell
& $python scripts\cli.py sandbox-design --llm-review
```

The first pass generates a deterministic baseline and exposes only physically eligible trade candidates. Confirmed selections are written to `requests/design_decision.json`; affected domains are then recalculated incrementally. Use `--accept-defaults` for unattended deterministic recommendations or `--resume` only when the saved request hash and review mode are unchanged.

## 6. Collect the Delivery

The generated task directory contains the detailed design report, design state, requirements traceability, STEP CAD, trade record, guided acceptance receipt, secret-free run manifest, and optional advisory LLM self-evaluation in JSON, Markdown, and PDF.

Generated user tasks are written below `tasks/generated/REQUEST_ID`. The minimum delivery set is:

- `docs/latest_multi_agent_report.md`;
- `outputs/state/design_state.json`;
- `outputs/state/requirements_traceability.json`;
- `outputs/cad/*.step`;
- `docs/trade_decisions.md`;
- `outputs/state/guided_design_session.json`;
- `outputs/state/run_manifest.json`; and
- optional `docs/llm_self_evaluation.md` and `docs/llm_self_evaluation.pdf`.

The LLM review remains advisory. Physics, energy, robustness, evidence, simulation, CAD, uncertainty, and final-verification gates retain release authority. The sandbox supports autonomous PDR-level design assistance; it does not grant unattended CDR, manufacturing, qualification, regulatory, procurement, or flight-release authority.

## Troubleshooting

- `configuration_required`: replace placeholder credentials in `.env`, then rerun `sandbox-validate`.
- Python version failure: activate the Python 3.11 environment before running any command.
- Missing knowledge files: extract the core and knowledge archives into the same parent directory.
- Interrupted guided session: rerun with `--resume` only when the mission request and LLM-review mode are unchanged.
- PDF unavailable: install LibreOffice or use the JSON and Markdown self-evaluation artifacts.
- External simulation unavailable: inspect the deterministic fallback result and configure the required backend before claiming external-solver evidence.
