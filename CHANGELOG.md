# 项目变更记录

## 2026-07-29: Portable new-user onboarding correction

### Changed

- Updated the outer `F:\cubeset\README.md` from the stale v0.47 and no-Git description to the active v0.49.0 baseline and current version-control state.
- Added a portable Python 3.11 environment setup path to the sandbox handover guide while retaining the original workstation interpreter example.
- Documented generated delivery locations, minimum expected artifacts, optional external tools, and common startup failures.
- Reset the distributed `requests/design_decision.json` template to `{}` so a new user begins with automatic deterministic recommendations rather than inherited demonstration choices.
- Excluded `requests/guided_session_state.json` from Git so local recovery state cannot enter the source handover.
- Accepted UTF-8 BOM in user-edited mission and decision files after the clean-package blind test reproduced a Windows editor compatibility failure.

### Validation

- Offline sandbox delivery acceptance passes `10/10`.
- CLI entrypoint and UTF-8 checks pass.
- All 22 frozen v0.49.0 interfaces retain zero drift.
- A clean-package unseen-mission blind test completed the full report/state/traceability/STEP/trade/manifest delivery chain, but correctly remains classified as `operational_pass_semantic_gap` because AIS/ADS-B requirements were misrouted to optical Earth-observation defaults.

## 2026-07-29: Final controlled v0.49.0 convergence

### Changed

- Advanced the final sandbox baseline to workflow `0.49.0` through approved change request `PF-2026-004-v049-final-convergence`.
- Added formal `3/3` LLM self-evaluation coverage and offline `10/10` sandbox delivery acceptance to the authoritative project-acceptance gate.
- Added the self-evaluation coverage test to the strict quick regression profile.
- Extended convergence-release mission fingerprints to include self-evaluation JSON, Markdown, and PDF SHA-256 values.

### Validation

- The migration audit identified four exact approved frozen-interface changes and no unapproved drift.
- Pending-rebaseline validation passed `63/63`; strict post-rebaseline validation passed `66/66` in `169.9 s`.
- The three-family release matrix passes at workflow `0.49.0`; the release package passes `55/55` checks.
- Project final acceptance passes `10/10`, the UTF-8 gate passes, and all 22 frozen interfaces report zero drift.

### Result

- `doc/framework/convergence_release_v0.49.0` is the final controlled reproducibility baseline.
- Deterministic engineering gates remain authoritative; advisory LLM review does not grant CDR, manufacturing, qualification, regulatory, procurement, or flight-release authority.

## 2026-07-29: Formal self-evaluation coverage closure

### Generated

- Generated standalone advisory LLM self-evaluation JSON, Markdown, and PDF artifacts for the latest large Earth-observation, lunar 12U observation, and LEO communications formal mission states.
- Sent only the three authorized curated design-state evidence bundles to the configured OpenAI-compatible endpoint; credentials, `.env`, the knowledge base, and unrelated task files were not transmitted.

### Validated

- Coverage is now `3/3`, with artifact byte sizes and SHA-256 hashes recorded in `doc/framework/llm_self_evaluation_coverage.json`.
- All ten rendered PDF pages passed visual inspection for readable text, clipping, overlap, and page layout.
- Evidence-path validation retained supported findings and rejected unsupported findings; all model outputs remain advisory and cannot override deterministic engineering authority.
- The 65-test quick regression, CLI entrypoint test, UTF-8 check, and post-freeze audit pass; all 22 frozen v0.48.0 interfaces retain zero drift.

### Result

- The formal LLM self-evaluation freeze gate is closed.
- The active v0.48.0 deterministic release remains valid and is ready for final distribution refresh and controlled convergence work.

## 2026-07-29: Formal self-evaluation coverage freeze gate

### Checked

- Audited the three formal v0.48.0 release-matrix missions for standalone LLM self-evaluation JSON, Markdown, and PDF artifacts.
- Confirmed all three retain passing deterministic physics, engineering simulation, final verification, robustness, and convergence status.
- Confirmed none of the three formal mission task roots currently contains a complete standalone LLM self-evaluation set.
- Confirmed the guided demonstration `529c6e30f98a` remains the only task with complete JSON, Markdown, and PDF advisory review artifacts.

### Changed

- Added `validate-self-reviews` and machine-readable/Markdown coverage audits.
- Defined complete formal-mission LLM self-evaluation coverage as an explicit final-freeze gate without transferring engineering authority to the model.

### Result

- Coverage status is `blocked`: `0/3` formal missions complete, `3/3` missing.
- Frozen-interface drift remains zero and the deterministic v0.48.0 release remains valid.
- Final distribution rebuild and next version freeze must wait until the three advisory reports are generated and coverage reaches `3/3`.

## 2026-07-29: LLM continuity audit and sandbox distribution

### Checked

- Confirmed the accepted guided request `529c6e30f98a` reached `completed` and `accepted`; its advisory LLM review JSON, Markdown, PDF, and run-manifest hashes are present.
- Classified three other generated directories as deterministic regression or orphan development artifacts with no pending LLM review contract.
- Found no active related process, blocked runtime marker, or recoverable guided session waiting for a cloud response.
- Kept the cloud check offline: provider configuration is ready, but live endpoint availability was not claimed or probed.

### Changed

- Added a whitelist-based secret-free distribution builder with separate `core` and `knowledge` profiles.
- Excluded `.env`, Git metadata, caches, generated tasks, guided recovery state, historical deliveries, and quarantined knowledge sources.
- Added per-file SHA-256 manifests, archive SHA-256 sidecars, ZIP CRC verification, and an isolated extraction/init/acceptance test.
- Added LLM continuity, distribution instructions, and distribution acceptance records under `doc/framework`.

### Validation

- The final core archive passes clean extraction, offline acceptance, initialization, credential-required behavior, and runtime-state exclusion.
- The knowledge archive contains 72 files, compresses `839642790` bytes to `597361355` bytes, and passes full ZIP CRC verification.
- Distribution selection, CLI, delivery acceptance, and existing strict validation remain compatible; frozen-interface drift remains zero.

## 2026-07-29: Offline sandbox handover acceptance

### Changed

- Moved idempotent sandbox initialization and local-readiness logic from the executable adapter into reusable `integration/sandbox_setup.py` while preserving existing script imports and commands.
- Added `sandbox-acceptance`, an offline delivery gate that never reads `.env` and never contacts chat, embedding, or search services.
- Added ten checks for Python 3.11, provider substitution surfaces, placeholder-only credentials, `.env` exclusion, operator entries, editable requests, cold-start creation, idempotent preservation, active release checksums, and offline execution.
- Added machine-readable and Markdown acceptance artifacts plus a concise new-user handover guide.
- Kept all 22 frozen v0.48.0 interfaces unchanged.

### Validation

- Offline sandbox delivery acceptance passes all 10 checks with zero secrets included and zero network probes.
- Provider configuration, sandbox delivery, CLI entry, and architecture-boundary targeted regressions pass.
- All 65 strict release regressions pass in `157.8 s`; final project acceptance remains accepted and the UTF-8 gate passes.
- Post-freeze audit remains at zero drift, and active v0.48.0 release checksums remain valid.

## 2026-07-29: Controlled v0.48.0 sandbox rebaseline

### Changed

- Advanced the reusable workflow contract from `0.47.0` to `0.48.0` after guided sandbox, generic mission sizing, blocked-state retention, structural closure, and advisory-review improvements were validated.
- Removed hardcoded convergence-release paths from the release generator, final acceptance command, convergence regression, and dual-track documentation generator.
- Made `--rebaseline` mandatory when a versioned schema baseline does not yet exist; ordinary release generation can no longer initialize a new immutable baseline implicitly.
- Added change request `PF-2026-003-v048-guided-sandbox` with exact old and proposed hashes for all ten changed frozen interfaces.
- Published `doc/framework/convergence_release_v0.48.0` and moved post-freeze auditing to its schema baseline.

### Validation

- The three-family release matrix passes at workflow `0.48.0` with unique Earth-observation, lunar 12U, and LEO communications identities and output roots.
- All ten frozen drifts reached `approved_drift_pending_rebaseline` before the explicit baseline transition.
- The final release contains 46 passing reproducibility checks; all 22 frozen interfaces report zero drift afterward.
- All 62 migration-mode behavioral checks passed before rebaseline, and all 65 strict release regressions passed afterward in `157.7 s`.
- Project final acceptance passes all eight checks, the UTF-8 gate passes, and knowledge-base content remains unchanged.

## 2026-07-29: Guided end-to-end sandbox acceptance

### Changed

- Added a recoverable two-pass `sandbox-design` flow that runs a deterministic baseline, exposes only eligible trade candidates, persists confirmed decisions, and incrementally re-evaluates affected domains.
- Added request-hash and LLM-review-mode recovery guards plus a secret-free `guided_design_session.json` acceptance receipt hashed into the run manifest.
- Removed the legacy implicit 6U and 12 kg limits from generic Earth-observation requests that do not explicitly specify a CubeSat form factor.
- Added layout-aware physical sizing, safe unresolved-layout failure reporting, connected shell-and-deck structure mass closure, and retained blocked workflow snapshots.
- Normalized advisory-review list fields and severity aliases, validated exact numeric evidence indexes, and repaired the accepted demonstration PDF locally without another model call.

### Demonstration

- Request `529c6e30f98a` completed with a `320 x 320 x 460 mm` bus, passing physics, final verification, engineering simulation, and convergence gates.
- Confirmed eligible choices were `baseline`, `branched_2x2`, and `chemical_monopropellant_4x0.5N`; product-evidence candidates remained unselected by default.
- The advisory review remained non-authoritative and retained unsupported findings in the rejected section.
- The repaired self-evaluation renders as a visually inspected three-page A4 PDF, and its JSON, Markdown, and PDF hashes were refreshed in `run_manifest.json`.

### Validation

- All nine guided-flow, localization, requirements, sizing, CAD, review, CLI, and smoke targeted regressions pass under Python 3.11.
- All 63 migration-mode quick regressions pass in `155.7 s`.
- The UTF-8 text-encoding gate passes.
- Historical `v0.47.0` release artifacts and knowledge-base content remain unchanged.

## 2026-07-29: Domain trade decisions and rendered advisory review

### Changed

- Extended the auditable decision protocol to solar-array topology, propulsion architecture, and stable product-evidence candidate priorities.
- Restricted solar and propulsion selections to candidates that pass their deterministic domain checks; physically failed candidates remain unselectable.
- Kept product choices as review priorities only, without promoting unverified supplier mass, power, geometry, qualification, or interface values.
- Added optional LibreOffice rendering of the advisory LLM self-evaluation while preserving JSON and Markdown as authoritative sources.
- Added the self-evaluation PDF to task return paths and the secret-free run manifest; LibreOffice caches remain under task-local QA output.

### Validation

- All 62 migration-mode quick regressions pass in `147.7 s` under Python 3.11.
- Design-review, document-rendering, run-manifest, trade-decision, solar-array, propulsion, and product-evidence targeted regressions pass.
- A two-page A4 sample PDF was rendered and visually inspected with no clipping, overlap, or unreadable content.
- Missing PDF tooling remains non-blocking and cannot alter deterministic design or release authority.

## 2026-07-29: User-configurable sandbox and advisory LLM review

### Changed

- Added centralized OpenAI-compatible JSON chat, LangChain chat, and embedding Provider adapters with secret-free readiness reporting.
- Added idempotent sandbox initialization, offline environment validation, editable mission-request and decision files, and request-file CLI execution.
- Isolated bilingual mission detection and performance parsing in the explicit request-localization boundary.
- Added auditable design-loop candidate summaries and user selection restricted to deterministically converged candidates.
- Added independent advisory LLM design review with exact state-path citation validation and explicit rejection of unsupported findings.
- Added per-run artifact manifests with provider identity, file existence, size, and SHA-256 without credentials.

### Validation

- The current sandbox preserves the existing `.env`, creates only missing request templates, and passes Python, chat, embedding, and optional search readiness checks without a network call.
- Natural-language end-to-end design produces report, state, STEP CAD, trade-decision, and run-manifest artifacts.
- All 61 migration-mode quick regressions pass in `127.8 s`; the user-mission end-to-end test, architecture gate, and UTF-8 gate pass under Python 3.11.
- No deterministic physics, robustness, simulation, CAD, evidence, or final-verification authority was transferred to the LLM.
- Product-specific decision checkpoints and PDF rendering are completed in the following sandbox increment.

## 2026-07-29: Package documentation and unified CLI

### Changed

- Added responsibility and dependency-boundary README files to all seven `spacecraft_design` subpackages and the operator `scripts` directory.
- Replaced the root entry's implicit hardcoded LLM demonstration with explicit `profile`, `requirements`, and `agent` design subcommands.
- Added `scripts/cli.py` with 24 stable command names covering design, reference missions, validation, release, and maintenance while retaining every direct script path.
- Added a CLI regression that verifies help, command listing, target resolution, and architecture-boundary compatibility without running expensive design jobs.

### Validation

- All 56 migration-mode quick regressions pass in `126.7 s`.
- CLI, architecture dependency, package README completeness, and UTF-8 gates pass under Python 3.11.
- No workflow order, engineering equation, gate threshold, mission profile, knowledge artifact, or historical release file changed.
- Strict freeze acceptance remains pending the consolidated v0.48 controlled rebaseline.

## 2026-07-29: Logical configuration registry

### Changed

- Added `configs/configuration_registry.yaml` as the bootstrap registry for all 26 existing YAML configuration contracts.
- Added stable logical IDs, aliases, responsibility categories, required root-key contracts, and frozen-interface links without moving physical configuration files.
- Added a project-root-aware registry resolver and migrated critical workflow, Agent, mission, engineering, operations, capability-promotion, and incremental-execution consumers away from hardcoded business filenames.
- Included nested mission configurations and the registry bootstrap file in deterministic incremental runtime fingerprints.

### Validation

