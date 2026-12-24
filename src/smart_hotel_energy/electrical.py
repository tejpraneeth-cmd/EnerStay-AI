"""Electrical power calculations and voltage/current anomaly detection."""

from .models import AnomalyType, ApplianceConfig, validate_finite_number


def calculate_dc_power(voltage_v: float, current_a: float) -> float:
    """Calculate DC power in watts using P = V * I."""
    v = validate_finite_number(voltage_v, "voltage_v")
    i = validate_finite_number(current_a, "current_a")
    if v < 0:
        raise ValueError("voltage_v cannot be negative.")
    if i < 0:
        raise ValueError("current_a cannot be negative.")
    return round(v * i, 4)


def calculate_ac_real_power(
    voltage_rms_v: float,
    current_rms_a: float,
    power_factor: float,
) -> float:
    """Calculate single-phase AC real power in watts using P = V_rms * I_rms * PF."""
    v = validate_finite_number(voltage_rms_v, "voltage_rms_v")
    i = validate_finite_number(current_rms_a, "current_rms_a")
    pf = validate_finite_number(power_factor, "power_factor")
    if v < 0:
        raise ValueError("voltage_rms_v cannot be negative.")
    if i < 0:
        raise ValueError("current_rms_a cannot be negative.")
    if not (0.0 < pf <= 1.0):
        raise ValueError("power_factor must be in the range (0.0, 1.0].")
    return round(v * i * pf, 4)


def calculate_ac_apparent_power(voltage_rms_v: float, current_rms_a: float) -> float:
    """Calculate single-phase AC apparent power in volt-amperes (VA) using S = V_rms * I_rms."""
    v = validate_finite_number(voltage_rms_v, "voltage_rms_v")
    i = validate_finite_number(current_rms_a, "current_rms_a")
    if v < 0:
        raise ValueError("voltage_rms_v cannot be negative.")
    if i < 0:
        raise ValueError("current_rms_a cannot be negative.")
    return round(v * i, 4)


def detect_anomalies(
    voltage_v: float,
    current_a: float,
    config: ApplianceConfig,
) -> tuple[AnomalyType, ...]:
    """Evaluate voltage and current against configured safety thresholds.

    Exact boundary values (== overvoltage_v, == undervoltage_v, == overcurrent_a)
    are treated as NORMAL; anomalies trigger strictly beyond the thresholds.
    """
    v = validate_finite_number(voltage_v, "voltage_v")
    i = validate_finite_number(current_a, "current_a")
    if v < 0:
        raise ValueError("voltage_v cannot be negative.")
    if i < 0:
        raise ValueError("current_a cannot be negative.")

    anomalies: list[AnomalyType] = []

    assert config.overvoltage_v is not None
    assert config.undervoltage_v is not None
    assert config.overcurrent_a is not None

    if v > config.overvoltage_v:
        anomalies.append(AnomalyType.OVERVOLTAGE)
    elif v < config.undervoltage_v:
        anomalies.append(AnomalyType.UNDERVOLTAGE)

    if i > config.overcurrent_a:
        anomalies.append(AnomalyType.OVERCURRENT)

    if not anomalies:
        return (AnomalyType.NORMAL,)
    return tuple(anomalies)


def is_excessive_power(real_power_w: float, config: ApplianceConfig) -> bool:
    """Return True if real_power_w strictly exceeds the appliance's excessive_power_w limit."""
    power = validate_finite_number(real_power_w, "real_power_w")
    if power < 0:
        raise ValueError("real_power_w cannot be negative.")
    assert config.excessive_power_w is not None
    return config.excessive_power_w > 0 and power > config.excessive_power_w
