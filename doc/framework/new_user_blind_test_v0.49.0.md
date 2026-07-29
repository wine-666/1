# New-User Blind Test v0.49.0

- Status: `operational_pass_semantic_gap`
- Test: clean core and knowledge distribution, unseen natural-language mission
- Request ID: `02a2fabccd36`
- LLM review requested: `false`
- External design evidence transmitted: `false`

## Mission

The unseen request asked for a 600 km polar-orbit spacecraft that receives AIS and ADS-B broadcasts for maritime and aviation traffic monitoring, performs onboard buffering, uses S-band TT&C and X-band mission downlink, and derives its mass and volume without an arbitrary CubeSat limit.

## What Passed

- The clean `v0.49.0` core and knowledge archives extracted and merged successfully.
- Offline sandbox acceptance passed `10/10`.
- Local provider readiness passed without exposing credentials.
- Windows UTF-8 BOM mission and decision files passed after the input-boundary correction.
- Guided design completed with status `accepted`.
- Report, design state, traceability, STEP CAD, trade decisions, run manifest, and guided receipt were generated.
- Physics, engineering simulation, final verification, and convergence gates passed for the generated internal model.

## What Failed Semantically

The requirements compiler routed the request to `earth_observation`, left the payload type unresolved, and substituted multispectral optical-imaging defaults. The resulting report and CAD are therefore not a valid AIS/ADS-B spacecraft design even though the internal deterministic model is self-consistent. The compiled profile also retained a legacy `unit_size: 6` field despite the explicit unbounded-platform request, although no active mass limit was applied.

## Engineering Decision

This blind test proves that a new operator can install, configure, and execute the full delivery workflow. It also proves that v0.49.0 is not yet semantically general for an unseen radio-frequency traffic-monitoring mission. The generated blind-test design must not be used as accepted engineering evidence.

The declared v0.49.0 scope remains valid for the three demonstrated mission families: large Earth observation, lunar 12U observation, and LEO communications. A future versioned increment should add an RF traffic-monitoring mission family with AIS/ADS-B receiver, antenna coverage, sensitivity, processing, storage, telecom, and operations models before repeating this test.

## Artifact Fingerprints

| Artifact | SHA-256 |
|---|---|
| Design state | `11a027751c6d36383f232cd07924169ccae365a2423c4a20745588edf5c6162d` |
| Detailed report | `eb341c09019aaa1a53d737b4607b57839a3bdf8bc2f4fa42cd115909f01dec3a` |
| STEP CAD | `3f60dac43a38b56b903b44aec58b3c67db2008b11376211541e3b6fdfc32e580` |
| Requirements traceability | `ff96d8b05d764d8d872ca93c3520c7111d1632e25ef4c3a4174dab92ed701d63` |
| Guided receipt | `0d3efc4756291e5e8543d9d6e594557799fcb5f5ade640b0a80821122e242fdb` |