- Registry validation rejects duplicate IDs, aliases, and paths; path traversal; missing files and root keys; incomplete YAML coverage; unknown IDs; and frozen-interface mismatches.
- Configuration-registry, operations-runtime, incremental-execution, and dual-track baseline tests pass under Python 3.11.
- All 55 migration-mode quick regressions pass in `150.6 s`.
- No configuration values, physics equations, gate thresholds, mission applicability rules, or knowledge-base artifacts changed.
- Strict freeze acceptance remains pending the consolidated v0.48 controlled rebaseline.

## 2026-07-29: Categorized validation suite

### Changed

- Moved all 69 deterministic test programs into eight responsibility directories.
- Updated every moved test to resolve the project root at its new depth.
- Updated the stable quick/core/full runner with explicit categorized paths and preserved deterministic ordering.
- Added `tests/README.md` with category ownership and command guidance.

### Preserved

- Engineering assertions, thresholds, validation depth, and pending-rebaseline exclusions retain their existing meaning.
- Extracted the hybrid-payload fixture into `tests/support` and corrected two stale inputs: a no-op architecture proposal and a user mission that was physically blocked by the unchanged stowed-array gate.
- All 68 migration-mode full-profile entries pass in `684.3 s`, including end-to-end smoke and text encoding.
- Strict freeze acceptance remains pending the consolidated v0.48 controlled rebaseline.

## 2026-07-29: Spacecraft CAD split

### Changed

- Split the 2,467-line CAD monolith into geometry/routing state, validation gates, subsystem assembly, and a 12-line compatibility facade.
- Preserved the original detailed builder and form-factor API while removing nested routing and validation implementations from the assembly method.
- Preserved geometry, material, clearance, propulsion, antenna, array, routing, deployed/stowed, and STEP publication semantics.

### Validation

- Architecture, detailed CAD, physical sizing, platform resizing, propulsion nozzle, and material-model tests pass under Python 3.11.
- All 54 migration-mode quick regressions pass in `110.1 s`; encoding and end-to-end smoke validation also pass.
- Strict freeze acceptance remains pending the consolidated v0.48 controlled rebaseline.

## 2026-07-29: Engineering simulation split

### Changed

- Split the 2,520-line simulation monolith into backend/orbit integration, analytical structure and joint screening, structural FEM, and a compatibility orchestrator.
- Reduced `engineering_simulation.py` to 52 lines while retaining all seven baseline public evaluator classes.
- Preserved structural equations, material assignments, load cases, modal and strength gates, mesh convergence, analytical/FEM correlation, and external-tool behavior.

### Validation

- Architecture, celestial environment, engineering simulation, material model, and dual-track tests pass under Python 3.11.
- All 54 migration-mode quick regressions pass in `116.3 s`; encoding and end-to-end smoke validation also pass.
- Strict freeze acceptance remains pending the consolidated v0.48 controlled rebaseline.

## 2026-07-29: Multi-Agent orchestration split

### Changed

- Split the 2,046-line multi-Agent monolith into context contracts, specialist workflow adapters, release/report Agents, and a compatibility orchestration facade.
- Retained the workflow registry, recovery coordinator, runner, operations interfaces, and mission-run entry points without changing execution order or state contracts.
- Preserved all 57 public symbols from the v0.47 baseline.

### Validation

- Architecture dependency, ephemeris, robustness recovery transaction, capability composition, and operations event tests pass under Python 3.11.
- All 54 migration-mode quick regressions pass in `153.2 s`.
- The end-to-end smoke workflow passes across registry dispatch, Agent execution, CAD, persisted state, traceability, and report output.
- The encoding gate follows the new module boundary: reusable Agent internals remain ASCII-only while `DocumentAgent` remains the permitted user-output localization boundary.
- Engineering equations, physics gates, evidence gates, robustness gates, and release semantics remain unchanged.
- Strict freeze acceptance remains pending the consolidated v0.48 controlled rebaseline.

## 2026-07-28: Architecture dependency gate

### Changed

- Added an importable AST dependency validator under `spacecraft_design/validation` and registered its regression in the unified quick profile.
- Blocked implementation reverse dependencies on scripts, tasks, and tests; engineering-to-mission coupling; task-instance imports; and legacy flat-root imports.
- Moved capability-routing implementation into the workflow package and retained the mission-routing module as a compatibility export.
- Removed the remaining direct `engineering -> missions` imports without changing routing semantics or engineering equations.

### Validation

- The architecture regression passes synthetic failure injection for every protected dependency class.
- The current 72-file production tree reports zero architecture violations.
- Mission capability routing and observation performance regressions pass with Python 3.11.
- All 54 migration-mode quick regressions pass in `111.0 s`, and the UTF-8 gate passes.
- Cross-family, strict freeze-audit, final acceptance, and release rebaseline remain deferred until the batched v0.48 organization transition is complete.

## 2026-07-28: Final two-round task capability deepening

### Round 1

- Added a three-mission capability and evidence closure planner.
- Converted open items, CDR blockers, and missing verified product parameters into 18 prioritized actions with owners and acceptance rules.
- Preserved explicit external authority for supplier, regulatory, manufacturing, qualification, and test evidence.

### Round 2

- Added a single project-final-acceptance entry point with optional full validation.
- Added acceptance checks for the cross-family matrix, reproducibility package, frozen-interface drift, promoted capabilities, task closure plan, release checksums, and mission core closure.
- Processed the frozen test-runner transition through approved request `PF-2026-001` and an explicit rebaseline.

### Final Validation

- Three mission families pass with core closure `1.0`.
- All seven promoted capabilities pass.
- All eight project-acceptance checks pass.
- All 55 quick regressions pass in `109.7 s`; UTF-8 passes.
- Twenty-two frozen interfaces report zero drift.
- Project scope is accepted as `reproducible_multi_mission_autonomous_pdr_support`; unattended CDR/manufacturing/qualification/regulatory/flight authority remains explicitly excluded.

## 2026-07-28: Post-freeze controlled increment governance

### Changed

- Added policy `1.0` for immutable frozen-interface hashes, one-path-per-request approval records, required engineering rationale, affected missions, and mandatory validation evidence.
- Added a post-freeze drift auditor that blocks all frozen-file differences, distinguishes unapproved drift from approved drift pending rebaseline, and writes JSON/Markdown results.
- Added explicit `--rebaseline` behavior to convergence release generation; ordinary generation can no longer overwrite the frozen baseline.
- Added the drift audit to the unified quick regression suite, increasing it to 53 tests.

### Baseline

- Twenty common interface files are monitored by SHA-256.
- Current drift count is zero and no approval records are pending.
- Physics, uncertainty, evidence, robustness, and verification gates remain immutable during approval and rebaseline operations.
- All 53 quick regressions pass in `104.9 s`; UTF-8 and convergence-package checksum verification also pass.

## 2026-07-28: Schema freeze and convergence release package

### Changed

- Added freeze contract `1.0` for workflow/configuration interfaces, required mission states, Python `3.11`, and capability-promotion policy `1.1`.
- Added a deterministic convergence release generator that audits workflow dependency ordering, Agent registration, frozen interface hashes, mission artifact hashes, required state keys, and external-tool fingerprints.
- Added `doc/framework/convergence_release_v0.46.0` with a machine-readable reproducibility audit, human-readable release summary, and SHA-256 checksum manifest.
- Added the convergence-release regression to the unified quick suite.

### Validation

- The release audit passes all configured checks for large Earth observation, lunar 12U observation, and LEO communications.
- Independent verification confirms every entry in `CHECKSUMS.sha256`.
- All 52 quick regressions pass in `110.4 s`; the UTF-8 gate also passes under Python 3.11.
- All three planned primary convergence cycles are complete; future changes are controlled post-freeze increments or defect-buffer work.

## 2026-07-28: Dual-track convergence cycle 2

### Changed

- Added a unified three-family release runner for large Earth observation, lunar 12U observation, and LEO communications, with JSON/Markdown matrices and failed-run diagnostic-state persistence.
- Added legacy communications payload-key compatibility and capability-aware communications design-loop adjustment, removing accidental optical focal-length routing.
- Made solar-array architecture state transfer explicit at the CAD Agent boundary so selected `2x2` and other optimized topologies cannot silently revert to legacy serial geometry.
- Added adaptive shelf-layer internal packing and included the propulsion valve manifold in physical clearance optimization.
- Reconciled the LEO communications structure allocation with the physical aluminum shell/deck mass and added traceable unsupported-panel-width evidence.
- Separated local panel material stiffness from global equivalent joint/load-path stiffness and separated uniform-beam from lumped-mass connected-shell modal correlation.
- Increased the lunar 12U structure allocation to `2.5 kg` to preserve the physical shell/deck thickness and connected-shell mass gate.

### Validation

- Large Earth observation, lunar 12U observation, and LEO communications all pass mission isolation, physics, engineering simulation, final verification, convergence, and PDR-support release checks with core closure `1.0`.
- The final LEO communications workflow passes deployed/stowed CAD, adaptive internal layout, local buckling, connected-shell mass closure, mesh convergence, and analytical/FEM modal correlation.
- All cross-mission scenario IDs, output roots, state paths, and platform classes are unique.
- The unified 51-test quick profile passes in `102.1 s`; the UTF-8 gate also passes under the required Python 3.11 environment.
- One primary cycle remains: schema/interface freeze, reproducibility audit, and release/convergence packaging.

## 2026-07-28: Dual-track convergence cycle 1

### Changed

- Expanded capability-promotion policy `1.1` from two to seven reusable capabilities: propulsion architecture, solar-array architecture, telecom antenna geometry, ground-segment evidence, telecom antenna deployment, engineering simulation, and system robustness.
- Strengthened promotion checks to require existing cross-family profiles, Agent registration, workflow integration, parameterized inputs, physical gates, explicit non-applicable behavior, and task-literal isolation.
- Replaced the historically corrupted dual-track generator with a deterministic English-only implementation and regenerated the development mechanism, requirements matrix, product-evidence report, and capability audit.
- Added explicit lunar and LEO-communications isolation tests proving that Earth-observation reflector and ground-segment assumptions are not forced into other mission families.
- Added the telecom antenna deployment test to the unified quick/core/full test runner.

### Validation

- All seven promoted capabilities pass policy `1.1` against three mission-family references.
- All 50 pre-existing quick regressions pass; the newly integrated deployment regression also passes independently and is now part of future unified runs.
- The complete generic smoke workflow and UTF-8 text gate pass under Python 3.11.
- Two primary convergence cycles remain: three-family end-to-end regression, then release freeze and reproducibility audit; one buffer cycle is reserved for defects.

## 2026-07-28: Ground-segment evidence and reflector deployment physics

### Changed

- Updated the reusable workflow to `0.46.0`.
- Added a ground-segment evidence contract for architecture, station count, terminal aperture and efficiency, physical gain consistency, candidate sites, availability target, rain model, evidence maturity, and source identifiers.
- Added a deployable-reflector physics evaluator for sweep clearance, drive torque, hold-down launch moment, latch residual energy, cable bend radius, feed/support synchronization, deployed flexible mode, structural deflection, and line-of-sight jitter.
- Added both evaluators to common mission routing, workflow persistence, verification, convergence, reports, and robustness-recovery recalculation.
- Kept provisional ground and deployment assumptions valid for PDR screening while explicitly blocking CDR claims until site, terminal, supplier, multibody, and qualification evidence is available.

### Formal Baseline

- The `640 mm` Ka reflector requires `0.700998158 N*m` drive torque against `1.5 N*m` available and `348.110583468 N*m` hold-down moment against `500 N*m` allowable.
- Static CAD sweep clearance is `80 mm`; cable service-loop radius is `45 mm` against `30 mm`; deployed first mode is `2.941197099 Hz` against `1.0 Hz`.
- Structural line-of-sight jitter is `0.006875494 deg` against a `0.05 deg` allocation.
- The provisional `0.8 m`, `65%` efficient ground terminal produces `44.896983661 dBi`, consistent with the declared `45 dBi` receiver gain under the explicit `0.5 dB` PDR tolerance.
- Formal verification, dual-track regression, generic lunar smoke workflow, mission routing, dedicated failure tests, and UTF-8 checks pass under Python 3.11.

## 2026-07-28: Availability-driven deployable Ka antenna baseline

### Changed

- Updated the reusable workflow to `0.45.0`.
- Replaced the unverified `80 W / 50 dBi` strong-ground-station assumption for the formal Earth-observation task with a task-specific `40 W / 45 dBi` dual-site gateway architecture and a provisional `6 dB` weather-availability margin.
- Added weather-availability loss to the physical rate/Eb/N0 link contract and iterative antenna sizing that includes pointing loss before accepting an aperture.
- Added a deployable dual-axis reflector state with separate deployed and stowed protrusion geometry, folded feed/support representation, and relocated patch antennas for physical clearance.
- Preserved automatic robustness recovery: the nominal `480 mm` candidate grows to `640 mm` after the configured `2 dB` robustness reserve is applied.

### Formal Baseline

- Final Ka reflector diameter: `640 mm`; focal length: `256 mm`; reflector depth: `100 mm`.
- Deployed protrusion: `316 mm`; stowed CAD protrusion: `155 mm` against a `180 mm` limit.
- Effective transmit gain: `41.40398691 dBi`; pointing loss: `1.207175428 dB`.
- Estimated reflector/feed/gimbal mass: `4.930194526 kg`; allocated telecom subsystem mass remains `18 kg`.
- Deployed and stowed STEP models, CAD clearances, physics, robustness recovery, power, mass, and final verification pass.
- Ground-terminal selection, site-specific rain statistics, deployment dynamics, supplier mass, and qualification evidence remain open PDR-to-CDR work.

## 2026-07-28: Bounded power and battery robustness recovery

### Changed

- Updated the reusable workflow to `0.44.0`.
- Added bounded `solar_array_power_reserve` recovery for deficient robust generation margin and `battery_capacity_reserve` recovery for deficient robust eclipse-energy margin.
- Both actions increase physical rated capacity, rerun mass-volume sizing, and preserve requirements and uncertainty assumptions.
- Added action-specific downstream routing so power recovery does not require CAD or structural deepening.
- Added transactional rollback when downstream recalculation, immutable-input checks, or post-recovery robustness closure fails.
- Retained explicit blocking for unsupported domains, simultaneous multi-domain demands, and configured growth-bound exceedance.

