# Post-Freeze Change Audit

- Status: `pass`
- Policy version: `1.1`
- Frozen files: `22`
- Drift count: `0`
- Approved drift count: `0`

| Interface | Baseline Path | Current Path | Status | Change Request |
|---|---|---|---|---|
| `workflow_contract` | `configs/workflow.yaml` | `configs/workflow.yaml` | `unchanged` | `None` |
| `agent_contract` | `configs/agents.yaml` | `configs/agents.yaml` | `unchanged` | `None` |
| `subsystem_interface_contract` | `configs/interfaces.yaml` | `configs/interfaces.yaml` | `unchanged` | `None` |
| `physical_constraint_contract` | `configs/constraints.yaml` | `configs/constraints.yaml` | `unchanged` | `None` |
| `verification_rule_contract` | `configs/verification_rules.yaml` | `configs/verification_rules.yaml` | `unchanged` | `None` |
| `mission_family_contract` | `configs/mission_families.yaml` | `configs/mission_families.yaml` | `unchanged` | `None` |
| `capability_promotion_contract` | `configs/capability_promotion.yaml` | `configs/capability_promotion.yaml` | `unchanged` | `None` |
| `simulation_backend_contract` | `configs/simulation.yaml` | `configs/simulation.yaml` | `unchanged` | `None` |
| `material_property_contract` | `configs/materials.yaml` | `configs/materials.yaml` | `unchanged` | `None` |
| `mission_profile_interface` | `spacecraft_design/missions/mission_profiles.py` | `spacecraft_design/missions/mission_profiles.py` | `unchanged` | `None` |
| `mission_routing_interface` | `spacecraft_design/missions/mission_routing.py` | `spacecraft_design/missions/mission_routing.py` | `unchanged` | `None` |
| `multi_agent_workflow_interface` | `spacecraft_design/agents/multi_agent.py` | `spacecraft_design/agents/multi_agent.py` | `unchanged` | `None` |
| `requirements_compiler_interface` | `spacecraft_design/workflow/requirements_engine.py` | `spacecraft_design/workflow/requirements_engine.py` | `unchanged` | `None` |
| `physics_gate_interface` | `spacecraft_design/gates/physics_constraints.py` | `spacecraft_design/gates/physics_constraints.py` | `unchanged` | `None` |
| `engineering_simulation_interface` | `spacecraft_design/engineering/engineering_simulation.py` | `spacecraft_design/engineering/engineering_simulation.py` | `unchanged` | `None` |
| `spacecraft_cad_interface` | `spacecraft_design/engineering/spacecraft_cad.py` | `spacecraft_design/engineering/spacecraft_cad.py` | `unchanged` | `None` |
| `cross_family_release_command` | `scripts/release/run_cross_family_release_matrix.py` | `scripts/release/run_cross_family_release_matrix.py` | `unchanged` | `None` |
| `convergence_release_command` | `scripts/release/generate_convergence_release.py` | `scripts/release/generate_convergence_release.py` | `unchanged` | `None` |
| `post_freeze_audit_command` | `scripts/release/audit_post_freeze_changes.py` | `scripts/release/audit_post_freeze_changes.py` | `unchanged` | `None` |
| `task_closure_plan_command` | `scripts/release/generate_task_capability_closure_plan.py` | `scripts/release/generate_task_capability_closure_plan.py` | `unchanged` | `None` |
| `project_acceptance_command` | `scripts/validation/run_project_final_acceptance.py` | `scripts/validation/run_project_final_acceptance.py` | `unchanged` | `None` |
| `regression_runner_command` | `scripts/validation/run_tests.py` | `scripts/validation/run_tests.py` | `unchanged` | `None` |

Logical interface identifiers remain stable when implementation paths move. Any content drift or relocation blocks release until an approved change request contains exact old/new paths and hashes, rationale, affected missions, and all required validation evidence. Approval documents drift; it does not silently rewrite the immutable baseline.
