# Engineering Package

This package contains mission-independent spacecraft equations, sizing models, simulations, and CAD assembly logic.

## Domains

- Orbit, celestial environment, scheduling, and long-horizon operations.
- Payload performance, telecom capacity, power, thermal, and attitude dynamics.
- Propulsion architecture, nozzle geometry, and transient operation.
- Physical sizing, platform resizing, materials, structure, and FEM correlation.
- Solar-array architecture and deployment.
- Antenna sizing and deployment.
- Internal layout, routed CAD geometry, validation, and STEP publication.

## Boundaries

- Engineering modules never import mission composition or task artifacts.
- Equations accept explicit mission parameters and return auditable intermediate values.
- Missing evidence or unavailable solvers must remain visible in maturity and release status.
- Optimization cannot violate conservation laws, material behavior, clearance, strength, modal, energy, or uncertainty gates.