### Validation

- The formal hundred-kilogram-class Earth-observation workflow passes with the existing interface-aware CAD maturity unchanged.
- The generic lunar smoke workflow passes, confirming cross-mission compatibility.
- All 50 quick regressions and the UTF-8 text gate pass under `F:\conda\envs\cubesat_env\python.exe`.
- CAD and structural fidelity were not deepened in this cycle.

## 2026-07-28: Evidence-backed task open-item closure

### Changed

- Updated the reusable workflow to `0.43.0` and added `TaskOpenItemClosureAgent` after specialist closure and before final verification.
- Added explicit state-condition and product-evidence closure contracts; unconfigured items remain open and evidence regression automatically reopens affected items.
- Added `SolarArrayDeploymentAgent` with PDR gates for sweep clearance, drive torque, latch energy, cable bend radius, branch synchronization, and deployed flexible first mode.
- Added final-verification and convergence gates for solar-array deployment without changing user requirements, uncertainty assumptions, or physical limits.
- Added table-row pagination protection to the report exporter and updated the formal report with deployment physics and item-by-item closure evidence.
- Preserved the existing structural model; manufacturing-level CAD/FEM deepening was not performed.

### Formal Baseline

- Six of seven task open items close with explicit evidence; only `OPEN-CAD-001` remains open.
- The chemical monopropellant architecture closes the conditional electric-propulsion allocation item; selecting Hall or hybrid propulsion reopens it.
- The selected `4 x 0.5 N` architecture makes the old 5 N product gap not applicable; a future 5 N selection reopens it.
- Solar deployment passes all six PDR checks with `0.649181665 N*m` drive-torque margin, `50 mm` sweep clearance, and `2.284293283 Hz` deployed first mode.
- Core closure increases to `9/9`; PDR support remains `pass_with_gaps` and CDR remains blocked by the manufacturing CAD item, evidence maturity, uncertainty correlation, and structural maturity.
- The 19-page v0.43 report passed full visual inspection; the accessibility audit reports zero findings.
- All 49 quick regressions, the complete lunar smoke workflow, and UTF-8 checks pass under Python 3.11.
- Formal delivery: `tasks/large_earth_observation_stage_test/deliverables/v0.43.0_2026-07-28`; all 47 content checksums verify with zero mismatches.

## 2026-07-27: Workflow and PDR-support convergence baseline

### Changed

- Updated the reusable workflow to `0.42.0` and added `WorkflowConvergenceAgent` after final verification and before document generation.
- Added explicit, separate decisions for core workflow closure, PDR-support readiness, and CDR readiness instead of using one ambiguous release status.
- Added convergence configuration for required state interfaces, accepted PDR evidence states, CDR evidence maturity, and structural maturity.
- Made requirements traceability conditional: formal missions with compiled requirements must provide it, while generic missions report `not_applicable` without synthetic traceability.
- Added standalone convergence state output, multi-Agent report integration, workflow routing, and generic smoke regression coverage.
- Preserved structural fidelity at the existing interface-aware detailed-envelope baseline; no structural deepening was performed.

### Formal Baseline

- All eight core closure checks pass, so software-workflow and PDR-support convergence may begin.
- PDR support is `pass_with_gaps`; CDR remains `blocked`.
- Seven mission-contract open items remain, covering propulsion power allocation, solar-array deployment validation, manufacturing-level CAD/FEM, and four product-evidence gaps.
- Parameter promotion and system robustness remain `pass_with_gaps`; structure remains below CDR and manufacturing maturity.
- The recommended freeze scope is workflow state interfaces, Agent registry and dependencies, physics/robustness gate semantics, mission profile schema, and versioned delivery structure.
- The 18-page v0.42 report passed visual inspection and its accessibility audit reports zero findings.
- All 47 quick regressions, the complete lunar smoke workflow, and UTF-8 checks pass under Python 3.11.
- Formal delivery: `tasks/large_earth_observation_stage_test/deliverables/v0.42.0_2026-07-27`.

## 2026-07-27: Robustness-driven negotiation and bounded redesign

### Changed

- Updated the reusable workflow to `0.41.0` and added `RobustnessRecoveryAgent` between system robustness screening and final verification.
- Added explicit recovery targets, action allowlists, action preference, immutable requirement/uncertainty policy, candidate impact scoring, and unresolved-domain blocking.
- Added a separate antenna robustness gain reserve to physical aperture sizing; it does not modify the user link-margin requirement.
- Added antenna-aperture and transmit-power candidate evaluation. Only antenna aperture reserve is currently authorized for automatic application.
- Added transactional downstream recalculation of antenna geometry, CAD, existing engineering simulation, thermal, mass, attitude dynamics, attitude-coupled power, operations, physics, power, telecom, propulsion, ADCS, and final robustness.
- Added final release gating, standalone recovery state output, report integration, mission-family routing, and pass/blocked regression coverage.
- Preserved structural fidelity at the existing baseline; this cycle reruns structure only for unified-state consistency.

### Formal Baseline

- The initial telecom robust residual margin was `0.101 dB` against a `1.0 dB` recovery target.
- The coordinator selected aperture reserve over RF power growth and increased the Ka-band reflector from `100 mm` to `120 mm`.
- Estimated antenna mass increased by `0.020734511 kg` within the existing allocation; transmit power remained `80 W`.
- Nominal link margin increased from `4.101 dB` to `5.672 dB`; after the unchanged `1.0 dB` degradation, residual margin above the unchanged `3.0 dB` requirement is `1.672 dB`.
- The post-recovery governing robustness item is thermal cold margin rather than telecom.
- The formal workflow, physics, system robustness, recovery, CAD, engineering simulation, and final verification pass.
- The 18-page v0.41 report passed visual inspection and its accessibility audit reports zero findings.
- All 47 quick regressions, the complete lunar smoke workflow, dual-track isolation, and UTF-8 checks pass under Python 3.11; all 42 delivered files pass SHA-256 verification.

## 2026-07-27: Cross-domain deterministic robustness gate

### Changed

- Updated the reusable workflow to `0.40.0` and added `SystemRobustnessAgent` after all nominal subsystem closures and before final verification.
- Added deterministic bounded worst-case propagation across mass, average load, solar generation, battery capacity, eclipse energy, telecom link loss, delta-v, thermal error, pointing, slew capability, battery SOC, storage capacity, and generated data.
- Kept mass growth `not_applicable` unless the user explicitly declares a hard system mass limit; no fixed mass or volume constraint was introduced.
- Added a high-severity final release gate for `system_robustness.status == pass`, a standalone `system_robustness.json` state artifact, report integration, and mission-family routing.
- Added formal mission uncertainty assumptions to the profile-generation source so reruns do not lose the robustness contract.
- Added pass and deliberate-failure regressions for telecom degradation, battery degradation, and explicit hard mass limits.
- Resized the reusable lunar smoke baseline solar-array seed from `92 W` to `100 W` after the new gate exposed a real `1.504 W` worst-case generation deficit; uncertainty assumptions and release thresholds were not weakened.
- Regenerated the formal Earth-observation baseline, v0.40 Chinese report, rendered PDF, visual QA pages, accessibility audit, and versioned delivery.

### Validation

- Formal workflow verification, physics conservation, and system robustness gates pass without changing the v0.39 structural model.
- The governing robust check is telecom link margin: `4.101 dB` nominal minus `1.0 dB` degradation leaves `3.101 dB`, only `0.101 dB` above the required `3.0 dB`.
- Robustness evidence remains `pass_with_gaps` because current uncertainty bounds are PDR engineering assumptions pending supplier tolerances and test correlation.
- The 17-page DOCX/PDF report passed visual inspection with no clipping or overlap, and the accessibility audit reports zero findings.
- All 47 quick regressions, the complete lunar smoke workflow, the reusable dual-track baseline, and UTF-8 checks pass under Python 3.11.

## 2026-07-27: Fastener preload and potted-insert joint screening

### Changed

- Updated the reusable workflow to `0.39.0` and added `structure_joint_screening` to the engineering simulation state.
- Added a four-deck local joint model that combines axial separation, lateral shear, and equipment-CG overturning moment in two lateral directions.
- Added release checks for bolt yield and ultimate combined stress, bracket bearing, edge tear-out, facesheet pull-through, potted-insert core shear and tension, friction slip, joint separation, and joint-hardware mass closure.
- Added task-overridable joint geometry, preload, friction, allowables, density, load-distribution, and minimum-safety-factor configuration while keeping evidence maturity explicit.
- Added formal-task generation for 16 conceptual M5-class fasteners per deck, 8,000 N nominal preload, 0.75 preload retention, 0.20 interface friction, and 45 mm potted inserts.
- Added positive, low-preload rejection, and excessive-joint-mass rejection tests.
- Regenerated the formal workflow and v0.39 Chinese report, then created `tasks/large_earth_observation_stage_test/deliverables/v0.39.0_2026-07-27`.

### Validation

- The formal joint model passes with deck 4 and lateral X governing; friction slip safety factor is `1.513664` against a `1.5` minimum.
- Estimated joint hardware mass is `3.394087 kg` within the final `72.44 kg` structure allocation and is not double-counted.
- Global connected-shell results remain unchanged and passing, including `27.19152 Hz` nominal and `25.26279 Hz` softened first modes.
- Formal workflow, final verification, physics, engineering simulation, targeted regressions, dual-track isolation, smoke workflow, and text encoding pass.
- The 16-page v0.39 report passed visual inspection and reports zero accessibility findings.
- All 38 delivered content files passed SHA-256 verification.

## 2026-07-27: Connected deck-joint sensitivity and v0.38 delivery

### Changed

- Updated the reusable structural workflow to `0.38.0` and replaced ideal shared internal-deck/sidewall nodes with inset decks connected by distributed CalculiX `B31` equivalent beams.
- Added nominal and 50%-stiffness joint cases with release gates for nominal first mode, softened first mode, and maximum softening-induced modal drop.
- Selected a 20 x 8 mm equivalent connector section after 3, 5, and 6 mm candidates failed the unchanged 25 Hz softened-mode requirement.
- Simplified CalculiX connector material and beam-section deck generation to append sections directly rather than insert through repeated list-index lookup.
- Added a soft mass-minimization objective to the default lunar smoke mission so the mission-design contract is explicit without creating a new hard mass or volume upper limit.
- Regenerated the v0.38 formal Chinese report and corrected propulsion-description pagination and adjacent telecom/storage table separation.
- Created `tasks/large_earth_observation_stage_test/deliverables/v0.38.0_2026-07-27` with reports, deployed and stowed STEP, state, evidence, 16 rendered pages, accessibility audit, manifest, and SHA-256 checksums.

### Validation

- Formal workflow, final multi-agent verification, physics, CAD, and engineering simulation gates pass.
- The connected-shell model contains 1,200 nodes, 718 bus shells, 396 deck shells, and 176 connector beams; nominal and softened first modes are `27.19152 Hz` and `25.26279 Hz`.
- The correlated sixth global mode is `51.23335 Hz`, with `0.706782%` analytical difference; maximum displacement is `6.701300949 mm`, maximum stress is `4.618948775 MPa`, yield safety factor is `8.573379`, and mass residual is approximately zero.
- All 16 report pages passed visual QA, and the DOCX accessibility audit reports zero high-, medium-, or low-severity findings.
- `test_engineering_simulation.py`, `test_dual_track_baseline.py`, `smoke_workflow.py`, and `check_text_encoding.py` pass under the required Python 3.11 environment.
- The delivery checksum audit verified all 38 content files with zero mismatches.

## 2026-07-27: LibreOffice rendering and v0.37 report QA

- Installed LibreOffice `26.2.5.2` as an administrative extraction under `F:\program\env\LibreOffice`; application files, profiles, cache, temporary data, download, and installation log remain on drive F.
- Regenerated the v0.37 Chinese detailed design report and compacted oversized verification values and artifact paths that previously created unnecessary pages.
- Exported a 16-page PDF and inspected all rendered pages at 144 DPI. Chinese fonts, tables, headers, footers, and page numbers render correctly with no clipping or overlap.
- Re-ran the DOCX accessibility audit with zero high-, medium-, or low-severity findings and refreshed the versioned delivery checksums.

## 2026-07-25: Large Earth-observation v0.33 stage delivery

- Re-ran the formal hundred-kilogram-class Earth-observation task under workflow `v0.33.0`; final verification, physics, detailed CAD, deployed configuration, and stowed configuration all pass.
- Generated a new versioned Chinese overall design report instead of overwriting the retained earlier report. The report now reads the workflow version and solar-array segment dimensions from current state rather than hard-coding prior values.
- Added an explicit maturity statement that the common workflow supports connector netlists and hot-case electrical loss, while this formal mission remains `not_applicable` because it does not yet provide product-level connector evidence. Synthetic benchmark values were not transferred.
- Upgraded the reusable Markdown-to-DOCX exporter to the `standard_business_brief` style baseline with explicit Letter geometry, margins, heading tokens, fixed DXA table geometry, repeated headers, cell padding, running header, and page numbering.
- Created `tasks/large_earth_observation_stage_test/deliverables/v0.33.0_2026-07-25` with versioned DOCX/Markdown reports, deployed/stowed STEP models, complete design state, verification and evidence reports, execution result, delivery manifest, and SHA-256 checksums.
- Closed stage values: `285.875 kg`, `1100 x 900 x 1250 mm` bus, two `2x2` solar wings, `1250 W` array, `400 Wh` battery, four `0.5 N` thrusters, `237.310 m/s` available delta-v, and `50.871 Hz` equivalent first mode.
- DOCX structural and accessibility audits pass, and all 15 tables use fixed geometry. LibreOffice is not installed and Word COM rejected background PDF export, so no PDF or page-image visual QA is claimed.

## 2026-07-25: Per-net harness resistance, heating, and bonding baseline

