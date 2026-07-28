from typing import Any


class ArchitectureSpace:
    def __init__(self, config: dict[str, Any], interface_config: dict[str, Any]) -> None:
        self.required_subsystems = set(config["required_subsystems"])
        self.capabilities = {
            subsystem: set(payload["allowed"])
            for subsystem, payload in config["capabilities"].items()
        }
        self.required_interfaces = set(config["required_interfaces"])
        self.known_interfaces = {
            item["id"] for item in interface_config["interfaces"]
        }
        self.required_modes = set(config["required_modes"])
        self.allowed_transitions = {
            tuple(item) for item in config["allowed_mode_transitions"]
        }
        self.forbidden_terms = tuple(
            term.lower() for term in config.get("forbidden_terms", [])
        )

    def baseline(self, family: str | None = None) -> dict[str, Any]:
        communications = family == "leo_communications"
        return {
            "subsystems": {
                "payload": "broadband_sdr_telemetry_relay" if communications else "combined_multispectral_nir_imager",
                "structure": "modular_frame",
                "power": "deployed_sun_tracking_array",
                "adcs": "three_axis_reaction_wheel",
                "telecom": "ka_band_user_link_with_s_band_tt_and_c" if communications else "s_band_tt_and_c_x_band_downlink",
                "propulsion": "chemical_correction_and_maintenance",
                "cdh": "centralized_flight_computer",
                "thermal": "passive_with_heaters_and_dedicated_radiator",
            },
            "interfaces": sorted(self.required_interfaces),
            "modes": sorted(self.required_modes),
            "mode_transitions": [list(item) for item in sorted(self.allowed_transitions)],
        }

    def describe(self) -> dict[str, Any]:
        return {
            "required_subsystems": sorted(self.required_subsystems),
            "allowed_capabilities": {
                key: sorted(value) for key, value in self.capabilities.items()
            },
            "required_interfaces": sorted(self.required_interfaces),
            "required_modes": sorted(self.required_modes),
            "allowed_mode_transitions": [
                list(item) for item in sorted(self.allowed_transitions)
            ],
        }

    def validate(self, architecture: Any) -> dict[str, Any]:
        errors = []
        if not isinstance(architecture, dict):
            return {"status": "rejected", "errors": ["architecture_must_be_object"]}
        if self._contains_forbidden_key(architecture):
            errors.append("forbidden_model_or_vendor_field")
        subsystems = architecture.get("subsystems")
        if not isinstance(subsystems, dict):
            errors.append("subsystems_must_be_object")
        else:
            actual_subsystems = set(subsystems)
            if actual_subsystems != self.required_subsystems:
                errors.append("subsystem_set_mismatch")
            for subsystem, capability in subsystems.items():
                if capability not in self.capabilities.get(subsystem, set()):
                    errors.append(f"capability_not_allowed:{subsystem}:{capability}")

        interfaces = architecture.get("interfaces")
        if not isinstance(interfaces, list):
            errors.append("interfaces_must_be_list")
        else:
            interface_set = set(interfaces)
            if not self.required_interfaces.issubset(interface_set):
                errors.append("required_interfaces_missing")
            if not interface_set.issubset(self.known_interfaces):
                errors.append("unknown_interface")

        modes = architecture.get("modes")
        if not isinstance(modes, list) or not self.required_modes.issubset(set(modes)):
            errors.append("required_modes_missing")

        transitions = architecture.get("mode_transitions")
        if not isinstance(transitions, list):
            errors.append("mode_transitions_must_be_list")
        else:
            for transition in transitions:
                if not isinstance(transition, list) or len(transition) != 2:
                    errors.append("invalid_mode_transition_shape")
                    continue
                if tuple(transition) not in self.allowed_transitions:
                    errors.append(f"mode_transition_not_allowed:{transition}")
        return {"status": "accepted" if not errors else "rejected", "errors": errors}

    def _contains_forbidden_key(self, value: Any) -> bool:
        if isinstance(value, dict):
            for key, child in value.items():
                lowered = str(key).lower()
                if any(term in lowered for term in self.forbidden_terms):
                    return True
                if self._contains_forbidden_key(child):
                    return True
        elif isinstance(value, list):
            return any(self._contains_forbidden_key(item) for item in value)
        return False
