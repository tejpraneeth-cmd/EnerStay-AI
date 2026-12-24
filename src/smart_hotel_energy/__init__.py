"""Smart Hotel Energy Monitoring, Voltage Anomaly Detection & Power Management (Phase 3)."""

from .appliances import (
    VirtualAppliance,
    create_ac_appliance,
    create_default_room_appliances,
    create_fan_appliance,
    create_lighting_appliance,
)
from .automation import AutomationConfig, AutomationController
from .dataset import (
    FEATURE_COLUMNS,
    TARGET_COLUMNS,
    export_dataset_csv,
    generate_timeseries_dataset,
    split_features_and_targets,
)
from .electrical import (
    calculate_ac_apparent_power,
    calculate_ac_real_power,
    calculate_dc_power,
    detect_anomalies,
    is_excessive_power,
)
from .energy import EnergyAccumulator
from .events import AlertManager, AutomationEvent, ElectricalAlert
from .hotel import Hotel, Room, RoomType, create_default_hotel, create_scalable_hotel
from .interfaces import EnergyPredictorProtocol, NullEnergyPredictor, SensorAdapterProtocol
from .models import (
    AnomalyType,
    ApplianceConfig,
    ApplianceType,
    ElectricalReading,
    ScenarioType,
    SupplyType,
)
from .occupancy import OccupancyEvent, VirtualOccupancySensor, generate_occupancy_schedule
from .runtime import (
    PREDEFINED_SCENARIOS,
    ActiveFaultInjection,
    ManualControlRecord,
    RoomSummary,
    RuntimeConfig,
    RuntimeStatus,
    SimulationMode,
    SimulationRuntime,
)
from .savings import (
    MonthlySavingsEstimate,
    SavingsComparison,
    calculate_monthly_savings_estimate,
    compare_baseline_vs_managed,
    run_baseline_vs_managed_simulation,
)
from .simulator import SCENARIO_FACTORS, simulate_reading, simulate_room_readings
from .tariff import (
    TariffConfig,
    calculate_electricity_cost,
    project_daily_energy_kwh,
    project_monthly_energy_kwh,
)
from .timeseries import (
    FaultInjection,
    SimulationResult,
    TimeSeriesRecord,
    evaluate_and_record_appliance,
    run_time_series_simulation,
)

__all__ = [
    "ActiveFaultInjection",
    "AlertManager",
    "AnomalyType",
    "ApplianceConfig",
    "ApplianceType",
    "AutomationConfig",
    "AutomationController",
    "AutomationEvent",
    "ElectricalAlert",
    "ElectricalReading",
    "EnergyAccumulator",
    "EnergyPredictorProtocol",
    "FEATURE_COLUMNS",
    "FaultInjection",
    "Hotel",
    "ManualControlRecord",
    "MonthlySavingsEstimate",
    "NullEnergyPredictor",
    "OccupancyEvent",
    "PREDEFINED_SCENARIOS",
    "Room",
    "RoomSummary",
    "RoomType",
    "RuntimeConfig",
    "RuntimeStatus",
    "SCENARIO_FACTORS",
    "SavingsComparison",
    "ScenarioType",
    "SensorAdapterProtocol",
    "SimulationMode",
    "SimulationResult",
    "SimulationRuntime",
    "SupplyType",
    "TARGET_COLUMNS",
    "TariffConfig",
    "TimeSeriesRecord",
    "VirtualAppliance",
    "VirtualOccupancySensor",
    "calculate_ac_apparent_power",
    "calculate_ac_real_power",
    "calculate_dc_power",
    "calculate_electricity_cost",
    "calculate_monthly_savings_estimate",
    "compare_baseline_vs_managed",
    "create_ac_appliance",
    "create_default_hotel",
    "create_default_room_appliances",
    "create_fan_appliance",
    "create_lighting_appliance",
    "create_scalable_hotel",
    "detect_anomalies",
    "evaluate_and_record_appliance",
    "export_dataset_csv",
    "generate_occupancy_schedule",
    "generate_timeseries_dataset",
    "is_excessive_power",
    "project_daily_energy_kwh",
    "project_monthly_energy_kwh",
    "run_baseline_vs_managed_simulation",
    "run_time_series_simulation",
    "simulate_reading",
    "simulate_room_readings",
    "split_features_and_targets",
]