- Upgraded the workflow to `v0.33.0` and corrected electrical-route resistance and conductor mass from a one-way approximation to the complete supply-and-return loop.
- Each power net now carries current, conductor area, reference resistance, hot resistance, and `I²R` loss. Parallel supply and return nets reconcile exactly to the route-level loop resistance and total wire heating.
- Contact resistance now increases from its evidence-backed reference value using an evidence-backed temperature coefficient at connector operating temperature. Hot contact resistance drives connector voltage drop and dissipation.
- Power and data interfaces now require evidence-backed bonding resistance and enforce an explicit maximum bonding impedance in the same atomic transaction as pin maps, grounding, ampacity, and signal integrity.
- Wire and connector losses are summed as `electrical_distribution_loss_w` and added to bus power before operational energy, transient thermal, physics, and final verification execute.
- The isolated benchmark closes `17.658195342 W` wire loss and `3.636989795 W` connector loss, increasing bus power from `80 W` to `101.295185137 W`. Generation margin remains `246.766 W` and hot-case temperature remains `23.3152 degC`.
- Corrected round-trip routing values are `0.02155 ohm` and `0.1792 kg` for payload power, and `0.005172 ohm` and `0.2688 kg` for battery power. All remain inside voltage-drop gates.
- All new values remain `synthetic_fixture / evaluation_only`; formal mission fingerprints remain unchanged and knowledge indexing remains prohibited.
- Validation: configuration, routing, electrical-integrity and CAD tests, the complete isolated workflow, dual-track isolation, all 46 quick tests, and the UTF-8 gate under the project Python 3.11 environment.

## 2026-07-25: Endpoint pin-map, grounding, and thermal-derating baseline

- Upgraded the workflow to `v0.32.0` and extended the existing electrical-integrity transaction instead of creating another thin Agent.
- Every power and data interface now requires explicit source and destination `P1...Pn` pin maps. Missing endpoints, invalid pin identifiers, duplicate assignments, allocation mismatches, or unavailable pins roll back the complete transaction.
- The Agent emits one traceable netlist entry per allocated pin, including route ID, electrical role, source pin, and destination pin. CAD independently reconciles net count, endpoint membership, route identity, connector entities, and envelope capacity.
- Power connector ampacity now uses evidence-backed reference temperature and current derating slope at the declared connector operating temperature. Nameplate current is no longer accepted as hot-case capacity.
- Power interfaces enforce the declared grounding topology; data interfaces separately enforce signal-return topology, shield termination, and connector-shell-to-chassis bonding.
- The isolated benchmark closes 44 endpoint nets: payload power has `18.5 A` derated capacity for `17.857142857 A`, battery power has `55.5 A` for `42.857142857 A`, and the data route uses dedicated signal returns with shell-to-chassis shield bonding.
- Connector dissipation remains `3.431122449 W` and continues to propagate into bus power, operational energy, and transient thermal analysis. Formal mission fingerprints remain unchanged.
- Validation: configuration, dedicated electrical-integrity and CAD tests, the complete isolated workflow, dual-track isolation, all 46 quick tests, and the UTF-8 gate under the project Python 3.11 environment.

## 2026-07-25: Connector electrical-integrity closure

- Upgraded the workflow to `v0.31.0` and added `ElectricalInterfaceIntegrityAgent` after cross-domain routing and before detailed CAD.
- Power interfaces now allocate supply, return, and spare pins; enforce per-pin ampacity and return-path ratio; and compute two-ended contact resistance, voltage drop, and `I²R` dissipation in one atomic transaction.
- Data interfaces now allocate signal, return, and shield pins; enforce differential-lane pin demand, impedance tolerance, shielding effectiveness, and declared shield termination.
- Connector dissipation is added to `budgets.power.bus_power_w`, forcing the existing operational energy and transient thermal models to consume the physical loss instead of treating it as report-only metadata.
- Detailed CAD now reconciles every approved electrical interface against its route ID, two endpoint connector entities, declared connector envelope, and approved pin capacity.
- The isolated benchmark closes two power interfaces and one data interface with `3.431122449 W` total connector loss. All CAD, thermal, operations, physics, verification, and formal-task isolation gates pass.
- All connector values remain `synthetic_fixture / evaluation_only`; they are prohibited from knowledge indexing and formal mission selection.
- Validation: configuration evaluation, electrical-integrity, routing and detailed-CAD tests, the complete isolated workflow, dual-track isolation, quick regression, and UTF-8 checks under the project Python 3.11 environment.

## 2026-07-24: Product data harness and EMC partition baseline

- Upgraded the workflow to `v0.30.0` and added evidence-gated product data routes alongside power harnesses, propellant feeds, and thermal contacts.
- Data routes now close required payload rate against evidence-backed connector lane rate, lane count, protocol efficiency, cable mass, bend radius, endpoint topology, and support spacing in the same atomic routing transaction.
- Added point-to-point connector envelopes and CAD connector entities at every electrical, data, and propellant endpoint. The isolated benchmark generates eight connector entities across four routed networks.
- Added EMC classes, service-tray lane offsets, and pairwise minimum separation maps. CAD now blocks publication when incompatible power/data classes do not maintain their declared tray separation.
- The isolated payload data route closes `800 Mbps` demand with `900 Mbps` effective capacity and `100 Mbps` margin. Payload-power/data separation closes at `20 mm`; high-current battery-power/data separation closes at `55 mm` against a `40 mm` requirement.
- All data, connector, and EMC values remain `synthetic_fixture / evaluation_only`; formal mission fingerprints remain unchanged and fixture indexing remains prohibited.
- Validation: complete isolated workflow, dual-track isolation, detailed CAD, all 45 quick tests, and the UTF-8 gate pass under the project Python 3.11 environment.

## 2026-07-24: Endpoint-resolved CAD routing baseline

- Upgraded the workflow to `v0.29.0` and extended the cross-domain route contract with source and destination components, orthogonal routing strategy, connector count, maximum support spacing, and thermal-contact resistance limits.
- Retained conservative pre-CAD analysis lengths for voltage-drop and pressure-loss calculations, then added a mandatory CAD reconciliation that requires the generated centerline length to remain within that analytical allocation.
- Replaced the benchmark propulsion approximation with a connected tank-to-valve-manifold three-segment route and generated endpoint-resolved electrical harness segments through the service tray.
- Added deterministic support-location generation, maximum unsupported-span checks, route segment and clamp CAD components, and explicit copper/PTFE, titanium tubing, and cushioned aluminum support material assignments.
- Added thermal resistance `R_contact = 1 / G_contact` and blocks the atomic transaction when the evidence-backed contact exceeds its declared resistance limit.
- The isolated benchmark closes three CAD centerlines: one propellant route and two electrical routes. All retain positive analytical length margin and compliant support spacing without changing formal mission fingerprints.
- Validation: the complete isolated workflow, dedicated routing and CAD tests, dual-track isolation, all 45 quick tests, and the UTF-8 gate pass under the project Python 3.11 environment.

## 2026-07-24: Cross-domain routing and thermal-contact closure

- Added `CrossDomainRoutingAgent` and workflow `v0.28.0` between evidence-gated installed interfaces and detailed CAD.
- Added one atomic routing transaction for electrical harness ampacity, conductor sizing and voltage drop; propellant-feed Reynolds number, Darcy-Weisbach pressure loss and feed-pressure margin; bend-radius compliance; and thermal-contact conductance.
- Product physics values must come from approved P0-P3 evidence patches. Route geometry and material assumptions require explicit source identifiers; missing or failing inputs roll back the complete transaction.
- Product thermal contact area and evidence-backed contact conductance now create additive node conductances in the six-node transient thermal network without replacing baseline structural conductance.
- Detailed CAD now verifies harness/feed-line corridor availability, bend-radius fit, required route components, mounted thermal targets, and positive contact conductance in both deployed and stowed products.
- Extended the isolated `synthetic_fixture / evaluation_only` benchmark with two electrical routes, one propellant route, and three thermal contacts. All routing, CAD, thermal, physics, publication, and formal-task SHA-256 isolation checks pass.
- Added product-evidence invalidation propagation and registered the routing Agent as a common task-independent workflow capability.
- Validation: configuration, capability routing, dedicated routing transactions, transient thermal coupling, the complete isolated benchmark, all 45 quick tests, and the UTF-8 gate pass under `F:\conda\envs\cubesat_env\python.exe`.

## 2026-07-24: Full `F:\cubeset` directory audit

- Audited the complete workspace rather than only `cubesat_mvp`; the workspace contains one active project and no parallel legacy source tree.
- Deleted the root pip cache, empty legacy `knowledge_base` skeleton, empty document placeholders, and empty evaluation-case directory. The `.git` directory was explicitly protected; `.agents` is Codex-managed workspace metadata and is automatically recreated, so it remains excluded from project cleanup.
- Verified both files under `tasks/staging/leo_communications_trade` were byte-identical to committed LEO communications task inputs, then removed the redundant staging tree.
- Retained all unique PDFs, extracted text, vector and keyword indexes, named mission baselines, CAD products, reports, and simulation evidence.
- Updated the knowledge-path documentation to use the active `doc/production_raw`, `doc/case_quarantine`, `doc/extracted`, and `doc/indexes` structure.

## 2026-07-24: Project cleanup and thin-module consolidation

- Built an AST-based import inventory before deletion; no unreferenced production Python module was found.
- Merged ephemeris source discovery and requirements traceability into their sole owning workflow module, `multi_agent.py`, and deleted the two obsolete standalone files.
- Removed all Python bytecode caches and cleared approximately 9.3 MB of reproducible `tasks/generated` runtime output while retaining the directory contract.
- Preserved named mission baselines, knowledge assets, formal reports, simulation products, and `tasks/staging` evidence. These are not treated as disposable cache.
- Added `doc/framework/code_map.md` to document entry points, domain boundaries, generated-data policy, and future consolidation criteria.
- Validation: all 55 core tests and the UTF-8 text gate pass with bytecode generation disabled.

## 2026-07-24: Evidence-gated installed product interfaces

- Added `ProductInstalledInterfaceAgent` and workflow `v0.27.0` after product geometry allocation and before detailed CAD.
- Added an atomic transaction for evidence-approved unit mounting footprints, three-axis service keep-outs, thermal contact areas, installed quantities, and packing grids. Missing or invalid values roll back the complete transaction.
- Added directional containment axes so externally exhausted propulsion hardware can retain lateral bus containment while its axial nozzle and plume interface remains outside the primary enclosure.
- Detailed CAD now verifies mounting-footprint fit, service-envelope bus containment, collision-free maintenance space, distributed-unit count, and positive aggregate thermal contact area for every installed product class.
- Extended the isolated benchmark with nine additional P0 synthetic interface records. Three installed-interface allocations and all corresponding deployed/stowed CAD checks pass without changing formal mission outputs or indexing fixture data.
- Validation: the complete isolated workflow, all 44 quick-regression tests, and the UTF-8 text gate pass under `F:\conda\envs\cubesat_env\python.exe`.

## 2026-07-24: Product geometry allocation and CAD packaging closure

- Added `ProductGeometryAllocationAgent` and workflow `v0.26.0` so evidence-approved product envelopes and installed quantities create non-reducible physical volume minima before CAD generation.
- Added transactional `single`, `packed_grid`, and `distributed_units` geometry modes. Invalid envelopes, quantities, margins, packing objectives, or integration rules roll back the complete allocation.
- Added the configurable `minimum_height` grid objective for low-profile battery installations while retaining compact packing as the default behavior.
- Extended physical sizing with a payload-propulsion zoned height minimum, preventing a volume-only bus solution from accepting dimensions that cannot contain the declared payload, tank, and distributed thruster envelopes.
- Replaced the single vertical equipment stack with adaptive two-column and vertically stacked zoned layouts. Both strategies preserve wall, payload, thruster, and inter-component clearances without weakening CAD gates.
- CAD now enforces the optical-payload envelope, packed battery envelope, and every installed thruster hardware envelope while keeping the flowpath nozzle and throat tied to propulsion physics.
- The isolated synthetic benchmark closes three geometry allocations, exact product-volume minima, physical resizing, deployed/stowed CAD, product envelope checks, final verification, and formal-task SHA-256 isolation.
- Validation: the complete isolated workflow, all 43 quick-regression tests, and the UTF-8 text gate pass under `F:\conda\envs\cubesat_env\python.exe`.

## 2026-07-24: Isolated verified-product integration benchmark

- Added an isolated `evaluation_only` benchmark task with explicitly labeled `synthetic_fixture` P0 records. The fixtures are prohibited from engineering selection, procurement, qualification claims, and knowledge indexing.
- Exercised 21 evidence-approved interface patches for one optical payload, a four-unit 0.5 N thruster cluster, and five 800 Wh battery modules. Products without defensible quantity rules remain unselected.
- Added a persistent `product_budget_minima` ledger and downstream reapplication checks so product-derived mass and power floors survive cross-domain coupling, operational resizing, physical sizing, solar-array optimization, and CAD generation.
- Corrected observation sizing so traceable product minima can raise payload mass and power without weakening ordinary tamper detection.
- Removed the non-physical rule that treated the initial solar-array seed as a hard upper limit. The seed is now informational, while time-domain load, eclipse, SOC, and generation closure retain veto authority.
- Added end-to-end fixture provenance propagation, formal-task SHA-256 isolation checks, failure-state diagnostics, a Chinese benchmark report, detailed deployed/stowed STEP outputs, and a dedicated regression test.
- The completed benchmark passes evidence promotion, three quantity-aware assemblies, budget commit, downstream minimum preservation, physics conservation, final verification, CAD creation, and formal large-Earth-observation task isolation.
- Validation: the isolated full workflow, all 42 quick-regression tests, and the UTF-8 text gate pass under `F:\conda\envs\cubesat_env\python.exe`.

## 2026-07-24: Quantity-aware product assembly integration

