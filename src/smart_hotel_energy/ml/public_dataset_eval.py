"""Offline evaluation script for UCI Appliances Energy Prediction dataset.

Dataset Provenance:
- Source: UCI Machine Learning Repository (Candanedo et al., 2017)
- File: energydata_complete.csv (10-minute intervals, Appliances in Wh)
- Note: Residential building energy data does NOT validate hotel-specific
  predictions or appliance-level voltage/current faults.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


def evaluate_uci_appliances_csv(csv_path: str | Path) -> dict | None:
    """Load local UCI energydata_complete.csv and run chronological next-1h evaluation."""
    path = Path(csv_path)
    if not path.is_file():
        return None

    df = pd.read_csv(path)
    if "date" not in df.columns or "Appliances" not in df.columns:
        raise ValueError("Expected 'date' and 'Appliances' columns in UCI dataset.")

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    # Convert Wh per 10-min interval to kWh and predict next 1h (6 intervals)
    df["kwh"] = df["Appliances"].astype(float) / 1000.0
    df["hour"] = df["date"].dt.hour
    df["lag1"] = df["kwh"].shift(1)
    df["roll_1h"] = df["kwh"].shift(1).rolling(6, min_periods=6).sum()
    df["target_next_1h_kwh"] = sum(df["kwh"].shift(-k) for k in range(1, 7))
    df = df.dropna().reset_index(drop=True)

    n = len(df)
    tr_end = int(n * 0.70)
    te_start = int(n * 0.85) + 6
    train_df, test_df = df.iloc[:tr_end], df.iloc[te_start:]

    feats = ["hour", "lag1", "roll_1h"]
    model = HistGradientBoostingRegressor(max_iter=100, random_state=42)
    model.fit(train_df[feats], train_df["target_next_1h_kwh"])
    preds = np.clip(model.predict(test_df[feats]), 0.0, None)
    y_true = test_df["target_next_1h_kwh"].to_numpy()
    pers_mae = float(mean_absolute_error(y_true, test_df["roll_1h"].to_numpy()))

    return {
        "rows_total": n,
        "test_rows": len(test_df),
        "mae_kwh": round(float(mean_absolute_error(y_true, preds)), 4),
        "rmse_kwh": round(float(root_mean_squared_error(y_true, preds)), 4),
        "r2": round(float(r2_score(y_true, preds)), 4),
        "persistence_mae_kwh": round(pers_mae, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Offline UCI Appliances Energy evaluation.")
    parser.add_argument("--csv", type=str, default="data/external/energydata_complete.csv")
    args = parser.parse_args()
    res = evaluate_uci_appliances_csv(args.csv)
    if res is None:
        print(
            f"External dataset not found at '{args.csv}'.\n"
            "Download 'energydata_complete.csv' from the UCI ML Repository "
            "(Appliances Energy Prediction) and pass --csv <path> to run offline."
        )
    else:
        print("UCI Offline Evaluation Results:", res)


if __name__ == "__main__":
    main()
