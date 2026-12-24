"""Feature engineering and forecasting target alignment (zero future leakage).

Forecasting formulation:
- Forecast origin: timestamp t
- Horizon: next 1 hour (horizon_steps=4 for 15-minute intervals: t+1..t+4)
- Target: sum of hotel_interval_energy_kwh over t+1..t+4
- Features: strictly calendar variables at t and lagged/rolling observations at <= t-1.
"""

import pandas as pd

WARMUP_STEPS: int = 16
HORIZON_STEPS_1H: int = 4

FORECAST_FEATURE_COLUMNS: tuple[str, ...] = (
    "hour",
    "day_of_week",
    "is_weekend",
    "occupied_rooms_lag1",
    "occupancy_rate_lag1",
    "active_appliances_lag1",
    "active_ac_count_lag1",
    "hotel_power_w_lag1",
    "hotel_power_w_lag2",
    "hotel_power_w_lag4",
    "hotel_energy_kwh_lag1",
    "hotel_energy_kwh_lag2",
    "hotel_energy_kwh_lag4",
    "rolling_energy_1h_kwh",
    "rolling_energy_4h_kwh",
    "rolling_power_1h_w",
    "temp_c_lag1",
)

TARGET_COLUMN: str = "target_next_1h_energy_kwh"


def build_forecast_features(
    hotel_df: pd.DataFrame,
    horizon_steps: int = HORIZON_STEPS_1H,
    include_target: bool = True,
) -> pd.DataFrame:
    """Construct lagged/rolling historical features and optionally future 1h energy target."""
    if hotel_df.empty:
        return pd.DataFrame()

    df = hotel_df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    feat = pd.DataFrame()
    feat["timestamp"] = df["timestamp"]
    feat["hour"] = df["hour"].astype(int)
    feat["day_of_week"] = df["day_of_week"].astype(int)
    feat["is_weekend"] = df["is_weekend"].astype(int)

    # Strictly lagged features (available prior to forecast origin t)
    feat["occupied_rooms_lag1"] = df["occupied_rooms"].shift(1)
    feat["occupancy_rate_lag1"] = df["occupancy_rate"].shift(1)
    feat["active_appliances_lag1"] = df["active_appliances"].shift(1)
    feat["active_ac_count_lag1"] = df["active_ac_count"].shift(1)

    feat["hotel_power_w_lag1"] = df["hotel_power_w"].shift(1)
    feat["hotel_power_w_lag2"] = df["hotel_power_w"].shift(2)
    feat["hotel_power_w_lag4"] = df["hotel_power_w"].shift(4)

    feat["hotel_energy_kwh_lag1"] = df["hotel_interval_energy_kwh"].shift(1)
    feat["hotel_energy_kwh_lag2"] = df["hotel_interval_energy_kwh"].shift(2)
    feat["hotel_energy_kwh_lag4"] = df["hotel_interval_energy_kwh"].shift(4)

    shifted_energy = df["hotel_interval_energy_kwh"].shift(1)
    shifted_power = df["hotel_power_w"].shift(1)
    feat["rolling_energy_1h_kwh"] = shifted_energy.rolling(window=4, min_periods=4).sum()
    feat["rolling_energy_4h_kwh"] = shifted_energy.rolling(window=16, min_periods=16).mean()
    feat["rolling_power_1h_w"] = shifted_power.rolling(window=4, min_periods=4).mean()
    feat["temp_c_lag1"] = df["synthetic_outdoor_temp_c"].shift(1)

    if "fault_count" in df.columns:
        feat["fault_count"] = df["fault_count"]

    if include_target:
        future_sum = sum(
            df["hotel_interval_energy_kwh"].shift(-k) for k in range(1, horizon_steps + 1)
        )
        feat[TARGET_COLUMN] = future_sum

    return feat.dropna().reset_index(drop=True)