- Added `ProductAssemblyIntegrationAgent` and workflow `v0.25.0` between subsystem architecture selection and product-interface budget reconciliation.
- Unit product values can no longer represent complete installed hardware. The new transaction computes installed quantity, simultaneously active quantity, aggregate mass/power/energy/thrust, source traceability, and architecture compatibility before any budget impact is considered.
- Added quantity modes for fixed mission payload count, architecture-state paths, and capacity-driven ceiling ratios with declared spare units. Propulsion reads the selected cluster count and verifies unit thrust against the propulsion architecture; battery modules are rounded up from required capacity and include an explicit spare.
- Missing quantity rules, invalid active redundancy, missing aggregate attributes, or product-to-architecture mismatches roll back the complete assembly transaction. Products without defensible quantity logic, including the current onboard-computer assembly and deployment mechanism candidates, remain blocked from system integration.
- Reordered the workflow so propulsion and solar-array architectures resolve before product assembly. A committed product-budget transaction automatically reruns cross-domain coupling, operational platform resizing, and solar-array architecture before CAD and downstream physics verification.
- Updated budget reconciliation to consume installed assembly totals rather than unit values. Existing budgets remain minimum allocations and cannot be automatically reduced.
- The current large Earth-observation run still has no evidence-approved product selection; both assembly and budget transactions are read-only `noop` operations with no state contamination.
- Validation: propulsion-cluster aggregation, battery ceiling quantity, compatibility rejection, missing-rule rollback, assembly-total budget mapping, complete large Earth-observation workflow, all 41 quick tests, and the UTF-8 text gate pass.

## 2026-07-24: Transactional product-interface budget reconciliation

- Added `ProductInterfaceBudgetAgent` and workflow `v0.24.0` to consume only evidence-approved product-interface parameters and reconcile explicitly declared system-budget impacts before autonomous design proceeds.
- Added transactional semantics: product values are staged in `product_interfaces`, budget impacts may only raise configured minima, and the complete change set is rolled back on invalid targets, invalid values, unsupported modes, or explicit system-mass-limit violations.
- Added task-level reconciliation contracts for safe preliminary impacts: optical payload mass and power, onboard computer mass and bus power, battery mass, and deployment-mechanism structural mass. No automatic propulsion-cluster mass mapping is allowed before architecture quantity is known.
- The reconciler never reduces an existing allocation. Successful transactions remain pending downstream design-loop, coupling, physics, and final verification vetoes; local success is not publication approval.
- Extended the Chinese evidence report and dual-track framework with transaction status, patch counts, rollback behavior, and downstream re-verification requirements.
- The current large Earth-observation run has no selected product and no approved product parameters, so the transaction is a read-only `noop` with zero interface patches, zero budget patches, and no task-state mutation.
- Extended cross-task and dedicated tests for minimum-budget raising, no automatic budget reduction, invalid-target rejection, explicit mass-limit rollback, no-selection hold, and non-applicable missions.
- Validation: the complete large Earth-observation workflow passes, all 40 quick-regression tests pass, and the UTF-8 text gate passes under the project Python 3.11 environment.

## 2026-07-24: Evidence-to-design parameter promotion isolation

- Added `EvidenceParameterPromotionAgent` and workflow `v0.23.0` to prevent WebSearch snippets or model-prior values from entering engineering design state.
- Added deterministic source-priority, source-ID, required-attribute, value-type, and unit gates. P4 WebSearch values are rejected; traceable P0-P3 values can be approved only after an explicit candidate selection.
- Added a dedicated `product_interfaces` staging namespace. Even approved product values cannot directly overwrite mass, power, thermal, propulsion, payload, or CAD budgets; a later cross-domain budget reconciliation step must accept them explicitly.
- Added task-level product interface bindings for optical payload, onboard computer, green monopropellant thruster, battery module, and solar-array deployment mechanism without selecting any specific product or importing missing values.
- Extended the large Earth-observation report with parameter-promotion status. The current run has zero declared selections, zero approved items, and zero approved patches, so it remains `pass_with_gaps` at PDR-support scope with no parameter contamination.
- Extended the three-mission isolation regression: large Earth observation exercises the hold state, while lunar 12U and LEO communications return `not_applicable` and remain unaffected.
- Validation: the complete large Earth-observation workflow passes, all 39 quick-regression tests pass, and the UTF-8 text gate passes under the project Python 3.11 environment.

## 2026-07-24: API-driven multi-query product evidence comparison

- Replaced one-query-per-domain product discovery with 25 focused WebSearch queries covering exact products, official domains, and equivalent product families; 105 deduplicated results were collected across five evidence domains.
- Added `compare_product_evidence_with_model.py`, which calls the configured `deepseek-v4-pro` endpoint to rank evidence-limited candidates without inventing missing product values.
- Added deterministic source-ID and verbatim-excerpt validation. The final comparison contains no invalid source IDs and no untraceable extracted excerpts; search claims remain P4 discovery evidence and are not promoted to verified interface values.
- The model retained five evidence-limited references: SATLANTIS `iSIM-170`, a GR740 radiation-hardened SoC reference rather than an integrated computer assembly, a NASA-described 5 N AF-M315E green thruster, an EnerSys ABSL Europa Clipper battery configuration, and a CREAM 4.5 kN hold-down/release mechanism.
- No candidate is treated as a final product selection. Required mass, power, envelope, mounting, thermal, dynamic, pressure, life, and qualification attributes remain explicit where absent.
- Extended the Chinese product-evidence report with model assessments, ranked source links, unresolved attributes, and next actions. The full large Earth-observation workflow passes at PDR-support scope, all 38 quick tests pass, and the text-encoding gate passes.

## 2026-07-24: Product evidence maturity and release-target gating

- Added `ProductEvidenceAgent` and workflow `v0.22.0` to distinguish method evidence, search candidates, official product sources, verified interface data, and qualification-ready evidence.
- Added release-target semantics: the current large Earth-observation PDR-support run may continue as `pass_with_gaps`, while the same evidence set is deterministically blocked for a CDR release target.
- Replaced the broad component WebSearch collection with five explicit evidence contracts for the optical payload, GR740-class onboard computer, 5 N-class green monopropellant thruster, spacecraft battery module, and solar-array deployment mechanism.
- Re-ran the configured WebSearch API. Candidate coverage is 60%: the onboard computer and battery have official source entry points, green propulsion has only a non-official candidate, and the optical payload and deployment mechanism remain method-only.
- No product is marked interface-verified because required mass, power, envelope, material/thermal/mechanical interfaces, life, and qualification attributes remain incomplete. Web snippets cannot populate engineering budgets automatically.
- Added `product_evidence_maturity_zh.md`, persisted `product_evidence.json`, and extended the generated multi-Agent report with evidence coverage and open-item counts.
- Corrected local evidence source priorities for handbook chapters, textbooks, technical memoranda, recommended standards, mission handbooks, and informational reports so registered engineering documents no longer fall through to model-prior priority.
- Validation: the full large Earth-observation workflow passes at the declared PDR-support target; all 38 quick-regression tests and the UTF-8 text gate pass under the project Python 3.11 environment.

## 2026-07-24: Dual-track mission contract and capability promotion baseline

- Added `MissionDesignContractAgent` and the `mission_design_contract_gate` to separate hard requirements, soft objectives, assumptions, and open engineering items before specialist design begins; workflow version is now `v0.21.0`.
- Added the capability-promotion audit so task-derived propulsion and solar-array methods enter the common core only after parameterization, physical gates, explicit `not_applicable` behavior, task-literal isolation, and validation by at least two mission families.
- Expanded the large Earth-observation stage profile to 11 hard requirements spanning mission, platform, orbit, payload, power, data and communications, ADCS, propulsion, thermal, structure/CAD, and operations.
- Added the three-mission isolation regression for large Earth observation, lunar 12U observation, and LEO communications. Fixed malformed `common_agents` YAML indentation that had disabled resource arbitration and mission-contract execution in the full workflow, then added explicit activation assertions.
- Regenerated the large Earth-observation workflow state. The mission contract, final verification, all 11 requirement records, and capability-promotion audit pass with 100% rule-level traceability and verification coverage.
- Added the Chinese engineering requirements-verification matrix and dual-track development boundary document. Four product-evidence gaps and the E2/PDR CAD maturity boundary remain explicit; rule closure does not imply CDR or manufacturing readiness.
- Validation: `tests/test_dual_track_baseline.py`, `tests/evaluate_config.py`, the full 37-test quick profile, and `scripts/validation/check_text_encoding.py` all pass under `F:\conda\envs\cubesat_env\python.exe`.

## 2026-07-23: Latest CAD and Chinese overall-design report synchronization

- Replaced the historically corrupted large Earth-observation report generator with a clean UTF-8 implementation whose internal logic uses English identifiers and whose generated user-facing report remains Chinese.
- Regenerated the primary Markdown and Word overall-design reports from the latest shared state. They now describe the `4x0.5 N` chemical thruster cluster, final-mass single-failure thrust gate, per-unit `0.595058 mm` throat, four CAD thruster sets, and rejected electric/hybrid candidates.
- Updated the solar-array chapter from the stale final `1x4` serial description to the selected `2x2` branched architecture, including all three candidates, physical gates, engineering scores, `1941.012346 mm` deployed span, `1632 mm` chord, and current stowed/deployed limitations.
- Synchronized bus dimensions, mass, CAD component counts, structure/material statements, simulation evidence, workflow version, and output paths. Markdown and DOCX content checks, Python syntax, and UTF-8 gates pass.

## 2026-07-23: Mission-timed propulsion architecture synthesis

- Added `PropulsionArchitectureAgent` before flowpath geometry so thrust is synthesized from wet-mass estimate, event delta-v, maneuver window, design factor, discrete thrust classes, symmetry, and single-thruster-failure capability instead of accepting the stage-test `5 N` seed as a design result.
- Added auditable chemical monopropellant cluster, Hall-electric, and hybrid candidates. Electric and hybrid candidates are rejected until an explicit electric-propulsion power allocation is supplied.
- Separated installed total thrust from per-thruster thrust. Orbit transient analysis consumes cluster total thrust while nozzle and catalyst-bed geometry consume unit thrust.
- Added multi-thruster CAD placement, propulsion-architecture state persistence, final verification, workflow dependencies, mission capability activation, and regression coverage. Workflow version is now `0.20.0`.
- Added a post-resizing single-thruster-failure burn-window gate so the final wet mass must still satisfy the architecture thrust requirement; the dedicated architecture test is included in the standard quick regression profile.

## 2026-07-23: Physics-closed monopropellant flowpath and CAD envelope

- Replaced the empirical CAD nozzle throat and exit scaling with a pressure-fed compressible-flow evaluator using thrust, specific impulse, effective characteristic velocity, chamber pressure, specific-heat ratio, thrust-coefficient efficiency, and expansion ratio.
- Added `PropulsionGeometryAgent` before platform resizing and CAD so propellant density, mass flow, feed pressure, catalyst-bed envelope, chamber dimensions, nozzle flowpath, wall thickness, and hot-structure material propagate through the shared mission state.
- Corrected the 5 N, 220 s classical hydrazine screening throat from the invalid `7.354 mm` value to `1.881737 mm`; the resulting flow exit is `13.741799 mm`, outer exit is `15.741799 mm`, expansion ratio is `53.329705`, and divergent length is `22.131177 mm` at `1.0 MPa` chamber pressure.
- Added physics and release gates for mass-flow closure, characteristic velocity, thrust coefficient, expansion ratio, feed-pressure hierarchy, throat manufacturability, thermal screening, and CAD wall clearance.
- Separated hot thruster structure material from the titanium tank and aluminum valve material category, added P4 web-evidence traceability, tests, and a Chinese engineering report.

## 2026-07-23: Autonomous solar-array topology trade and branched 2x2 CAD support

- Added `SolarArrayArchitectureAgent` before CAD generation so required active area is no longer converted directly into a hard-coded serial panel chain.
- Added model-ranked selection among physically gated `1x4`, `2x2`, and `2x3` candidates, with an auditable deterministic fallback when the configured model endpoint is unavailable.
- Added deterministic gates for active-area closure, panel dimensions, and stowed segment length plus engineering scoring for cantilever span, deployed chord, moving joints, panel count, and branch synchronization risk.
- Added branched multi-row CAD generation with row/column panel identities and a root branch yoke while retaining the stowed panel stack.
- Enabled AI topology selection for the hundred-kilogram Earth-observation stage profile and added architecture state persistence and tests.
- Added an engineering-score degradation veto and explicit minimization semantics after the model incorrectly treated a higher topology score as preferable; AI ranking can no longer override a materially better feasible topology.
- Added an explicit non-applicable architecture result for legacy profiles without a sized active area so generic and lunar workflows retain their geometry fallback without presenting it as an optimized trade.
- Removed the soft engineering-score degradation veto from AI topology selection. `2x2` remains one feasible trade candidate rather than a preferred or mandatory layout; only deterministic physical gates can reject a model-selected topology.

本文件从 2026-07-21 起持续记录每轮实质性开发。更早的重要演进见
`doc/framework/development_history.md`。

## 记录规则

每次完成以下任一工作时，必须在本文件顶部追加记录：

- 新增或删除模块、Agent、任务族、能力或仿真后端。
- 修改物理模型、设计变量、约束、验证规则或任务工作流。
- 修改知识库准入、抽取、索引、embedding 或正式知识规模。
- 修改外部软件路径、API 接口、运行环境或 Python 环境。
- 修复会改变设计结果、发布门禁或工程解释的重要缺陷。
- 明确新的工程边界、风险、未完成项或下一开发周期。

每条记录至少包含：

1. 日期和开发周期名称。
2. 修改的主要文件。
3. 行为或工程含义。
4. 验证命令与结果。
5. 新增限制、风险和下一步。

纯格式调整和无行为影响的拼写修复可以合并记录。

## 2026-07-23：推进喷管物理复核与太阳翼失效裕量

### 复核结论

- 5 N、220 s 推力器质量流率为 2.3175 g/s；当前 7.354 mm 喉径反推燃烧室压力仅 0.0668 MPa，不能作为真实流道尺寸。
- 在 0.6–1.5 MPa、`c*=1200 m/s`、`Cd=0.98` 的筛选假设下，喉径范围约 1.55–2.45 mm；出口直径仍需按推进剂、膨胀比和热设计确定。
- 当前太阳翼为左右两翼、每翼四段，共八段；四段/侧首先由 1170 mm 收拢段长限制决定。
- 名义寿命初期可损失两段保持时序闭合；叠加 20% 寿命末期衰减后仅允许损失一段。
- 三段/侧在寿命初期可工作，但寿命末期出现 SOC 耗尽和负载缺口，因此当前四段/侧不属于无意义冗余。
- 新增 `propulsion_nozzle_and_solar_array_validation_zh.md` 记录公式、假设和失效回放结果。

