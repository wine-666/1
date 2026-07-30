# Cross-Family End-to-End Release Matrix

- Generated at: `2026-07-30T01:34:51.078602+00:00`
- Workflow version: `0.49.0`
- Execution mode: `refresh_stale`
- Overall status: `pass`

| Mission | Family | Body | Platform Class | Status | PDR | CDR | Open Items |
|---|---|---|---|---|---|---|---:|
| large_earth_observation | earth_observation | earth | hundred_kg_high_resolution_eo_platform | `pass` | `pass_with_gaps` | `blocked` | 1 |
| lunar_12u_observation | planetary_observation | moon | constrained_12u_lunar_observer | `pass` | `pass_with_gaps` | `blocked` | 0 |
| leo_communications | leo_communications | earth | unconstrained_volume_smallsat | `pass` | `pass_with_gaps` | `blocked` | 4 |

## Cross-Mission Isolation
- unique_scenario_ids: `pass`
- unique_output_roots: `pass`
- unique_state_paths: `pass`
- distinct_platform_classes: `pass`

## Failures
- none

## Interpretation
- `pass_with_gaps` supports PDR workflow use but does not imply CDR or manufacturing release.
- Mission-specific parameters and outputs remain isolated even when common Agents are shared.
- A failure in any mission or isolation check blocks the cross-family release matrix.
