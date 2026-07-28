# Capability Composition and Dynamic Agent Routing

The workflow resolves a mission into a set of capabilities rather than treating
the mission family as a complete spacecraft template.

Configuration lives in `configs/mission_families.yaml`:

- `mission_families` defines baseline capabilities and environment selection.
- `capability_definitions` declares participating Agents, the primary payload
  performance model, attitude targets, and shared resource domains.
- `common_agents` contains only system-level Agents that always participate.

A mission can add capabilities with:

```yaml
scenario:
  requested_capabilities: [communications_relay]
  capability_mode: extend
```

Use `capability_mode: replace` only for controlled architecture experiments.
The resulting route includes an auditable execution plan with Agent activation
reasons, input state keys, and output state keys. Inactive workflow steps emit a
`not_applicable` state instead of silently disappearing.

## Resource arbitration

Capabilities with incompatible attitude targets are scheduled in separate time
slots unless the user explicitly requests simultaneous operation. Explicit
simultaneous groups are rejected when their attitude targets conflict.

Optional quantitative envelopes can be supplied for early power, thermal, or
data screening:

```yaml
scenario:
  simultaneous_capability_groups:
    - [optical_observation, communications_relay]
  shared_resource_limits:
    power_w: 500
  capability_resource_demands:
    optical_observation: {power_w: 220}
    communications_relay: {power_w: 180}
```

The arbitration result is an early release gate. Detailed time-domain power,
thermal, storage, and pointing closure remains the responsibility of the
specialist engineering models.

## Current boundary

Multiple mission capabilities are supported, including observation plus a
communications relay. Multiple primary payload performance models are also
supported when each model has an explicit namespace under `budgets.payloads`:

```yaml
budgets:
  payloads:
    optical_imaging: {}
    scalable_multibeam_communications: {}
  payload_portfolio: {}
```

`PayloadPortfolioEvaluator` evaluates every active payload independently and
aggregates payload mass, power, heat, generated data rate, telecom configuration,
radiator area, and solar-array demand. `budgets.payload` remains the editable
compatibility interface for the primary payload, so existing single-payload
missions retain their previous behavior.

The router rejects a multi-primary-payload mission if any required namespace is
missing. Multi-payload missions also require explicit `budgets.payload_interfaces`
definitions. The interface closure derives mounting-area availability from the
sized bus, evaluates a point-stiffness mount frequency, sizes power conductors and
their losses, checks raw-data channel allocation and EMC margin, and rejects
required simultaneous groups that are not compatible. Interface mass, electrical
loss, and heat feed back into the payload portfolio.

The resulting interface evidence is concept/preliminary engineering evidence, not
a qualification model. Connector pin assignment, harness bend radius and routing,
conducted/radiated EMC analysis, detailed bracket finite elements, fastener preload,
and test-correlated transfer functions remain release-level work.

## Payload operations matrix

For a multi-primary-payload mission, `operations.payload_mode_matrix` maps each
performance model to a distinct operations mode. `PayloadModeMatrixEvaluator`
replaces compiler placeholders with resolved payload power, heat, compressed and
raw data rates, attitude targets, and stability gates. The opportunity scheduler,
attitude dynamics, transient thermal model, and energy/data timeline then consume
the same resolved mode metadata.

Simultaneous groups are opt-in. A group is rejected unless every payload interface
allows simultaneous operation and the group has either one common attitude target
or an explicit shared target. Independent modes remain time-separated by the
locked opportunity scheduler.