## 2026-07-23：CAD 工程成熟度审查与实体方向修正

### 修改与结论

- 重新导入展开与收拢 STEP，独立核验实体数和全局包围盒。
- 发现太阳翼根部/折叠铰链及收拢电池片工作平面方向错误，收拢宽度曾虚增至 2115.506 mm。
- 修正实体方向后，收拢包围盒为 1180 × 954 × 1479.030 mm；展开包围盒为 8916.049 × 954 × 1479.030 mm。
- 新增 `component_geometry_envelope_consistency` 门禁，实体轴向包围盒与声明尺寸最大误差不得超过 0.5 mm。
- 新增 `cad_engineering_maturity_assessment_zh.md`，将当前 CAD 评为 E2：接口感知初步工程模型（PDR 支撑级），综合评分 2.8/5。
- 修正后完整任务、33 项快速回归、端到端烟雾工作流和 UTF-8 编码检查全部通过。

### 工程边界

- 完整 STEP 已可网格化，但静力和模态仍使用质量等效主舱，不能评为完整装配 FEM。
- 缺少紧固件、公差、机构内部件、真实管路、制造图和 BOM，因此尚未达到 E3/CDR 或 E4/制造级。

## 2026-07-23：内部装箱、收拢太阳翼与 CAD 机构深化

### 修改

- 新增 `cad_layout.py`，执行下部电池/航电、中部飞轮与推进设备、上部载荷舱的分区装箱。
- 核心设备增加 12 mm AABB 间隙和载荷舱垂向净空门禁；大型回归净空为 134.375 mm，无碰撞对。
- 太阳翼段数同时受展开段长和主舱收拢高度约束；当前每翼四段，单段 964.506 mm，收拢堆厚度 22 mm。
- 自动生成独立收拢 STEP，收拢高度、宽度、对称性和文件完整性进入发布门禁。
- 增加设备角支架、四层甲板、贮箱支撑环、阀组、绕开飞轮的三段管路、太阳翼根部支架、铰链销、驱动器和压紧释放装置。
- 工作流升级至 `0.17.0`，新增内部装箱与收拢构型最终发布规则。

### 验证

- 展开 STEP 包含 81 个体，收拢 STEP 包含 83 个部件；Gmsh 完成展开构型 81 体网格化。
- 完整多 Agent 工作流、GMAT、Gmsh、CalculiX 和最终验证均为 `pass`。
- CAD、物理定容和平台再定容专项测试通过。
- 33 项快速回归、`tests/smoke_workflow.py` 和 UTF-8 编码门禁全部通过。

### 当前边界与下一步

- 当前装箱使用轴对齐包络，不包含线缆弯曲半径、工具空间和任意姿态实体碰撞。
- 机构和推进细节仍是接口包络；预紧、轴承、弹簧、释放内部件、焊缝与流阻尚未详细设计。

## 2026-07-23：时序驱动平台再定容与大型对地观测任务修正

### 修改

- 新增 `platform_resizing.py` 和 `OperationalPlatformResizingAgent`，按任务时序重新计算太阳翼功率、电池容量、推进剂、质量和主舱尺寸。
- 工作流升级至 `0.16.0`，新增 `platform_resizing` 状态、发布门禁和增量执行依赖。
- `spacecraft_cad.py` 支持双侧多段折叠太阳翼、合理长宽比的推进剂箱与飞轮包络，以及内部部件包含门禁。
- 大型对地观测任务由 3200 W、3000 Wh 种子收敛至 1250 W、400 Wh；总质量由 344.822 kg 降至 285.875 kg。
- 太阳翼由 16 m²、每翼约 16 m 的狭长单板改为 6.25 m²、每翼三段、展开长度约 3.882 m 的折叠构型。
- `PowerAgent` 将旧静态全负载结果降级为审计证据，最终 `tool_result` 与时序计算一致。
- 重写大型对地观测中文详细报告模板，消除历史乱码和旧数值，补充平台再定容、太阳翼拓扑、材料和内部容纳证据。
- 修复主推力器喷管固定为 `Ø14 × 18 mm` 的符号化建模错误；现在按推力等级生成喷管、安装法兰和舱内推力室，并增加推力缩放、长径比和膨胀比门禁。5 N 回归喷管出口直径为 58.541 mm、长度为 79.030 mm。

### 验证

- 完整大型对地观测任务、GMAT、Gmsh 和 CalculiX 后端运行成功，全部发布门禁为 `pass`。
- 33 项快速回归、`tests/smoke_workflow.py` 和 `scripts/validation/check_text_encoding.py` 全部通过。

### 当前边界与下一步

- 当前包含门禁不替代真实三维装箱、部件碰撞、线缆与维护空间分析。
- 后续应增加收拢状态 STEP、太阳翼铰链/释放机构、装配接触 FEM 和最终 ANSYS 验证。

## 2026-07-23：重试退避、死信隔离与 MQTT 依赖安装

### 修改

- 在 `F:\conda\envs\cubesat_env` 安装 `paho-mqtt 2.1.0`，pip 缓存定向到 F 盘项目目录。
- 新增 `delivery_failure.py`，提供最大尝试次数、指数退避、最大延时和死信持久化。
- 进程内、可靠 JSONL 和 MQTT 本地重投支持 `retry_after_seconds`。
- JSONL 检查点同时保存重试次数，跨进程恢复后继续执行最大尝试门禁。
- 达到上限的消息从主队列移除并写入 `outputs/state/dead_letters.jsonl`，避免永久阻塞。
- 死信默认只保存错误元数据和载荷 SHA-256，不保存原始载荷。
- MQTT 插件完成 `paho-mqtt 2.1.0` 离线实例化和手动 ACK 能力验证；工作流升级至 `0.15.0`。

### 验证

- 最大重试、零延时测试重投、死信生成、载荷哈希、JSONL 重试次数恢复和 MQTT 离线构造通过。
- 32 项快速回归、`tests/smoke_workflow.py` 和 UTF-8 编码门禁全部通过。

### 当前边界与下一步

- 尚未提供真实 broker、主题、TLS 和认证参数，因此未进行网络联调。
- 下一步可开发死信审批重放和故障注入；真实 MQTT 接入等待连接参数。

## 2026-07-22：可靠投递确认与传输插件注册表

### 修改

- 新增 `TransportDelivery` 和 `ReliableMessageTransport` ACK/NACK 契约。
- 进程内传输支持投递次数、失败重投和成功确认。
- 新增可靠 JSONL 传输，整批确认后才原子更新持久检查点，拒绝后可跨进程重放。
- `OperationsRuntimeController.poll_reliable_transport()` 在快照保存后 ACK，异常时逆序 NACK。
- 新增 `transport_plugins.py`，内置 `memory`、`reliable_jsonl` 和可选 `mqtt` 工厂。
- MQTT 连接器要求手动 ACK，支持 QoS、TLS、认证和 JSON/CCSDS 载荷；不支持手动 ACK 的 SDK
  会被拒绝。
- 新增 `WorkflowRunner.poll_reliable_operations_transport()`、`tests/test_reliable_transport.py` 和
  `doc/framework/reliable_transport_plugins.md`；工作流版本升级为 `0.14.0`。

### 验证

- 进程内 ACK/NACK、重投次数、JSONL 检查点恢复、插件注册和运行控制器失败重投专项测试通过。
- 32 项快速回归、`tests/smoke_workflow.py` 和 UTF-8 编码门禁全部通过。

### 当前边界与下一步

- 当前 Python 3.11 环境未安装 `paho-mqtt`，真实 MQTT broker 尚未配置和联调。
- 下一周期建议增加最大重试、指数退避、死信队列，并等待用户确定真实代理和安全参数。

## 2026-07-22：可插拔消息传输、CCSDS 包边界与 FDIR 规则表

### 修改

- 新增 `message_transports.py`，定义统一接收协议并提供进程内队列和 JSONL 追加文件传输。
- 新增 `ccsds_packets.py`，严格解析 CCSDS Space Packet 主头、长度、APID 和序列字段。
- APID 必须显式登记编码和消息类型；未登记 APID、截断、长度不符和非法 JSON 数据明确拒绝。
- CCSDS 14 位序号门禁支持 `16383 -> 0` 合法回绕。
- `OperationsRuntimeController` 支持直接接收 CCSDS 包或轮询任意 `MessageTransport`。
- FDIR 条件和动作迁移到 YAML 规则表，显式声明阈值路径、操作符、优先级、状态、严重性和模式动作。
- 新增 `WorkflowRunner.poll_operations_transport()`、`tests/test_message_transport_ccsds.py` 和
  `doc/framework/message_transport_ccsds.md`；工作流版本升级为 `0.13.0`。

### 验证

- CCSDS 主头、APID、长度拒绝、序号回绕、进程内传输、JSONL 增量读取和 FDIR 规则专项测试通过。
- 31 项快速回归、`tests/smoke_workflow.py` 和 UTF-8 编码门禁全部通过。

### 当前边界与下一步

- 尚未实现辅助头、分段、CRC、链路帧、认证、加密或真实消息代理连接器。
- 下一周期建议建立传输插件注册表、可靠投递确认和选定消息代理连接器。

## 2026-07-22：遥测适配、运行快照与基础 FDIR

### 修改

- 新增 `operations_runtime.py`，提供 JSON 遥测适配、外部运行消息适配、运行快照和 FDIR 状态机。
- 新增 `configs/operations_runtime.yaml`，显式配置字段映射、单位、质量标志、数值范围、防抖和安全模式。
- 遥测支持电池比例与存储字节/MB转换，拒绝无效质量、不支持单位、越界值和非递增源序号。
- FDIR 只使用任务声明的最低 SOC 和存储容量；支持 `nominal`、`degraded`、`safe` 及可逆恢复。
- `runtime_disabled_modes` 同时约束 MILP 与贪心回退，安全态导致强制任务不可行时阻止发布。
- `RuntimeSnapshotStore` 使用临时文件原子替换保存资源、已完成请求、源序号和 FDIR 状态。
- `WorkflowRunner.ingest_operations_messages()` 接入运行层；工作流版本升级为 `0.12.0`。
- 新增 `tests/test_operations_runtime.py` 和 `doc/framework/operations_runtime.md`。

### 验证

- 遥测单位转换、质量拒绝、源序号门禁、低 SOC 安全态、发布阻断与恢复专项测试通过。
- 30 项快速回归、`tests/smoke_workflow.py` 和 UTF-8 编码门禁全部通过。

### 当前边界与下一步

- 当前接受规范化 JSON，不直接解码二进制 CCSDS，也未连接消息代理。
- 下一周期建议增加可插拔传输接口、CCSDS 包适配边界和更完整的 FDIR 动作表。

## 2026-07-22：事件驱动运行状态总线

### 修改

- 新增 `operations_event_bus.py`，统一资源遥测、地面站取消、目标不可用、碰撞规避和分系统故障事件。
- 新增持久事件账本、事件 ID 幂等去重、确定性批处理顺序、非关键事件防抖和关键事件抢占。
- 资源事件将当前 SOC、存储量和已完成请求传入滚动规划；地面站取消支持显式备用站切换。
- 碰撞规避以绝对时间运行窗口插入强制推进请求，不依赖地面或目标可见窗口。
- 强制请求或资源后验回放不可行时发布状态为 `blocked`；结果列出精确失效步骤，并区分是否需要
  完整物理工作流刷新。
- `WorkflowRunner.process_operations_events()` 将事件状态和账本保存到任务输出目录。
- 新增 `tests/test_operations_event_bus.py` 和 `doc/framework/operations_event_bus.md`；工作流版本更新为
  `0.11.0`。

### 验证

- 专项事件测试通过：低 SOC、备用站切换、云量取消、碰撞规避、重复事件和发布阻断。
- 29 项快速回归、`tests/smoke_workflow.py` 和 UTF-8 编码门禁全部通过。

### 当前边界与下一步

- 当前由调用方推送规范化事件，尚未接入实时消息代理、CCSDS 遥测解码和完整 FDIR 状态机。
- 下一周期建议建立遥测/消息适配器和运行状态快照，再增加概率机会约束与故障恢复策略。

## 2026-07-22：外部工具指纹、鲁棒窗口与滚动重规划

### 修改

- 新增 `external_tool_fingerprints.py`，对 GMAT、Gmsh、CalculiX、PrePoMax 和 ANSYS 可执行文件
  记录路径、存在性、大小、修改时间、声明版本和完整 SHA-256。
- 活动结果指纹只包含当前启用且实际参与计算的 GMAT、Gmsh 和 CalculiX；禁用的 ANSYS 与
  交互用 PrePoMax 只进入库存指纹，不导致日常工程仿真缓存失效。
- 外部活动工具变化会直接失效 `engineering_simulation`，随后按仿真输出内容哈希决定下游重算。
- 工程仿真 `backend_registry` 和 `execution_cache.json` 同时保存外部工具指纹，设计结果可追溯到
  具体二进制文件。
- `long_horizon_planning.py` 支持任务显式给出的窗口开始延迟、结束提前和食段扩展；MILP 在
  保守环境上选取活动，未配置时不虚构不确定性边界。
- 新增 `LongHorizonPlanner.replan`，根据当前历元、已完成请求、电池 SOC 和存储量重新生成
  剩余轨道窗口与计划，并输出绝对任务时间。
- 新增鲁棒性发布规则、报告字段、`tests/test_external_tool_fingerprints.py`、
  `tests/test_robust_replanning.py` 和 `doc/framework/robust_replanning.md`。
- 工作流版本更新为 `0.10.0`。

### 阶段结果

- 实际登记 8 个工具文件；GMAT R2026a、Gmsh 4.15.2、CalculiX 为活动工具，PrePoMax 2.5.0
  和 ANSYS 2024 R2 四个入口为非活动库存证据。
- 完整工具清单哈希耗时约 `0.43 s`。
- Earth 7 天任务在窗口起点延迟 1 分钟、终点提前 1 分钟、食段扩展 1 分钟的保守场景下，
  强制任务完成率和任务价值比均为 `1.0`，后验资源回放通过。
