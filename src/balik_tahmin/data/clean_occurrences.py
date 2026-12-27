"""Cleaning, filtering, and H3 spatial thinning for occurrence records."""

from __future__ import annotations

import logging
from pathlib import Path

import h3
import pandas as pd

from balik_tahmin.config import ProjectPaths, load_datasets_config

logger = logging.getLogger(__name__)


def clean_occurrences(
    df: pd.DataFrame,
    max_uncertainty_m: float | None = None,
    min_year: int | None = None,
    h3_resolution: int | None = None,
) -> pd.DataFrame:
    """Apply basic geospatial/temporal QA and optional H3 spatial-temporal thinning."""
    cfg = load_datasets_config()["occurrences"]["cleaning"]
    max_unc = cfg["max_coordinate_uncertainty_m"] if max_uncertainty_m is None else max_uncertainty_m
    min_yr = cfg["min_year"] if min_year is None else min_year
    h3_res = cfg["h3_thinning_resolution"] if h3_resolution is None else h3_resolution

    if df.empty:
        return df.copy()

    out = df.copy()
    initial_n = len(out)

    # Drop invalid coordinates or null (0, 0) island points
    out = out.dropna(subset=["decimal_latitude", "decimal_longitude"])
    out = out[
        out["decimal_latitude"].between(-90.0, 90.0)
        & out["decimal_longitude"].between(-180.0, 180.0)
        & ~((out["decimal_latitude"] == 0.0) & (out["decimal_longitude"] == 0.0))
    ]

    # Filter extreme coordinate uncertainty while retaining rows where uncertainty is unreported
    if max_unc is not None and "coordinate_uncertainty_m" in out.columns:
        unc = pd.to_numeric(out["coordinate_uncertainty_m"], errors="coerce")
        out = out[unc.isna() | (unc <= max_unc)]

    # Optional minimum year filter (keeps dated records >= min_yr)
    if min_yr is not None and "year" in out.columns:
        yr = pd.to_numeric(out["year"], errors="coerce")
        out = out[yr.isna() | (yr >= min_yr)]

    # Assign H3 cell index for spatial deduplication & modeling
    out["h3_index"] = [
        h3.latlng_to_cell(float(lat), float(lon), int(h3_res))
        for lat, lon in zip(out["decimal_latitude"], out["decimal_longitude"])
    ]

    # Deduplicate identical observations across GBIF/OBIS on (h3_index, event_date)
    # Keep rows with explicit date / lower uncertainty first
    out["_sort_unc"] = pd.to_numeric(out["coordinate_uncertainty_m"], errors="coerce").fillna(1e9)
    out = out.sort_values(["event_date", "_sort_unc"], na_position="last")
    out = out.drop_duplicates(subset=["h3_index", "event_date"], keep="first")
    out = out.drop(columns=["_sort_unc"]).reset_index(drop=True)

    logger.info("Cleaned occurrences: %d -> %d rows", initial_n, len(out))
    return out


def run_cleaning(input_path: Path | None = None, output_path: Path | None = None) -> Path:
    paths = ProjectPaths()
    paths.ensure_dirs()
    src = input_path or (paths.raw_occurrences / "mirmir_occurrences_merged.parquet")
    dst = output_path or (paths.interim / "mirmir_occurrences_clean.parquet")
    df = pd.read_parquet(src)
    cleaned = clean_occurrences(df)
    cleaned.to_parquet(dst, index=False)
    logger.info("Saved cleaned occurrences (%d rows) to %s", len(cleaned), dst)
    return dst
