from pathlib import Path

import cadquery as cq
from langchain_core.tools import tool
from spacecraft_design.engineering.spacecraft_cad import DetailedSpacecraftCadBuilder, form_factor_dimensions_mm


SIGMA = 5.670374419e-8


def _resolve_output_path(file_name: str) -> Path:
    """Resolve a relative output path inside the current project directory."""
    if not file_name:
        raise ValueError("file_name must not be empty.")
    candidate = Path(file_name)
    if candidate.is_absolute():
        output_path = candidate
    else:
        output_path = Path.cwd() / candidate
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path


@tool
def calculate_mass(unit_size: int) -> str:
    """Estimate CubeSat mass using a simple 1.3 kg per 1U rule."""
    if unit_size <= 0:
        raise ValueError("unit_size must be a positive integer.")

    mass = unit_size * 1.3
    return f"Estimated mass for a {unit_size}U CubeSat: {mass:.2f} kg."


@tool
def generate_3d_model(unit_size: int, file_name: str) -> str:
    """Generate a STEP shell model for the requested CubeSat unit size."""
    if unit_size <= 0:
        raise ValueError("unit_size must be a positive integer.")
    width, depth, height = form_factor_dimensions_mm(unit_size)
    shell_model = cq.Workplane("XY").box(width, depth, height).faces(">Z").shell(-2.0)

    output_path = _resolve_output_path(file_name)
    cq.exporters.export(shell_model, str(output_path))
    return f"3D shell model saved to: {output_path}"


@tool
def calculate_mass_budget(
    payload_mass_kg: float,
    structure_mass_kg: float,
    power_mass_kg: float,
    adcs_mass_kg: float,
    telecom_mass_kg: float,
    propulsion_mass_kg: float,
    cdh_mass_kg: float,
    thermal_mass_kg: float,
    system_limit_kg: float | None = None,
) -> str:
    """Calculate total mass and an optional user-specified mass margin."""
    total_mass = sum(
        [
            payload_mass_kg,
            structure_mass_kg,
            power_mass_kg,
            adcs_mass_kg,
            telecom_mass_kg,
            propulsion_mass_kg,
            cdh_mass_kg,
            thermal_mass_kg,
        ]
    )
    if system_limit_kg is None:
        return (
            f"Mass budget total {total_mass:.2f} kg; no hard mass limit is active; "
            "status: physical closure and mass optimization required."
        )
    margin = system_limit_kg - total_mass
    margin_percent = margin / system_limit_kg * 100.0
    status = "pass" if margin >= 0 else "over limit"
    return (
        f"Mass budget total {total_mass:.2f} kg; limit {system_limit_kg:.2f} kg; "
        f"margin {margin:.2f} kg ({margin_percent:.1f}%); status: {status}."
    )


@tool
def calculate_power_budget(
    payload_power_w: float,
    bus_power_w: float,
    telecom_power_w: float,
    adcs_power_w: float,
    thermal_power_w: float,
    solar_array_power_w: float,
    eclipse_duration_min: float,
    battery_capacity_wh: float,
    propulsion_power_w: float = 0.0,
) -> str:
    """Calculate average load, solar generation margin, and eclipse battery margin."""
    average_load_w = (
        payload_power_w
        + bus_power_w
        + telecom_power_w
        + adcs_power_w
        + thermal_power_w
        + propulsion_power_w
    )
    generation_margin_w = solar_array_power_w - average_load_w
    eclipse_energy_wh = average_load_w * eclipse_duration_min / 60.0
    battery_margin_wh = battery_capacity_wh - eclipse_energy_wh
    status = "pass" if generation_margin_w >= 0 and battery_margin_wh >= 0 else "review"
    return (
        f"Average load {average_load_w:.1f} W; solar generation margin "
        f"{generation_margin_w:.1f} W; eclipse energy {eclipse_energy_wh:.1f} Wh; "
        f"battery margin {battery_margin_wh:.1f} Wh; status: {status}."
    )