- 在任务第 1440 分钟、已完成赤道强制任务、SOC 75%、存储 0.1 GB 条件下，滚动重规划完成
  剩余东/西目标，所有新活动绝对时间均晚于重规划历元。
- 28 项快速回归、完整烟雾工作流、鲁棒发布门禁和编码检查全部通过；最新外部工具指纹缓存下
  增量运行 25/25 步命中，约 `0.48 s`，最终验证为 `pass`。

### 当前边界与下一步

- 鲁棒边界是任务显式给出的确定区间，尚不是概率机会约束。
- 重规划入口尚未连接实时遥测、云量、地面站取消和碰撞规避事件总线。
- 下一周期建议建立事件驱动的运行状态总线和重规划触发策略。

## 2026-07-22：Agent 依赖图、哈希缓存与增量重算

### 修改

- 新增 `incremental_execution.py`，比较前后任务配置、执行直接失效映射、传播真实输出变化，
  并以 SHA-256 校验每个 Agent 输出。
- 新增 `configs/incremental_execution.yaml`，覆盖任务、平台、预算、运行环境、长期规划和
  仿真覆盖等配置路径；未知配置变化按安全策略触发全量重算。
- 工作流版本更新为 `0.9.0`，新增 `outputs/state/execution_cache.json`。缓存清单保存任务配置
  快照、工作流版本、运行时源码/配置指纹和逐步骤输出哈希，不复制第二份设计状态。
- 核心 Python、RAG Python 或 YAML 配置变化会使缓存整体失效；STEP、网格和求解文件缺失会
  使对应步骤强制重算。
- 直接失效步骤输出未变化时，传播在该步骤停止；输出变化时才重算依赖 Agent。
- 文档步骤使用全部前序状态作为缓存依赖，防止验证状态不变但报告内容发生变化时复用旧报告。
- `WorkflowRunner.run()` 默认保持全量执行；只有显式 `incremental=True` 才启用缓存。
- `compile_and_run_mission` 和 `run_mission_design` 暴露相同增量参数，并在状态与 trace 中记录
  命中、重算和失效原因。
- 新增 `tests/test_incremental_execution.py` 和 `doc/framework/incremental_execution.md`。

### 验证

- 合成依赖图覆盖局部失效、输出未变化停止传播、未知配置全量失效、关键产物缺失重算和
  运行时指纹失效。
- 标准月球工作流无配置变化时，25 个步骤全部缓存命中，报告保持一致；实测约从 `99.5 s`
  降至 `0.21 s`。
- 仅修改长期规划周期时，只重算 `long_horizon`、`verification` 和 `document`，其余 22 步复用；
  恢复原配置后同样只重算这 3 步，最终验证为 `pass`。
- 26 项快速回归、完整烟雾工作流和编码检查通过；最新缓存清单下增量运行 25/25 步命中，
  用时约 `0.36 s`，最终验证为 `pass`。

### 当前边界与下一步

- 缓存当前按任务输出目录隔离，尚不跨任务共享 Agent 结果。
- `.env` 和远端联网服务内容不进入指纹；需要刷新联网证据时必须运行全量模式。
- 下一周期建议增加外部求解器版本指纹，并开发滚动时域重规划和窗口不确定性鲁棒优化。

## 2026-07-22：长期任务约束优化调度

### 修改

- 新增 `schedule_optimization.py`，使用 `scipy.optimize.milp`/HiGHS 从轨道窗口候选中选择
  长期任务和下行活动，替换最终规划阶段的纯优先级贪心决策。
- 优化模型联合约束任务唯一性、强制任务、最早时间、截止期、活动互斥、姿态转换、增量能量、
  时序存储、下行容量、边界数据积压和任务显式给出的热模式时长。
- 强制任务使用等式约束，不使用巨大目标惩罚；目标函数最大化任务价值，并以优先级作为
  同价值决胜条件。
- `long_horizon_planning.py` 接入 MILP，保留可审计的确定性贪心回退；设计空间迭代继续使用
  快速筛选，只有最终 LongHorizon Agent 运行优化器。
- 优化结果必须重新执行分钟级电池、负载、数据和存储仿真；新增最终发布规则
  `long_horizon_optimization_post_solve`。
- 长期资源仿真支持多载荷模式的解析功率和数据率，不再只识别旧 `payload_imaging` 模式。
- 工作流版本更新为 `0.8.0`，多 Agent 报告增加调度策略、任务价值、求解和后验状态。
- 新增 `doc/framework/constraint_schedule_optimization.md` 和
  `tests/test_schedule_optimization.py`，并把优化测试注册到快速回归。

### 验证

- Earth 7 天回归从 285 个候选中选择 5 个活动，任务价值比 `1.0`，强制任务、电池、负载、
  存储和边界积压全部通过。
- Moon 7 天回归从 430 个候选中选择 3 个活动，自动排除无可见窗口的可选请求，任务价值比
  `0.6957`，强制任务和资源闭环通过。
- 25 项快速回归通过，用时约 70.4 秒。
- `tests/smoke_workflow.py` 端到端通过，优化状态 `optimal`、无回退、后验回放和新增发布规则均为 `pass`。

### 当前边界与下一步

- MILP 的能量约束是保守增量预算，最终可行性仍以分钟级确定性回放为准。
- 热约束必须由任务显式给出，不虚构通用运行时长；长期高保真热状态仍是后续工作。
- 下一周期建议建立 Agent 输出变更的依赖图和增量重算机制，减少全流程重复计算。

## 2026-07-21：12U 月球观测阶段性成果生成

### 修改

- 新增 `scripts/missions/run_lunar_12u_stage_test.py`，从通用月球观测基线构建独立 12U 阶段任务。
- 用户指定的 `300 x 200 x 200 mm` 主舱体作为显式包络约束；取消继承的隐含 `12 kg` 质量上限，
  保留质量优化目标。
- 为结构、太阳翼、机构、载荷、电源、航电、ADCS、推进和通信配置可追踪混合材料模型。
- 修复 `design_loop.py` 在固定包络质量优化时错误读取无体积约束专用质量字段的问题。
- 修复结构筛选对固定 12U 包络仍报告“无部署器体积限制”和材料证据仍写 6061 基线的问题。
- 新增 `scripts/missions/generate_lunar_12u_report.py`，从真实设计状态生成中文 Markdown 和 Word 总体详细报告。

### 阶段成果

- 生成 12U 月球多光谱观测详细报告、完整设计状态和 28 实体 STEP 在轨展开构型。
- 主舱体尺寸为 `200 x 200 x 300 mm`；STEP 全包围盒因展开太阳翼约为 `918 x 217 x 356 mm`。
- 当前总质量约 `10.671 kg`，达到分辨率约 `8.696 m`，月地链路裕量约 `12.4 dB`，
  Delta-v 裕量约 `160.283 m/s`。

### 验证与边界

- 专业协商、载荷性能、工程仿真、瞬态热、姿态动力学、物理约束和最终发布门禁全部通过。
- STEP 可重新导入，包含 28 个 solid；Word 报告可解析，包含 18 个章节和 11 个数据表。
- 当前 CAD 是太阳翼展开的在轨构型；发射收拢包络、遮光罩收拢和部署器适配尚未验证。
- 当前结果属于概念/初步工程筛选，不是制造或飞行认证数据包。

## 2026-07-21：载荷运行模式矩阵与联合时序闭环

### 修改

- 新增 `payload_modes.py` 和 `PayloadModeMatrixAgent`，把每个主要载荷解析为独立的姿态、功率、
  废热、数据和稳定性运行模式。
- 自然语言双载荷配置新增 `operations.payload_mode_matrix`、独立光学/通信机会源、合并地面目标和
  `REQ-OPS-001` 需求追踪。
- 编译器写入保守占位模式，载荷组合闭合后用真实性能和接口损耗替换，消除设计循环顺序依赖。
- `OpportunityWindowScheduler` 保留模式工程元数据；`MissionTimelineSimulator` 使用逐模式功率并按
  载荷分账数据；瞬态热读取逐模式废热；姿态动力学按模式目标与性能模型验证。
- 同时运行模式只有在全部接口允许且姿态目标一致或显式给出共同目标时才能建立。
- 修复多载荷总废热输出被主载荷废热字段覆盖的问题。
- 工作流新增模式状态文件与发布门禁，版本更新为 `0.7.0`。

### 验证

- `F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py quick`：24 项通过。
- `F:\conda\envs\cubesat_env\python.exe tests\smoke_workflow.py`：单载荷兼容流程通过。
- 双载荷确定性完整工作流：协商、载荷性能、接口、模式矩阵、姿态、热、时序、物理和最终发布
  全部通过，未调度机会为 0。
- 24 小时回归中，光学/通信模式分别运行 `90 min`/`45 min`，分别生成约 `3.039511 GB`/
  `0.339211 GB`；数值仅属于当前回归输入。

### 当前边界与下一步

- 当前机会调度仍是优先级贪心，不是全局任务价值最优解。
- 下一周期建议建立带电池、存储、姿态转换、热、下行和截止期约束的可解释调度优化器。

## 2026-07-21：多载荷接口与联合运行证据闭环

### 修改

- 新增 `payload_interfaces.py`，逐载荷核算安装面积与简化固有频率、供电线束截面/质量/损耗、
  原始数据通道容量、EMC 裕量和必须同时运行的兼容性。
- 线束质量、馈电损耗和废热进入 `PayloadPortfolioEvaluator` 聚合预算；平台安装面积由反推尺寸
  计算，不增加固定质量或体积上限。
- 新增 `PayloadInterfaceAgent`、`payload_interfaces` 工作流状态文件和最终发布门禁，工作流版本
  更新为 `0.6.0`。
- 自然语言双主载荷配置增加显式概念级接口参数和 `REQ-IFC-001` 需求追踪。
- 每个载荷输出配置路径、性能结果路径、成熟度、安装、线束、数据与 EMC 证据。
- 新增 `tests/test_payload_interfaces.py`，覆盖正常闭环、数据容量不足和必须并行时 EMC 不足三类路径。

### 验证

- `F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py quick`：23 项通过。
- `F:\conda\envs\cubesat_env\python.exe tests\smoke_workflow.py`：单载荷兼容流程通过。
- 禁用联网并使用确定性提案运行自然语言光学 + 多波束通信完整工作流：协商、载荷性能、接口、
  工程仿真、姿态动力学、热、物理约束和最终验证全部通过。
- 本轮双载荷回归接口质量约 `0.095119 kg`、馈电损耗约 `10.821282 W`，安装需求 `0.09 m2`，
  可用面积 `0.27104 m2`；这些数值只属于当前回归输入。

### 当前边界与下一步

- 当前安装模型是点刚度近似，EMC 是裕量门禁，尚不是详细支架有限元或传导/辐射耦合分析。
- 下一周期建议建立统一载荷运行模式矩阵和时序优化，再深化连接器、线束路由与结构接口模型。

## 2026-07-21：命名空间化多主载荷预算与联合物理闭环

### 修改

- 新增 `payload_portfolio.py`，独立计算多个主要载荷并聚合质量、功率、废热、数据率、通信配置、
  散热器面积和太阳翼需求。
- `mission_routing.py` 允许具有完整 `budgets.payloads.<model_name>` 命名空间的多性能模型任务；
  缺失命名空间时保持明确拒绝。
- `observation_performance.py` 接入载荷组合求值，同时保留光学和通信单载荷路径。
- `requirements_engine.py` 支持把“地球观测 + 宽带通信载荷”编译为双主载荷、无固定体积上限、
  质量优化的任务配置。
- `budgets.payload` 保留为主载荷可编辑兼容接口，避免破坏既有单载荷任务。
- 新增 `tests/test_payload_portfolio.py` 并注册到快速测试；Agent 与验证规则文字改为载荷组合语义。
- 修复轨道周期末端过短任务段：少于 `minimum_tail_segment_min` 的未锁定末段并入前一模式，
  避免大角度姿态转换时间不足。

### 验证

- `F:\conda\envs\cubesat_env\python.exe scripts\validation\run_tests.py quick`：22 项通过。
- `F:\conda\envs\cubesat_env\python.exe tests\smoke_workflow.py`：通过。
- 自然语言编译的光学成像 + 可扩展多波束通信双主载荷完整工作流通过；协商、姿态动力学、
  瞬态热、物理约束和发布验证均为 `pass`。
- 双主载荷回归结果为约 `33.16 kg`、`440 x 440 x 600 mm`，仅用于回归，不是通用设计基线。

### 当前边界与下一步

- 当前组合闭环聚合共享标量工程预算；新增载荷类型仍需注册性能模型和命名空间。
- 下一周期深化安装包络与刚度、线束/数据通道、EMC、同时运行时序和逐载荷证据追踪。

## 2026-07-21：项目持久记忆与可读性整理

### 修改

- 重写 `README.md`，将项目定位修正为通用智能自主卫星设计系统。
- 新增 `PROJECT_MEMORY.md`，记录硬性原则、当前状态、环境、限制和恢复提示词。
- 新增 `doc/framework/development_history.md`，保存早期 MVP 至当前的重要演进。
- 新增 `doc/framework/project_structure.md` 和框架文档索引。
- 明确项目 Python 统一使用 `F:\conda\envs\cubesat_env\python.exe` 3.11。
- 记录当前 `.git` 不是有效工作树，不能依赖提交历史回滚。

### 验证

- 交接文档路径和非空检查通过。
- UTF-8 与常见乱码检查通过。
- 知识库准入测试通过。

### 下一步

- 开发多主载荷命名空间化预算与联合物理闭环。

## 2026-07-21：星载网络与接口知识库补充

### 修改

- 新登记 10 份资料，其中 8 份生产准入、1 份案例隔离、1 份待审扫描件。
- 正式知识库更新为 31 份生产文档、11,964 分块、1,220 约束卡和 11,964 个向量。
- 新增 SpaceWire、SpaceFibre、SpaceVPX、模块化开放接口、电源 LCL 和深空通信知识。
- `rag/extract_docs.py` 增加 Python 3.11 下既有加密 CCSDS PDF 的可信文本回退。
- `scripts/maintenance/promote_knowledge_staging.py` 增加安全的 `--help` 和 `--dry-run`。

