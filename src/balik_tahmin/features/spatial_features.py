"""Static coastal/bathymetric & cyclical temporal features (Stage 3)."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_cyclical_time_features(df: pd.DataFrame, date_col: str = "event_date") -> pd.DataFrame:
    """Add sine/cosine day-of-year features from an ISO date column."""
    out = df.copy()
    dt = pd.to_datetime(out[date_col], errors="coerce", utc=True)
    doy = dt.dt.dayofyear
    out["doy_sin"] = np.sin(2.0 * np.pi * doy / 365.25)
    out["doy_cos"] = np.cos(2.0 * np.pi * doy / 365.25)
    out["month"] = dt.dt.month
    return out