@tool
def calculate_link_budget(
    transmit_power_w: float,
    tx_antenna_gain_dbi: float,
    rx_antenna_gain_dbi: float,
    frequency_ghz: float,
    distance_km: float,
    required_margin_db: float = 3.0,
) -> str:
    """Calculate a simplified deep-space telecom link budget."""
    import math

    tx_power_dbw = 10.0 * math.log10(transmit_power_w)
    free_space_loss_db = (
        92.45 + 20.0 * math.log10(distance_km) + 20.0 * math.log10(frequency_ghz)
    )
    received_power_dbw = (
        tx_power_dbw
        + tx_antenna_gain_dbi
        + rx_antenna_gain_dbi
        - free_space_loss_db
    )
    threshold_dbw = -160.0
    margin_db = received_power_dbw - threshold_dbw
    status = "pass" if margin_db >= required_margin_db else "review gain or data rate"
    return (
        f"Free-space loss {free_space_loss_db:.1f} dB; received power "
        f"{received_power_dbw:.1f} dBW; link margin {margin_db:.1f} dB; "
        f"required margin {required_margin_db:.1f} dB; status: {status}."
    )


@tool
def estimate_delta_v(
    dry_mass_kg: float,
    propellant_mass_kg: float,
    specific_impulse_s: float,
) -> str:
    """Estimate available delta-v with the Tsiolkovsky rocket equation."""
    import math

    if dry_mass_kg <= 0 or propellant_mass_kg <= 0 or specific_impulse_s <= 0:
        raise ValueError("Mass and specific impulse must be positive.")

    g0 = 9.80665
    wet_mass_kg = dry_mass_kg + propellant_mass_kg
    delta_v = specific_impulse_s * g0 * math.log(wet_mass_kg / dry_mass_kg)
    return (
        f"Dry mass {dry_mass_kg:.2f} kg; propellant {propellant_mass_kg:.2f} kg; "
        f"specific impulse {specific_impulse_s:.0f} s; available delta-v "
        f"about {delta_v:.1f} m/s."
    )


@tool
def estimate_thermal_balance(
    absorptivity: float,
    emissivity: float,
    sun_flux_w_m2: float,
    projected_sun_area_m2: float,
    radiating_area_m2: float,
    hot_case_internal_power_w: float,
    cold_case_internal_power_w: float,
    heater_peak_power_w: float,
) -> str:
    """Estimate a one-node hot/cold thermal balance for concept trades."""
    if emissivity <= 0 or radiating_area_m2 <= 0:
        raise ValueError("emissivity and radiating_area_m2 must be positive.")

    absorbed_solar_w = absorptivity * sun_flux_w_m2 * projected_sun_area_m2
    hot_power_w = absorbed_solar_w + hot_case_internal_power_w
    cold_power_w = cold_case_internal_power_w + heater_peak_power_w
    hot_temp_c = (
        hot_power_w / (emissivity * SIGMA * radiating_area_m2)
    ) ** 0.25 - 273.15
    cold_temp_c = (
        cold_power_w / (emissivity * SIGMA * radiating_area_m2)
    ) ** 0.25 - 273.15
    return (
        f"One-node thermal estimate: hot case {hot_temp_c:.1f} degC; "
        f"cold case {cold_temp_c:.1f} degC; absorbed solar power "
        f"{absorbed_solar_w:.1f} W."
    )


@tool
def evaluate_adcs_pointing(
    payload_pointing_requirement_deg: float,
    payload_pointing_estimate_deg: float,
    antenna_pointing_requirement_deg: float,
    antenna_pointing_estimate_deg: float,
    required_slew_rate_deg_s: float,
    max_slew_rate_deg_s: float,
) -> str:
    """Evaluate basic ADCS pointing and slew margins for concept design."""
    payload_margin_deg = (
        payload_pointing_requirement_deg - payload_pointing_estimate_deg
    )
    antenna_margin_deg = (
        antenna_pointing_requirement_deg - antenna_pointing_estimate_deg
    )
    slew_margin_deg_s = max_slew_rate_deg_s - required_slew_rate_deg_s
    status = (
        "pass"
        if payload_margin_deg >= 0
        and antenna_margin_deg >= 0
        and slew_margin_deg_s >= 0
        else "review"
    )
    return (
        f"ADCS pointing estimate: payload pointing margin "
        f"{payload_margin_deg:.2f} deg; antenna pointing margin "
        f"{antenna_margin_deg:.2f} deg; slew-rate margin "
        f"{slew_margin_deg_s:.2f} deg/s; status: {status}."
    )


@tool
def generate_3d_layout_model(unit_size: int, file_name: str) -> str:
    """Generate an interface-aware detailed STEP assembly."""
    output_path = _resolve_output_path(file_name)
    result = DetailedSpacecraftCadBuilder().build(unit_size, output_path)
    return (
        f"{unit_size}U detailed STEP assembly saved to {output_path}; "
        f"components={result['component_count']}; status={result['status']}."
    )