### 验证

- 分块和向量 ID、顺序、数量一致，全部为 1,024 维。
- 生产索引中非生产资料和案例复制风险命中均为 0。
- 四组新增主题检索验收通过。

## 2026-07-21：能力组合与动态 Agent 编排

### 修改

- 任务由能力集合驱动，可在基础任务族上增加通信中继等能力。
- 新增动态 Agent 激活原因和可审计执行计划。
- 新增姿态目标和可选定量共享资源仲裁。
- 能力冲突在知识检索、CAD 和仿真前即时否决。
- 自然语言编译器支持“地球观测 + 通信中继”。

### 验证

- 21 项快速回归通过。
- 地球观测 + 通信中继混合任务完整闭环通过。
- 姿态冲突和共享功率超限否决测试通过。

### 当前边界

- 仅支持一个主要载荷模型与多个辅助能力。
- 光学和多波束通信双主载荷需要命名空间化预算后才能安全组合。

## 2026-07-21：百公斤级高分辨率对地观测阶段测试

### 修改

- 新增 `scripts/missions/run_large_earth_observation_stage_test.py`，完成 550 km SSO、1 m GSD、
  数百公斤级无固定质量/体积上限的对地观测任务闭环。
- `observation_performance.py` 支持载荷质量和功率证据下限，同时保留性能模型反推值。
- `configs/materials.yaml` 新增铝/CFRP/蜂窝主结构和 CFRP 光机基准等效材料；明确这些是
  待铺层、接头和安装试验校准的工程均匀化模型。
- `multi_agent.py` 支持任务级仿真后端覆盖；`engineering_simulation.py` 将外部求解器超时
  转换为可审计失败结果，避免工作流异常退出。
- 新增 `scripts/missions/generate_large_earth_observation_report.py`，输出中文 Markdown 和 Word 详细报告。
- `spacecraft_cad.py` 改为由载荷 `aperture_mm` 驱动光学遮光筒包络，并增加口径几何门禁；
  本轮 CAD 以 `462 mm` 外包络覆盖 `450 mm` 有效口径。
- `rag/web_search.py` 清理联网搜索返回的 Unicode 替换符；新增
  `scripts/maintenance/sanitize_web_evidence.py` 修复已有原始证据文件。

### 阶段结果

- 总质量 `344.822 kg`，主舱体 `1150 x 950 x 1350 mm`，28 实体 STEP 可正常导入。
- 载荷达到 `1.0 m` GSD、`8.192 km` 幅宽、`112.865` SNR，压缩数据率
  `434.959 Mbps`；质量 `72.723 kg`、功率 `404.390 W`。
- 解析混合材料一阶模态 `44.594 Hz`；CalculiX 质量等效连接主舱一阶模态
  `34.937 Hz`。该结果不包含装配接触、紧固件、铰链、预紧和接头刚度，不能作为飞行鉴定值。
- 展开 STEP 包围盒约 `33178 x 1007 x 2474 mm`；超长跨度来自 `16 m2` 总有效太阳翼面积
  与当前双侧窄翼构型，后续需优化多折叠板和发射收拢构型。

### 验证

- 对地观测、工程仿真、热、姿态动力学、物理约束和最终发布状态全部为 `pass`。
- Gmsh 完整装配可网格化：28 体、13,740 节点、35,731 四面体。
- CalculiX 等效主舱：10,693 节点、54,808 四面体，质量残差为 0。
- `tests/test_observation_performance.py`、`tests/test_engineering_simulation.py`、
  `tests/test_detailed_cad.py` 和 `scripts/validation/check_text_encoding.py` 全部通过。
## 2026-07-25: Physically closed high-gain telecom antenna

### Changed

- Added `TelecomAntennaAgent` and `telecom_antenna.py` to derive parabolic-reflector aperture, gain, beamwidth, pointing allowance, focal geometry, assembly mass, and stowed protrusion before CAD release.
- Added a 280 mm Ka-band reflector, feed horn, three supports, two-axis gimbal envelopes, mounting bracket, and material-specific assignments to deployed and stowed CAD.
- Added CAD gates for aperture, depth, focal distance, mounting-face fit, launch protrusion, patch/payload/solar-root clearance, required components, materials, and geometry-state identity.
- Regenerated the large Earth-observation formal task under workflow `0.34.0` and preserved the prior `0.33.0` delivery.

### Validation

- Formal physics, CAD, and final verification gates pass.
- The 26 GHz antenna closes at 280 mm selected aperture, 35.431 dBi achieved gain, 3.369 kg estimated assembly mass, and 142 mm stowed protrusion.
## 2026-07-26: Rate-driven antenna and physical link closure

### Changed

- Added a physical `rate_eb_n0_g_over_t` link model with information rate, receiver noise temperature or G/T, free-space loss, atmospheric and polarization loss, implementation loss, required Eb/N0, and explicit design margin.
- Coupled worst-case antenna pointing loss and effective gain into the telecom link state instead of using the nominal boresight gain directly.
- Changed high-gain antenna sizing to derive minimum effective gain from the mission data-rate contract when complete physical-link inputs are available; legacy missions retain the declared-gain fallback.
- Regenerated the formal large Earth-observation task under workflow `0.35.0` and preserved the 280 mm v0.34 antenna as a historical baseline.

### Validation

- The formal 1200 Mbps Ka-band link derives `25.357 dBi` minimum effective spacecraft gain and selects a `100 mm` reflector.
- Achieved Eb/N0 is `12.101 dB`; link margin is `4.101 dB` against a `3.0 dB` requirement; maximum supported rate is `1546.408 Mbps`.
- Formal CAD, physics, and final verification gates pass.
## 2026-07-26: Structural strength, buckling, and numerical-correlation gates

### Changed

- Expanded the material model from one generic allowable to separate yield, ultimate, compression, shear and Poisson properties with retained evidence maturity and joint/detail knockdowns.
- Replaced single-axis equivalent stress screening with independent lateral-X and lateral-Y launch cases, von Mises and shear stress, static displacement, local sandwich-panel buckling, global column buckling, and orthogonal first-mode calculations.
- Added coarse/refined CalculiX runs with mode, displacement and stress mesh-convergence gates.
- Added analytical-to-FEM first-mode correlation as a formal release gate and regenerated the large Earth-observation task under workflow `0.36.0`.

### Validation

- Formal yield, ultimate, shear, local buckling and global buckling safety factors are `3.238`, `4.269`, `3.845`, `2.329` and `216.596`.
- Refined CalculiX first mode is `39.384 Hz`; mesh mode difference is `0.374%`; analytical-FEM difference is `29.169%` against a `30%` limit.
- Formal CAD, engineering simulation, physics and final verification gates pass.

## 2026-07-27: Connected sandwich-shell structural FEM

### Changed

- Added a connected CalculiX `S4` bus model with four internal decks and four-point distributed subsystem mounting masses.
- Separated load-bearing facesheet thickness from full sandwich structural depth; equivalent density now preserves the allocated panel mass without discarding sandwich bending stiffness.
- Added exact FEM mass reconciliation, first-six-mode extraction, minimum-mode release gating, and analytical correlation against the closest identified global shell mode.
- Retained the refined equivalent-solid model as an independent mesh-convergence cross-check rather than a local-strength authority.
- Regenerated the formal large Earth-observation task under workflow `0.37.0`.

### Validation

- Formal connected-shell FEM contains `1,040` nodes, `718` bus-shell elements, `396` deck-shell elements, and `32` distributed mass elements.
- First mode is `29.767 Hz`; the fifth global-correlated mode is `46.639 Hz` versus `50.871 Hz` analytically, a `9.074%` difference.
- Maximum shell displacement is `5.863 mm`, maximum von Mises stress is `4.622 MPa`, yield safety factor is `8.567`, and mass residual is zero.
- Formal engineering simulation, physics, CAD, and final publication gates pass.

## 2026-07-28: Post-convergence file cleanup

### Changed

- Replaced the root and project README files with current UTF-8-safe project status, runtime, architecture, knowledge-base, validation, and change-control guidance.
- Added `doc/framework/project_file_cleanup.md` to preserve cleanup decisions and future archive rules.
- Removed temporary LibreOffice/render caches, empty root `.agents` and `.git` directories, and generated Python bytecode caches.

### Verified

- Compared all 37 manifest-registered source documents in `doc/raw`, `doc/production_raw`, and `doc/case_quarantine` by SHA-256; no byte-identical duplicates exist.
- Confirmed that keyword, constraint-card, and vector indexes serve distinct retrieval roles and must remain.
- Preserved all source evidence, mission baselines, historical deliveries, frozen interfaces, and convergence-release artifacts.

## 2026-07-28: Safe task-artifact cleanup

### Removed

- Removed the empty `tasks/generated` directory.
- Removed 1,309 unreferenced intermediate files from `tasks/large_earth_observation_stage_test/outputs/qa`, releasing `74.1 MB`.

### Preserved

- Preserved current mission states, reports, CAD, simulation outputs, all historical versioned deliverables, knowledge artifacts, and the convergence release package.
- Deferred historical-delivery archiving to a separate checksum-preserving operation.

## 2026-07-28: Historical Earth-observation delivery archive

### Archived

- Consolidated the ten large Earth-observation delivery directories from `v0.33.0` through `v0.42.0` into one ZIP with a per-file JSON manifest and archive checksum.
- Verified all 266 files by independent extraction: zero missing, zero extra, and zero SHA-256 mismatches.
- Recorded ZIP SHA-256 `99b132e43960a83bd8dc29e4e658ede07608cdd603fd4e6574bafab34f5c5b6b`.

### Storage

- Reduced the historical delivery set from `65.43 MB` to a `24.76 MB` archive, saving approximately `40.67 MB`.
- Preserved `v0.43.0_2026-07-28`, current workflow outputs, and the convergence release in place.

## 2026-07-28: v0.47 code-layout refactor preparation

### Added

- Added `doc/framework/code_refactor_v0.47_plan.md` with the responsibility map, migration sequence, freeze transition, and acceptance criteria.
- Added the `spacecraft_design` package with `workflow`, `agents`, `gates`, `integration`, `engineering`, `missions`, and `validation` namespaces.
- Added `spacecraft_design/paths.py` as the centralized project, configuration, document, task, script, test, and RAG path registry.
- Created a credential-free pre-refactor source snapshot outside the project tree with SHA-256 `c1aaa752dacce0ab0ff84d84bf40b4094665a520bc6658b5919c2fbee308f4fc`.

### Boundary

- No implementation module, configuration contract, test, task artifact, or frozen interface has been moved in this preparation step.

## 2026-07-28: v0.47 categorized implementation and logical freeze interfaces

### Refactored

- Migrated 60 root implementation modules into seven responsibility packages under `spacecraft_design`.
- Categorized 21 executable scripts under mission, validation, release, and maintenance namespaces.
- Rewrote source, script, test, mock-target, resource, and state-path references for the package layout.
- Retained only `main.py` as the root Python command entry.

### Governance

- Upgraded freeze contract from physical-path identity `1.0` to logical-interface identity `1.1`.
- Added relocation-aware baseline matching, legacy-path compatibility, and atomic batch approvals.
- Recorded 15 exact interface transitions in `PF-2026-002-v047-code-layout.yaml`.
- Created the independent `convergence_release_v0.47.0` package through explicit rebaseline; the v0.46 package remains historical.

### Validation

- Passed 53/53 migration-mode behavioral checks and 55/55 strict quick regressions in `111.7 s`.
- Passed the workflow `0.47.0` three-family matrix, 46 release checks, eight final acceptance checks, and UTF-8 validation.
- Confirmed 22 logical frozen interfaces with zero drift after rebaseline.

## 2026-07-30: Large Earth-observation CAD demonstration derivative

### Added

- Added `scripts/visualization/render_large_eo_demo.py` to generate six 1920 x 1080 presentation renders, a contact sheet, two colored STEP assemblies, a usage README, and a SHA-256 manifest from the frozen large Earth-observation CAD.
- Added explicit semantic mapping for the 97-solid deployed STEP and 99-solid stowed STEP; the stowed model has one folded-hinge solid per stacked panel and therefore contains two more solids than the deployed component list.
- Added subsystem and material-aware colors plus procedural solar-cell and busbar lines for demonstration readability.

### Boundary

- The source engineering STEP files, design state, physical sizing, materials, analyses, and gates remain unchanged.
- The generated colors, texture-like line overlays, lighting, shell transparency, and camera framing are non-authoritative presentation metadata.
- This work is post-tag task-specific visualization; the `v0.49.0` tag remains fixed at commit `42b70d2dd3244a9e5b145ddd8a706cbdd509a0f3`.

## 2026-07-30: Final project handover closure

### Added

- Added `doc/framework/project_development_summary_v0.49.0.md` as the concise architecture, demonstrated-scope, authority-boundary, and inheritance summary.
- Added `doc/framework/final_handover_checklist_v0.49.0.md` as the operator-facing baseline, package, startup, evidence, and change-control checklist.
- Added the presentation-only visualization category to the project structure and onboarding reading order.

### Validated

- Passed the complete final acceptance: 66/66 regressions, 10/10 project checks, 55/55 convergence-release checks, 3/3 self-review coverage, 10/10 offline handover checks, UTF-8, and 22 frozen interfaces with zero drift.
- Rebuilt both v0.49.0 distribution profiles and verified ZIP CRC, exact member sets, per-file SHA-256, archive SHA-256, forbidden-path exclusion, and placeholder-only provider templates.
- Extracted the final core archive into an isolated directory; offline acceptance passed, initialization created only `.env`, and a provider-cleared cold validation correctly returned `configuration_required` without exposing secrets.

### Versioning

- The immutable engineering baseline remains `v0.49.0` at `42b70d2dd3244a9e5b145ddd8a706cbdd509a0f3`.
- The additive documentation and presentation handover commit uses the descriptive tag `v0.49.0-project-handover` and does not rebaseline frozen engineering interfaces.
