"""Extract Copernicus oceanographic features at (lat, lon, time) points (Stage 3)."""

from __future__ import annotations

import pandas as pd
import xarray as xr


def extract_ocean_features(points: pd.DataFrame, dataset: xr.Dataset) -> pd.DataFrame:
    """Sample nearest valid marine grid cell in xarray dataset for each occurrence."""
    raise NotImplementedError("Spatiotemporal xarray feature extraction will be implemented in Stage 3.")
