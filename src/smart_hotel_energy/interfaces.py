"""Interfaces for future Phase 4 ML predictors and future ESP32 hardware adapters.

Design notes:
- Phase 4 ML models must consume only features available BEFORE the prediction
  timestamp (no simultaneous voltage, current, and power factor target leakage).
- Future ESP32 hardware adapters must clearly tag readings with their physical
  source (e.g., 'esp32_mqtt' or 'esp32_serial') and is_simulated=False, remaining
  strictly separated from simulated_virtual_sensor readings.
"""

from typing import Protocol
import pandas as pd

from .models import ElectricalReading


class EnergyPredictorProtocol(Protocol):
    """Contract for Phase 4 ML energy prediction models."""

    @property
    def is_trained(self) -> bool:
        """Return True only when a trained model artifact is loaded."""
        ...

    def predict_energy_kwh(self, historical_features: pd.DataFrame) -> pd.Series | None:
        """Return predicted energy values, or None if no trained model exists."""
        ...


class NullEnergyPredictor:
    """Default Phase 3 placeholder when no ML model has been trained yet."""

    @property
    def is_trained(self) -> bool:
        return False

    def predict_energy_kwh(self, historical_features: pd.DataFrame) -> pd.Series | None:
        return None


class SensorAdapterProtocol(Protocol):
    """Contract for future ESP32 / physical IoT sensor adapters."""

    @property
    def source_name(self) -> str:
        """Identifier for the sensor source (e.g., 'esp32_serial')."""
        ...

    def read_latest(self) -> list[ElectricalReading]:
        """Fetch latest readings from the adapter."""
        ...
