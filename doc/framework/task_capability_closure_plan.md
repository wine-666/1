# Task Capability and Evidence Closure Plan

- Status: `pass`
- Project workflow scope: `converged_pdr_support_with_explicit_cdr_boundaries`
- Total external/release-level actions: `18`

The reusable autonomous workflow and PDR-support path are converged. The actions below define evidence needed to deepen individual missions without allowing AI-generated text to impersonate supplier, regulatory, manufacturing, qualification, or test authority.

## large_earth_observation

- Workflow: `pass`
- PDR support: `pass_with_gaps`
- CDR readiness: `blocked`
- Closure actions: `10`

| Priority | Category | Required Closure | Responsible Role |
|---|---|---|---|
| `high` | `detailed_engineering` | Replace subsystem envelopes with fasteners, contacts, routing, tolerances, and maintainable assembly interfaces. | `mechanical_and_integration_team` |
| `high` | `engineering_evidence` | onboard_computer candidate lacks verified attributes: assembly_mass_kg, data_interfaces, envelope_mm, operating_temperature_c, power_w, radiation_rating | `responsible_subsystem_specialist` |
| `high` | `qualification_evidence` | solar_array_deployment_mechanism candidate lacks verified attributes: envelope_mm, hinge_torque_nm, hold_down_load_n, mass_kg, operating_temperature_c, qualified_cycles, release_shock | `supplier_and_test_team` |
| `high` | `supplier_evidence` | optical_payload candidate lacks verified attributes: aperture_mm, envelope_mm, first_mode_hz, mass_kg, mounting_footprint_mm, mounting_interface, operating_temperature_c, power_w, service_keepout_mm, thermal_contact_area_mm2 | `procurement_and_subsystem_specialist` |
| `high` | `engineering_evidence` | green_monopropellant_thruster candidate lacks verified attributes: envelope_mm, feed_pressure_mpa, mass_flow_kg_s, mounting_footprint_mm, nominal_thrust_n, service_keepout_mm, specific_impulse_s, thermal_contact_area_mm2, thermal_interface, thruster_mass_kg | `responsible_subsystem_specialist` |
| `high` | `engineering_evidence` | battery_module candidate lacks verified attributes: continuous_power_w, cycle_life, envelope_mm, mass_kg, mounting_footprint_mm, nominal_voltage_v, operating_temperature_c, service_keepout_mm, thermal_contact_area_mm2, usable_energy_wh | `responsible_subsystem_specialist` |
| `medium` | `engineering_evidence` | {"actual": "pdr_analytical_deployment_screening", "blocker_id": "antenna_deployment_not_cdr_verified"} | `responsible_subsystem_specialist` |
| `medium` | `model_correlation` | {"blocker_id": "evidence_not_cdr_closed", "statuses": {"parameter_promotion": "pass_with_gaps", "system_robustness": "pass_with_gaps"}} | `analysis_and_test_team` |
| `medium` | `mission_analysis` | {"actual": "blocked", "blocker_id": "ground_segment_not_cdr_verified", "open_items": ["site_specific_rain_statistics", "selected_terminal_verified_gain_or_g_over_t", "network_availability_analysis"]} | `communications_and_operations_team` |
| `medium` | `qualification_evidence` | {"actual": "interface_aware_detailed_envelope", "blocker_id": "structure_not_cdr_maturity", "required": ["cdr_detailed_design", "manufacturing_release", "qualification_correlated"]} | `supplier_and_test_team` |
## lunar_12u_observation

- Workflow: `pass`
- PDR support: `pass_with_gaps`
- CDR readiness: `blocked`
- Closure actions: `2`

| Priority | Category | Required Closure | Responsible Role |
|---|---|---|---|
| `medium` | `model_correlation` | {"blocker_id": "evidence_not_cdr_closed", "statuses": {"system_robustness": "pass_with_gaps"}} | `analysis_and_test_team` |
| `medium` | `qualification_evidence` | {"actual": "interface_aware_detailed_envelope", "blocker_id": "structure_not_cdr_maturity", "required": ["cdr_detailed_design", "manufacturing_release", "qualification_correlated"]} | `supplier_and_test_team` |
## leo_communications

- Workflow: `pass`
- PDR support: `pass_with_gaps`
- CDR readiness: `blocked`
- Closure actions: `6`

| Priority | Category | Required Closure | Responsible Role |
|---|---|---|---|
| `high` | `supplier_evidence` | Broadband phased-array or SDR payload has no verified ready-to-integrate product selection. | `procurement_and_subsystem_specialist` |
| `high` | `supplier_evidence` | Space-qualified GNSS receiver selection remains open. | `procurement_and_subsystem_specialist` |
| `high` | `regulatory_evidence` | Constellation coverage, handover, spectrum licensing, gateway network, and interference coordination are not modeled. | `mission_owner_and_regulatory_specialist` |
| `high` | `qualification_evidence` | Vendor datasheets and environmental qualification evidence are required before final selection. | `supplier_and_test_team` |
| `medium` | `model_correlation` | {"blocker_id": "evidence_not_cdr_closed", "statuses": {"system_robustness": "pass_with_gaps"}} | `analysis_and_test_team` |
| `medium` | `qualification_evidence` | {"actual": "interface_aware_detailed_envelope", "blocker_id": "structure_not_cdr_maturity", "required": ["cdr_detailed_design", "manufacturing_release", "qualification_correlated"]} | `supplier_and_test_team` |

