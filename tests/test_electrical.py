"""Automated tests for electrical power formulas, validation, and anomaly detection."""

import math
import pytest

from smart_hotel_energy import (
    AnomalyType,
    ApplianceConfig,
    ApplianceType,
    SupplyType,
    calculate_ac_apparent_power,
    calculate_ac_real_power,
    calculate_dc_power,
    detect_anomalies,
    is_excessive_power,
)


def test_calculate_dc_power() -> None:
    assert calculate_dc_power(12.0, 2.0) == 24.0
    assert calculate_dc_power(24.0, 1.5) == 36.0
    assert calculate_dc_power(12.0, 0.0) == 0.0


def test_calculate_dc_power_validation() -> None:
    with pytest.raises(ValueError, match="voltage_v"):
        calculate_dc_power(-12.0, 1.0)
    with pytest.raises(ValueError, match="current_a"):
        calculate_dc_power(12.0, -0.5)


def test_calculate_ac_real_and_apparent_power() -> None:
    # P = 230 * 6.5 * 0.85 = 1270.75 W
    assert calculate_ac_real_power(230.0, 6.5, 0.85) == 1270.75
    # S = 230 * 6.5 = 1495.0 VA
    assert calculate_ac_apparent_power(230.0, 6.5) == 1495.0


def test_calculate_ac_real_power_validation() -> None:
    with pytest.raises(ValueError, match="voltage_rms_v"):
        calculate_ac_real_power(-230.0, 1.0, 0.9)
    with pytest.raises(ValueError, match="current_rms_a"):
        calculate_ac_real_power(230.0, -1.0, 0.9)
    with pytest.raises(ValueError, match="power_factor"):
        calculate_ac_real_power(230.0, 1.0, 0.0)
    with pytest.raises(ValueError, match="power_factor"):
        calculate_ac_real_power(230.0, 1.0, 1.05)


def test_appliance_config_validation() -> None:
    with pytest.raises(ValueError, match="DC appliances"):
        ApplianceConfig(
            appliance_id="bad_dc",
            name="Bad DC Load",
            appliance_type=ApplianceType.LIGHTING,
            supply_type=SupplyType.DC,
            rated_voltage_v=12.0,
            rated_current_a=2.0,
            power_factor=0.9,
        )


def test_detect_anomalies_thresholds() -> None:
    cfg = ApplianceConfig(
        appliance_id="ac_test",
        name="Test AC",
        appliance_type=ApplianceType.AC,
        supply_type=SupplyType.AC,
        rated_voltage_v=230.0,
        rated_current_a=6.0,
        power_factor=0.85,
    )
    # Default thresholds: OV > 253.0, UV < 207.0, OC > 7.5
    assert detect_anomalies(230.0, 6.0, cfg) == (AnomalyType.NORMAL,)
    assert detect_anomalies(260.0, 6.0, cfg) == (AnomalyType.OVERVOLTAGE,)
    assert detect_anomalies(190.0, 6.0, cfg) == (AnomalyType.UNDERVOLTAGE,)
    assert detect_anomalies(230.0, 8.0, cfg) == (AnomalyType.OVERCURRENT,)
    assert detect_anomalies(260.0, 8.0, cfg) == (
        AnomalyType.OVERVOLTAGE,
        AnomalyType.OVERCURRENT,
    )


@pytest.mark.parametrize("bad_val", [math.nan, math.inf, -math.inf, True])
def test_nan_inf_and_bool_rejected(bad_val: float) -> None:
    with pytest.raises(ValueError):
        calculate_dc_power(bad_val, 1.0)
    with pytest.raises(ValueError):
        calculate_ac_real_power(230.0, bad_val, 0.9)
    with pytest.raises(ValueError):
        ApplianceConfig(
            appliance_id="bad_num",
            name="Bad Numeric",
            appliance_type=ApplianceType.FAN,
            supply_type=SupplyType.DC,
            rated_voltage_v=bad_val,
            rated_current_a=1.0,
        )


def test_exact_voltage_and_current_threshold_boundaries() -> None:
    cfg = ApplianceConfig(
        appliance_id="ac_boundary",
        name="Boundary AC",
        appliance_type=ApplianceType.AC,
        supply_type=SupplyType.AC,
        rated_voltage_v=230.0,
        rated_current_a=6.0,
        power_factor=0.85,
    )
    # Exact boundary values must be NORMAL
    assert detect_anomalies(253.0, 6.0, cfg) == (AnomalyType.NORMAL,)
    assert detect_anomalies(207.0, 6.0, cfg) == (AnomalyType.NORMAL,)
    assert detect_anomalies(230.0, 7.5, cfg) == (AnomalyType.NORMAL,)

    # Just beyond thresholds must trigger anomalies
    assert detect_anomalies(253.0001, 6.0, cfg) == (AnomalyType.OVERVOLTAGE,)
    assert detect_anomalies(206.9999, 6.0, cfg) == (AnomalyType.UNDERVOLTAGE,)
    assert detect_anomalies(230.0, 7.5001, cfg) == (AnomalyType.OVERCURRENT,)


def test_excessive_power_detection() -> None:
    cfg = ApplianceConfig(
        appliance_id="ac_power",
        name="Power AC",
        appliance_type=ApplianceType.AC,
        supply_type=SupplyType.AC,
        rated_voltage_v=230.0,
        rated_current_a=6.0,
        power_factor=0.85,
    )
    # Rated = 1173.0 W, default excessive_power_w = 1407.6 W
    assert is_excessive_power(1407.6, cfg) is False
    assert is_excessive_power(1407.7, cfg) is True
