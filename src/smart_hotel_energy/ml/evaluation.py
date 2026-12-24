"""Regression evaluation metrics and error breakdown."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


@dataclass(frozen=True)
class RegressionMetrics:
    """Evaluation metrics for a forecasting model."""

    model_name: str
    mae_kwh: float
    rmse_kwh: float
    r2: float
    vs_persistence_mae_pct: float
    train_time_s: float
    predict_time_s: float


def compute_regression_metrics(
    model_name: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    persistence_mae: float,
    train_time_s: float,
    predict_time_s: float,
) -> RegressionMetrics:
    """Compute MAE, RMSE, R^2, and improvement relative to persistence baseline."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 else 0.0
    if persistence_mae > 0:
        rel = ((persistence_mae - mae) / persistence_mae) * 100.0
    else:
        rel = 0.0
    return RegressionMetrics(
        model_name=model_name,
        mae_kwh=round(mae, 4),
        rmse_kwh=round(rmse, 4),
        r2=round(r2, 4),
        vs_persistence_mae_pct=round(rel, 2),
        train_time_s=round(train_time_s, 4),
        predict_time_s=round(predict_time_s, 6),
    )


def compute_error_by_hour(
    X_eval: pd.DataFrame,
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> pd.DataFrame:
    """Compute MAE by hour of day for transparent error diagnostics."""
    df = pd.DataFrame(
        {
            "hour": X_eval["hour"].to_numpy(),
            "abs_error_kwh": np.abs(y_true - y_pred),
        }
    )
    return df.groupby("hour", as_index=False)["abs_error_kwh"].mean().rename(
        columns={"abs_error_kwh": "mae_kwh"}
    )
