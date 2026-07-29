# Convergence Release Reproducibility Audit

- Status: `pass`
- Workflow version: `0.49.0`
- Freeze contract: `1.1`
- Python: `3.11.15`
- Platform: `Windows-10-10.0.26200-SP0`

## Release Checks
| Scope | Check | Status |
|---|---|---|
| release | `required_python` | `pass` |
| release | `release_matrix_status` | `pass` |
| release | `required_missions` | `pass` |
| release | `workflow_step_ids_unique` | `pass` |
| release | `workflow_dependencies_ordered` | `pass` |
| release | `workflow_agents_registered` | `pass` |
| large_earth_observation | `matrix_release_status` | `pass` |
| large_earth_observation | `state_exists` | `pass` |
| large_earth_observation | `report_exists` | `pass` |
| large_earth_observation | `cad_exists` | `pass` |
| large_earth_observation | `llm_self_evaluation_json_exists` | `pass` |
| large_earth_observation | `llm_self_evaluation_markdown_exists` | `pass` |
| large_earth_observation | `llm_self_evaluation_pdf_exists` | `pass` |
| large_earth_observation | `required_state_keys` | `pass` |
| large_earth_observation | `external_tool_fingerprint_recorded` | `pass` |
| lunar_12u_observation | `matrix_release_status` | `pass` |
| lunar_12u_observation | `state_exists` | `pass` |
| lunar_12u_observation | `report_exists` | `pass` |
| lunar_12u_observation | `cad_exists` | `pass` |
| lunar_12u_observation | `llm_self_evaluation_json_exists` | `pass` |
| lunar_12u_observation | `llm_self_evaluation_markdown_exists` | `pass` |
| lunar_12u_observation | `llm_self_evaluation_pdf_exists` | `pass` |
| lunar_12u_observation | `required_state_keys` | `pass` |
| lunar_12u_observation | `external_tool_fingerprint_recorded` | `pass` |
| leo_communications | `matrix_release_status` | `pass` |
| leo_communications | `state_exists` | `pass` |
| leo_communications | `report_exists` | `pass` |
| leo_communications | `cad_exists` | `pass` |
| leo_communications | `llm_self_evaluation_json_exists` | `pass` |
| leo_communications | `llm_self_evaluation_markdown_exists` | `pass` |
| leo_communications | `llm_self_evaluation_pdf_exists` | `pass` |
| leo_communications | `required_state_keys` | `pass` |
| leo_communications | `external_tool_fingerprint_recorded` | `pass` |
| release | `frozen_interface:workflow_contract` | `pass` |
| release | `frozen_interface:agent_contract` | `pass` |
| release | `frozen_interface:subsystem_interface_contract` | `pass` |
| release | `frozen_interface:physical_constraint_contract` | `pass` |
| release | `frozen_interface:verification_rule_contract` | `pass` |
| release | `frozen_interface:mission_family_contract` | `pass` |
| release | `frozen_interface:capability_promotion_contract` | `pass` |
| release | `frozen_interface:simulation_backend_contract` | `pass` |
| release | `frozen_interface:material_property_contract` | `pass` |
| release | `frozen_interface:mission_profile_interface` | `pass` |
| release | `frozen_interface:mission_routing_interface` | `pass` |
| release | `frozen_interface:multi_agent_workflow_interface` | `pass` |
| release | `frozen_interface:requirements_compiler_interface` | `pass` |
| release | `frozen_interface:physics_gate_interface` | `pass` |
| release | `frozen_interface:engineering_simulation_interface` | `pass` |
| release | `frozen_interface:spacecraft_cad_interface` | `pass` |
| release | `frozen_interface:cross_family_release_command` | `pass` |
| release | `frozen_interface:convergence_release_command` | `pass` |
| release | `frozen_interface:post_freeze_audit_command` | `pass` |
| release | `frozen_interface:task_closure_plan_command` | `pass` |
| release | `frozen_interface:project_acceptance_command` | `pass` |
| release | `frozen_interface:regression_runner_command` | `pass` |

## Mission Artifact Fingerprints
| Mission | State SHA-256 | Report SHA-256 | CAD SHA-256 | LLM Self-Evaluation PDF SHA-256 |
|---|---|---|---|---|
| large_earth_observation | `bb6b9f4f8ede4b9917174b2ec2d3c1fea3b3ebbc212a53bc9715a73688d09c42` | `9b0f8c806ac9ac48c4a63b4055ada01f01d07d469acd08af425ec0d81612ab05` | `bd4823a44d294f6f1042ecff22f8fd2cb34de563d3c4d42b638aa1cf1367f965` | `4f2721fbfce1bf0621a5d2a50ede5da2369becb3787828b9a2fde10f70ef3b5a` |
| lunar_12u_observation | `150baf8fe6cdc40b3892790017d74c1379a0bf8b8a2208d1ba1b0111c78ae936` | `39e7c415b8b34f78e9023bd219ff741230c50501ff121d6668196db240ec0342` | `e802e2903ab672bf8dc81e41962fa8751741dff88c4c941b192a834fdd175a27` | `6fdd674e174a10850f9bbc5d271742c4081d41d095d3191de50a6060db6af9a0` |
| leo_communications | `f9528f34ebd9b84986faf8242372794c97e4e911aeba991cfbf0d8a5170f9ac7` | `d7038711db3137715982f1da8d969c9d21f4dc9bc32ba68bcc9f9e543a9fb125` | `b93013fe825386f3d2bff55eb46ab643edb3b4276d17c598bef7e2c7e464b1de` | `e14a8f650cfc45ce1d3c9466ec57ebcda228d17910e693261c9a2a76c64137c0` |

## Release Meaning
This package freezes software interfaces, configuration semantics, mission artifact fingerprints, and external-tool provenance for reproducibility. It supports a converged PDR workflow baseline; it does not convert explicit CDR blockers into manufacturing or flight release evidence.
