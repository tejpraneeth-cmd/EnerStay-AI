"""Chronological time-series splitting with boundary purge to prevent target leakage."""

import pandas as pd

from .features import HORIZON_STEPS_1H


def chronological_split_with_purge(
    df: pd.DataFrame,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    purge_steps: int = HORIZON_STEPS_1H,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split a time-ordered DataFrame into train (70%), val (15%), and test (15%) with purge gaps."""
    if not (0.0 < train_ratio < 1.0) or not (0.0 < val_ratio < 1.0):
        raise ValueError("train_ratio and val_ratio must be in (0, 1).")
    if train_ratio + val_ratio >= 1.0:
        raise ValueError("train_ratio + val_ratio must be less than 1.0.")
    if purge_steps < 0:
        raise ValueError("purge_steps cannot be negative.")

    n = len(df)
    if n < 20:
        raise ValueError("Dataset too small for chronological 3-way split with purge.")

    train_end = int(n * train_ratio)
    val_start = train_end + purge_steps
    val_end = val_start + int(n * val_ratio)
    test_start = val_end + purge_steps

    if test_start >= n:
        raise ValueError("Dataset too small after applying purge gaps.")

    train_df = df.iloc[:train_end].copy().reset_index(drop=True)
    val_df = df.iloc[val_start:val_end].copy().reset_index(drop=True)
    test_df = df.iloc[test_start:].copy().reset_index(drop=True)
    return train_df, val_df, test_df
