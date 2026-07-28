import copy
import math
from typing import Any

from spacecraft_design.engineering.observation_performance import ObservationPerformanceEvaluator
from spacecraft_design.engineering.physical_sizing import MassVolumeSizingEvaluator, bus_dimensions_mm


class CrossDomainCouplingEvaluator:
    def synchronize(self, mission_config: dict[str, Any]) -> dict[str, Any]:
        observation = ObservationPerformanceEvaluator().synchronize(mission_config)
        synchronized = copy.deepcopy(observation["selected_config"])
        telecom = synchronized["budgets"]["telecom"]
        power = synchronized["budgets"]["power"]
        propulsion = synchronized["budgets"]["propulsion"]
        mass = synchronized["budgets"]["mass"]

        efficiency = float(telecom.get("power_amplifier_efficiency", 0.45))
        electronics_power = float(telecom.get("electronics_power_w", 3.0))
        transmit_power = float(telecom["transmit_power_w"])
        telecom_bus_power = transmit_power / efficiency + electronics_power
        telecom_waste_heat = telecom_bus_power - transmit_power

        propulsion_hardware_mass = float(
            propulsion.get("tank_thruster_hardware_mass_kg", 0.9)
        )
        propulsion_subsystem_mass = (
            propulsion_hardware_mass + float(propulsion["propellant_mass_kg"])
        )

        power["telecom_power_w"] = round(telecom_bus_power, 6)
        propulsion_power_w = float(propulsion.get("operation_power_w", 0.0))
        power["propulsion_power_w"] = round(propulsion_power_w, 6)
        mass["subsystems_kg"]["propulsion"] = round(
            propulsion_subsystem_mass, 6
        )
        propulsion["dry_mass_kg"] = round(
            sum(float(value) for value in mass["subsystems_kg"].values())
            - float(propulsion["propellant_mass_kg"]),
            6,
        )
        synchronized["budgets"]["thermal"]["telecom_waste_heat_w"] = round(
            telecom_waste_heat, 6
        )
        synchronized["budgets"]["thermal"]["propulsion_operation_heat_w"] = round(
            propulsion_power_w, 6
        )
        synchronized, physical_sizing = MassVolumeSizingEvaluator().synchronize(
            synchronized
        )
        mass = synchronized["budgets"]["mass"]
        propulsion = synchronized["budgets"]["propulsion"]
        propulsion_hardware_mass = float(
            propulsion.get("tank_thruster_hardware_mass_kg", 0.9)
        )
        propulsion_subsystem_mass = (
            propulsion_hardware_mass + float(propulsion["propellant_mass_kg"])
        )

        geometry = self._geometry(
            synchronized,
            mass["subsystems_kg"],
        )
        hot_internal_power = float(
            synchronized["budgets"]["thermal"]["hot_case_internal_power_w"]
        )

        return {
            "agent": "CrossDomainCouplingAgent",
            "status": "pass",
            "selected_config": synchronized,
            "telecom_power": {
                "rf_output_power_w": round(transmit_power, 6),
                "power_amplifier_efficiency": efficiency,
                "electronics_power_w": electronics_power,
                "required_bus_power_w": round(telecom_bus_power, 6),
                "waste_heat_w": round(telecom_waste_heat, 6),
                "hot_case_internal_power_fraction": round(
                    telecom_waste_heat / max(hot_internal_power, 1e-12), 6
                ),
            },
            "propulsion_mass": {
                "hardware_mass_kg": propulsion_hardware_mass,
                "propellant_mass_kg": float(propulsion["propellant_mass_kg"]),
                "required_subsystem_mass_kg": round(propulsion_subsystem_mass, 6),
            },
            "propulsion_power": {
                "operation_power_w": round(propulsion_power_w, 6),
                "waste_heat_w": round(propulsion_power_w, 6),
            },
            "physical_sizing": physical_sizing,
            "geometry_dynamics": geometry,
            "observation_performance": {
                key: value for key, value in observation.items()
                if key != "selected_config"
            },
            "interfaces_updated": [
                "telecom_to_power_electrical",
                "power_to_thermal",
                "propulsion_to_structure_mounting",
                "all_subsystems_to_structure",
                "structure_to_adcs_dynamics",
            ],
        }

    @staticmethod
    def _geometry(
        mission_config: dict[str, Any], subsystem_masses: dict[str, float]
    ) -> dict[str, Any]:
        width_mm, depth_mm, height_mm = bus_dimensions_mm(mission_config)
        locations_mm = {
            "payload": (0.0, 0.0, 0.34 * height_mm),
            "structure": (0.0, 0.0, 0.0),
            "power": (0.0, 0.0, -0.34 * height_mm),
            "adcs": (0.0, 0.0, -0.03 * height_mm),
            "telecom": (0.0, -0.42 * depth_mm, 0.0),
            "propulsion": (0.0, 0.0, -0.23 * height_mm),
            "cdh": (0.0, 0.0, -0.12 * height_mm),
            "thermal": (0.0, 0.0, 0.0),
        }
        total_mass = sum(float(value) for value in subsystem_masses.values())
        center = [
            sum(
                float(subsystem_masses[name]) * locations_mm[name][axis]
                for name in subsystem_masses
            )
            / total_mass
            for axis in range(3)
        ]
        inertia = [0.0, 0.0, 0.0]
        for name, mass in subsystem_masses.items():
            offsets_m = [
                (locations_mm[name][axis] - center[axis]) / 1000.0
                for axis in range(3)
            ]
            x_offset, y_offset, z_offset = offsets_m
            inertia[0] += float(mass) * (y_offset**2 + z_offset**2)
            inertia[1] += float(mass) * (x_offset**2 + z_offset**2)
            inertia[2] += float(mass) * (x_offset**2 + y_offset**2)
        center_norm = math.sqrt(sum(value * value for value in center))
        allowable_center_of_mass_offset_mm = max(40.0, 0.12 * height_mm)
        propulsion = mission_config["budgets"]["propulsion"]
        if propulsion.get("align_thrust_axis_to_center_of_mass", False):
            thrust_axis_location_mm = [center[0], center[1]]
        else:
            thrust_axis_location_mm = [
                float(propulsion.get("thrust_axis_x_mm", 0.0)),
                float(propulsion.get("thrust_axis_y_mm", 0.0)),
            ]
        thrust_axis_offset_mm = math.hypot(
            center[0] - thrust_axis_location_mm[0],
            center[1] - thrust_axis_location_mm[1],
        )
        return {
            "reference": "component-envelope point-mass model",
            "bus_dimensions_mm": [width_mm, depth_mm, height_mm],
            "center_of_mass_mm": [round(value, 6) for value in center],
            "center_of_mass_offset_mm": round(center_norm, 6),
            "allowable_center_of_mass_offset_mm": round(
                allowable_center_of_mass_offset_mm, 6
            ),
            "thrust_axis_location_mm": [
                round(value, 6) for value in thrust_axis_location_mm
            ],
            "thrust_axis_offset_mm": round(thrust_axis_offset_mm, 6),
            "principal_inertia_kg_m2": [round(value, 9) for value in inertia],
            "total_accounted_mass_kg": round(total_mass, 6),
            "component_locations_mm": {
                name: list(location) for name, location in locations_mm.items()
            },
        }
