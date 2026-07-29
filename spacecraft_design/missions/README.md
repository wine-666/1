# Missions Package

This package supplies mission-family composition without owning reusable subsystem equations.

## Responsibilities

- Resolve registered mission profiles and aliases.
- Validate mission-family profile structure.
- Export the compatibility interface for capability routing.

Mission profiles declare central body, platform class, payload intent, operating assumptions, and applicability. Generic engineering behavior belongs under `spacecraft_design/engineering`; generic capability selection belongs under `spacecraft_design/workflow`.

Adding a mission family requires registered configuration and cross-family regression evidence. It must not make unrelated mission capabilities mandatory.
