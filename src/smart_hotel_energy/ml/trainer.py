"""Model training, validation selection, and test evaluation pipeline."""

import argparse
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .anomaly import ConsumptionAnomalyDetector
from .appliance_anomaly import select_and_evaluate_appliance_detectors
from .baselines import PersistenceBaseline, TimeOfDayBaseline
from .data_generator import generate_historical_datasets
from .evaluation import RegressionMetrics, compute_regression_metrics
from .features import (
    FORECAST_FEATURE_COLUMNS,
    HORIZON_STEPS_1H,
    TARGET_COLUMN,
    build_forecast_features,
)
from .persistence import ModelBundle, save_model_bundle
from .splitting import chronological_split_with_purge

DEFAULT_MODEL_PATH = Path("artifacts") / "hotel_ml_bundle.joblib"


def train_and_evaluate(
    hotel_df: pd.DataFrame,
    trained_total_rooms: int,
    dataset_version: str = "v1.0",
    seed: int = 42,
    output_model_path: str | Path = DEFAULT_MODEL_PATH,
    model_version: str = "0.5.0",
    sampling_interval_seconds: int = 900,
) -> tuple[ModelBundle, Path]:
    """Train forecasting & anomaly models using chronological 70/15/15 purged splits."""
    feat_df = build_forecast_features(
        hotel_df, horizon_steps=HORIZON_STEPS_1H, include_target=True
    )
    train_df, val_df, test_df = chronological_split_with_purge(
        feat_df, train_ratio=0.70, val_ratio=0.15, purge_steps=HORIZON_STEPS_1H
    )

    feature_cols = list(FORECAST_FEATURE_COLUMNS)
    X_train, y_train = train_df[feature_cols], train_df[TARGET_COLUMN]
    X_val, y_val = val_df[feature_cols], val_df[TARGET_COLUMN]
    X_test, y_test = test_df[feature_cols], test_df[TARGET_COLUMN]

    t0 = time.perf_counter()
    pers = PersistenceBaseline().fit(X_train, y_train)
    pers_train_t = time.perf_counter() - t0
    t0 = time.perf_counter()
    pers_val_pred = pers.predict(X_val)
    pers_pred_t = time.perf_counter() - t0
    pers_val_metrics = compute_regression_metrics(
        "PersistenceBaseline",
        y_val.to_numpy(),
        pers_val_pred,
        persistence_mae=float(np.mean(np.abs(y_val.to_numpy() - pers_val_pred))),
        train_time_s=pers_train_t,
        predict_time_s=pers_pred_t,
    )
    pers_mae_val = pers_val_metrics.mae_kwh

    candidates = [
        ("TimeOfDayBaseline", TimeOfDayBaseline()),
        (
            "LinearRegression",
            Pipeline([("scaler", StandardScaler()), ("lr", LinearRegression())]),
        ),
        (
            "RandomForest(depth=10)",
            RandomForestRegressor(
                n_estimators=80, max_depth=10, random_state=seed, n_jobs=-1
            ),
        ),
        (
            "RandomForest(depth=16)",
            RandomForestRegressor(
                n_estimators=100, max_depth=16, random_state=seed, n_jobs=-1
            ),
        ),
        (
            "HistGradientBoosting(lr=0.05)",
            HistGradientBoostingRegressor(
                max_iter=150, learning_rate=0.05, max_depth=6, random_state=seed
            ),
        ),
        (
            "HistGradientBoosting(lr=0.10)",
            HistGradientBoostingRegressor(
                max_iter=150, learning_rate=0.10, max_depth=8, random_state=seed
            ),
        ),
    ]

    val_metrics_list: list[RegressionMetrics] = [pers_val_metrics]
    trained_models: dict[str, object] = {"PersistenceBaseline": pers}

    for name, model in candidates:
        t0 = time.perf_counter()
        model.fit(X_train, y_train)
        tr_t = time.perf_counter() - t0

        t0 = time.perf_counter()
        preds = np.clip(model.predict(X_val), 0.0, None)
        pr_t = time.perf_counter() - t0

        m = compute_regression_metrics(
            name,
            y_val.to_numpy(),
            preds,
            persistence_mae=pers_mae_val,
            train_time_s=tr_t,
            predict_time_s=pr_t,
        )
        val_metrics_list.append(m)
        trained_models[name] = model

    best_val_metric = min(val_metrics_list, key=lambda m: m.mae_kwh)
    best_name = best_val_metric.model_name
    best_model = trained_models[best_name]

    pers_test_pred = pers.predict(X_test)
    pers_test_mae = float(np.mean(np.abs(y_test.to_numpy() - pers_test_pred)))

    t0 = time.perf_counter()
    test_pred = np.clip(best_model.predict(X_test), 0.0, None)
    test_pr_t = time.perf_counter() - t0
    test_metrics = compute_regression_metrics(
        best_name,
        y_test.to_numpy(),
        test_pred,
        persistence_mae=pers_test_mae,
        train_time_s=best_val_metric.train_time_s,
        predict_time_s=test_pr_t,
    )

    normal_train = (
        train_df[train_df["fault_count"] == 0]
        if "fault_count" in train_df.columns
        else train_df
    )
    anomaly_detector = ConsumptionAnomalyDetector(contamination=0.02, seed=seed)
    anomaly_detector.fit(normal_train)

    y_test_anom = (
        (test_df["fault_count"] > 0).to_numpy()
        if "fault_count" in test_df.columns
        else np.zeros(len(test_df), dtype=bool)
    )
    anom_metrics = anomaly_detector.evaluate(test_df, y_test_anom)

    app_anom_model, app_anom_metrics, _, _ = select_and_evaluate_appliance_detectors(
        train_seed=seed + 1,
        val_seed=seed + 2,
        test_seed=seed + 3,
    )

    bundle = ModelBundle(
        model_version=model_version,
        dataset_version=dataset_version,
        trained_at=datetime.now().isoformat(timespec="seconds"),
        trained_total_rooms=trained_total_rooms,
        selected_model_name=best_name,
        feature_columns=FORECAST_FEATURE_COLUMNS,
        forecast_model=best_model,
        anomaly_model=anomaly_detector,
        validation_metrics=val_metrics_list,
        test_metrics=test_metrics,
        anomaly_metrics=anom_metrics,
        training_config={
            "seed": seed,
            "train_rows": len(train_df),
            "val_rows": len(val_df),
            "test_rows": len(test_df),
            "purge_steps": HORIZON_STEPS_1H,
        },
        trained_sampling_interval_seconds=sampling_interval_seconds,
        horizon_steps=HORIZON_STEPS_1H,
        appliance_anomaly_model=app_anom_model,
        appliance_anomaly_metrics=app_anom_metrics,
    )
    saved_path = save_model_bundle(bundle, output_model_path)
    return bundle, saved_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Smart Hotel ML models.")
    parser.add_argument("--csv", type=str, default="data/hotel_timeseries_v1.0.csv")
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--rooms", type=int, default=20)
    parser.add_argument("--interval", type=int, default=900)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=str, default=str(DEFAULT_MODEL_PATH))
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if csv_path.is_file():
        hotel_df = pd.read_csv(csv_path)
        total_rooms = int(hotel_df["total_rooms"].iloc[0])
    else:
        hotel_df, meta, _, _ = generate_historical_datasets(
            num_days=args.days,
            num_guest_rooms=args.rooms,
            sampling_interval_seconds=args.interval,
            seed=args.seed,
            save_appliance_csv=False,
        )
        total_rooms = meta.total_rooms

    bundle, saved_path = train_and_evaluate(
        hotel_df=hotel_df,
        trained_total_rooms=total_rooms,
        seed=args.seed,
        output_model_path=args.out,
        sampling_interval_seconds=args.interval,
    )
    print(f"Saved model bundle: {saved_path} ({saved_path.stat().st_size / 1024:.1f} KB)")
    print(f"Selected model (by validation MAE): {bundle.selected_model_name}")
    print(f"Test Metrics: {bundle.test_metrics}")
    print(f"Appliance Anomaly Metrics: {bundle.appliance_anomaly_metrics}")


if __name__ == "__main__":
    main()
