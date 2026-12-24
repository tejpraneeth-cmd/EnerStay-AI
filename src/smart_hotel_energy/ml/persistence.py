"""Trusted local Joblib model artifact persistence."""

from dataclasses import dataclass
from pathlib import Path
import threading
from typing import Any

import joblib

from .anomaly import AnomalyMetrics, ConsumptionAnomalyDetector
from .appliance_anomaly import ApplianceAnomalyMetrics
from .evaluation import RegressionMetrics


@dataclass
class ModelBundle:
    """Versioned bundle of trained forecasting & anomaly models with metadata."""

    model_version: str
    dataset_version: str
    trained_at: str
    trained_total_rooms: int
    selected_model_name: str
    feature_columns: tuple[str, ...]
    forecast_model: Any
    anomaly_model: ConsumptionAnomalyDetector
    validation_metrics: list[RegressionMetrics]
    test_metrics: RegressionMetrics
    anomaly_metrics: AnomalyMetrics
    training_config: dict[str, Any]
    trained_sampling_interval_seconds: int = 900
    horizon_steps: int = 4
    appliance_anomaly_model: Any = None
    appliance_anomaly_metrics: ApplianceAnomalyMetrics | None = None
    is_simulated_training_data: bool = True


def save_model_bundle(bundle: ModelBundle, path: str | Path) -> Path:
    """Save a ModelBundle locally using Joblib."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, out, compress=3)
    return out


_BUNDLE_CACHE_LOCK = threading.Lock()
_BUNDLE_CACHE: dict[tuple[str, int, int], ModelBundle] = {}


def load_model_bundle(path: str | Path) -> ModelBundle | None:
    """Safely load a trusted local ModelBundle; share immutable bundles across sessions."""
    p = Path(path)
    if not p.is_file():
        return None
    try:
        st = p.stat()
        cache_key = (str(p.resolve()), st.st_mtime_ns, st.st_size)
        with _BUNDLE_CACHE_LOCK:
            cached = _BUNDLE_CACHE.get(cache_key)
            if cached is not None:
                return cached
        obj = joblib.load(p)
        if not isinstance(obj, ModelBundle):
            return None
        with _BUNDLE_CACHE_LOCK:
            _BUNDLE_CACHE[cache_key] = obj
        return obj
    except Exception:
        return None
