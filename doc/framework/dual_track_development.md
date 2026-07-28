# Dual-Track Autonomous Spacecraft Design Development

## Development Tracks
1. **Reusable workflow track** maintains mission contracts, capability routing, multi-Agent state exchange, conservation gates, verification, evidence policy, and report publication without embedding task constants.
2. **Engineering mission track** uses the large Earth-observation, lunar 12U, and LEO communications missions to expose repeatable model, evidence, interface, and release gaps.

## Bidirectional Feedback
- The reusable track supplies consistent inputs, negotiation state, physical vetoes, traceability, and release gates.
- Engineering missions supply reproducible failures, parameterized model candidates, coupled data, and verification evidence.
- Only reusable methods may be promoted; task dimensions, products, and results remain isolated in task profiles and outputs.

## Capability Promotion Gate
- The source module exists and declares parameterized inputs.
- Physical gates and explicit non-applicable behavior are documented.
- At least two mission families provide reference profiles, and every profile exists.
- The Agent is registered and integrated into the workflow.
- Common source contains no forbidden task directory or task identifier.

Policy version: `1.1`. Overall status: `pass`.

| Capability | Status | Module | Agent | Reference Missions |
|---|---|---|---|---:|
| `propulsion_architecture` | `pass` | `propulsion_architecture.py` | `propulsion_architecture` | 3 |
| `solar_array_architecture` | `pass` | `solar_array_architecture.py` | `solar_array_architecture` | 3 |
| `telecom_antenna` | `pass` | `telecom_antenna.py` | `telecom_antenna` | 3 |
| `ground_segment_evidence` | `pass` | `telecom_antenna_deployment.py` | `ground_segment_evidence` | 3 |
| `telecom_antenna_deployment` | `pass` | `telecom_antenna_deployment.py` | `telecom_antenna_deployment` | 3 |
| `engineering_simulation` | `pass` | `engineering_simulation.py` | `engineering_simulation` | 3 |
| `system_robustness` | `pass` | `physics_constraints.py` | `system_robustness` | 3 |

## Long-Term Isolation Baseline
- **Large Earth observation:** validates a hundred-kilogram-class platform, optical payload, high-rate data, power, propulsion, antenna, deployment, and structural coupling.
- **Lunar 12U:** validates a small platform, lunar central body, deep-space communication, and compact geometry without large-platform parameter leakage.
- **LEO communications:** validates communications-led capability composition without forcing optical-observation or lunar mission behavior.

## Current Baseline
- Reusable workflow version: `0.46.0`.
- Freeze contract: `1.0`; convergence release package: `convergence_release_v0.46.0`.
- Core workflow closure: `1.0` for large Earth observation, lunar 12U observation, and LEO communications.
- Cross-family release matrix: `pass`; all mission identities, output roots, state paths, and platform classes are isolated.
- Formal Earth-observation release: `pass_with_gaps` for PDR support; CDR remains blocked.
- Lunar 12U release: `pass_with_gaps` for PDR support; CDR remains blocked.
- LEO communications release: `pass_with_gaps` for PDR support; CDR remains blocked.
- CAD maturity: interface-aware detailed envelope, not manufacturing release.
- Ground segment and reflector deployment support PDR analytical screening but retain explicit CDR blockers.

## Remaining Convergence Work
1. Promote verified supplier parameters through the evidence gate or retain explicit CDR blockers.
2. Close or formally defer manufacturing CAD, contact FEM, tolerance, routing, and maintainability scope.
3. Process future changes as controlled post-freeze increments with regenerated hashes and regressions.

## Planned Final Cycles
- **Cycle 1:** capability-promotion expansion and documentation reconstruction.
- **Cycle 2:** complete three-family workflow regression and defect closure. `complete`
- **Cycle 3:** release freeze, reproducibility audit, and convergence package. `complete`
- **Buffer cycle:** used only if cross-family regression reveals a material defect.
