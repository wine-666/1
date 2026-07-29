# Agents Package

This package implements specialist coordination over a shared, traceable spacecraft design state.

## Responsibilities

- Define stable Agent context and mission input contracts.
- Register specialist Agents and workflow dispatch.
- Negotiate cross-domain changes and resource conflicts.
- Coordinate recovery transactions and robustness feedback.
- Produce final verification, convergence, and report outputs.

## Module Layout

- `agent_context.py`: shared inputs, configuration helpers, and traceability.
- `workflow_agents.py`: reusable engineering and subsystem Agent adapters.
- `release_agents.py`: final verification, convergence, and document Agents.
- `design_review.py`: optional independent LLM review with deterministic evidence-path validation.
- `multi_agent.py`: stable orchestration facade and workflow runner.

Agents exchange explicit state and evidence. They must not bypass physics, uncertainty, evidence, or publication gates.
