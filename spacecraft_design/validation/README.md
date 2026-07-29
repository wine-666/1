# Validation Package

This package contains reusable validation support that can be imported by production and test tooling.

## Current Responsibility

`architecture_dependencies.py` enforces one-way package boundaries:

- production does not import `scripts`, `tasks`, or `tests`;
- engineering does not import mission composition;
- reusable code does not import task-specific implementations; and
- migrated code does not return to legacy flat-root imports.

Executable validation orchestration belongs under `scripts/validation`, while deterministic regression programs belong under `tests`.

`sandbox_delivery.py` implements the offline new-user handover gate. It validates template safety, provider substitution surfaces, cold-start idempotency, operator files, request contracts, and active release checksums without reading credentials or using the network.
