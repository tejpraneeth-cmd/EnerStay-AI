"""Forecasting baseline models (Persistence and Historical Time-of-Day)."""

import numpy as np
import pandas as pd


class PersistenceBaseline:
    """Predicts next 1h energy equals the previous 1h rolling energy consumption."""

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "PersistenceBaseline":
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return np.clip(X["rolling_energy_1h_kwh"].to_numpy(dtype=float), 0.0, None)


class TimeOfDayBaseline:
    """Predicts next 1h energy using training-set mean grouped by (hour, is_weekend)."""

    def __init__(self) -> None:
        self._lookup: dict[tuple[int, int], float] = {}
        self._global_mean: float = 0.0

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "TimeOfDayBaseline":
        df = pd.DataFrame(
            {
                "hour": X["hour"].astype(int),
                "is_weekend": X["is_weekend"].astype(int),
                "target": y.to_numpy(dtype=float),
            }
        )
        self._global_mean = float(df["target"].mean())
        grouped = df.groupby(["hour", "is_weekend"])["target"].mean()
        self._lookup = {(int(k[0]), int(k[1])): float(v) for k, v in grouped.items()}
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        preds = [
            self._lookup.get((int(h), int(w)), self._global_mean)
            for h, w in zip(X["hour"], X["is_weekend"])
        ]
        return np.clip(np.asarray(preds, dtype=float), 0.0, None)
