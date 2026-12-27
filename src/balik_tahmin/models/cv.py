"""Spatial Block Cross-Validation using coarse H3 cells (Stage 4)."""

from __future__ import annotations

import h3
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold


def spatial_block_splits(
    df: pd.DataFrame,
    n_splits: int = 5,
    block_h3_resolution: int = 4,
):
    """Yield (train_idx, val_idx) grouped by coarse H3 hexagons to prevent spatial leakage."""
    groups = np.array(
        [
            h3.latlng_to_cell(float(lat), float(lon), int(block_h3_resolution))
            for lat, lon in zip(df["decimal_latitude"], df["decimal_longitude"])
        ]
    )
    gkf = GroupKFold(n_splits=n_splits)
    return gkf.split(df, groups=groups)
