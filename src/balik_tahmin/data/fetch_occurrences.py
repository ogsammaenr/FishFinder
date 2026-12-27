"""Fetch marine species occurrences from GBIF (pygbif) and OBIS (pyobis)."""

from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests
from pygbif import occurrences as gbif_occ
from pygbif import species as gbif_species
from pyobis import occurrences as obis_occ

from balik_tahmin.config import (
    BoundingBox,
    ProjectPaths,
    load_aoi_config,
    load_datasets_config,
    load_regions,
)

logger = logging.getLogger(__name__)

STANDARD_COLUMNS = [
    "source",
    "source_record_id",
    "occurrence_id",
    "query_region",
    "scientific_name",
    "decimal_latitude",
    "decimal_longitude",
    "coordinate_uncertainty_m",
    "event_date",
    "year",
    "month",
    "day",
    "depth_m",
    "basis_of_record",
    "dataset_name",
    "institution_code",
    "country_code",
    "locality",
    "individual_count",
]


def empty_standard_df() -> pd.DataFrame:
    return pd.DataFrame({col: pd.Series(dtype="object") for col in STANDARD_COLUMNS})


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str):
        return val.strip() == ""
    try:
        return bool(pd.isna(val))
    except (TypeError, ValueError):
        return False


def _to_float(val: Any) -> float:
    if _is_missing(val):
        return np.nan
    try:
        return float(val)
    except (TypeError, ValueError):
        return np.nan


def _to_int_or_na(val: Any) -> Any:
    if _is_missing(val):
        return pd.NA
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return pd.NA


def _extract_iso_date(raw_date: Any, year: Any = None, month: Any = None, day: Any = None) -> str | None:
    """Normalize eventDate / date fields to YYYY-MM-DD when possible."""
    if not _is_missing(raw_date):
        s = str(raw_date).strip()
        if s:
            # Handle date intervals like "2020-05-01/2020-05-03" -> take start date
            if "/" in s:
                s = s.split("/", 1)[0].strip()
            # Handle numeric epoch milliseconds from OBIS date_mid
            if s.lstrip("-").isdigit() and len(s) >= 10:
                try:
                    ts = int(s)
                    if abs(ts) > 1e11:
                        ts = ts / 1000.0
                    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")
                except (ValueError, OSError, OverflowError):
                    pass
            # Extract YYYY-MM-DD prefix if present
            if len(s) >= 10 and s[4] == "-" and s[7] == "-":
                return s[:10]
            try:
                parsed = pd.to_datetime(s, errors="coerce", utc=True)
                if pd.notna(parsed):
                    return parsed.strftime("%Y-%m-%d")
            except Exception:
                pass

    y = _to_int_or_na(year)
    m = _to_int_or_na(month)
    d = _to_int_or_na(day)
    if pd.notna(y) and pd.notna(m) and pd.notna(d):
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
    if pd.notna(y) and pd.notna(m):
        return f"{int(y):04d}-{int(m):02d}"
    if pd.notna(y):
        return f"{int(y):04d}"
    return None


def _compute_depth(depth: Any, min_depth: Any, max_depth: Any) -> float:
    d = _to_float(depth)
    if not np.isnan(d):
        return d
    dmin = _to_float(min_depth)
    dmax = _to_float(max_depth)
    if not np.isnan(dmin) and not np.isnan(dmax):
        return 0.5 * (dmin + dmax)
    if not np.isnan(dmin):
        return dmin
    return dmax


def _enforce_schema(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        df = empty_standard_df()
    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA
    out = df[STANDARD_COLUMNS].copy()
    for col in (
        "decimal_latitude",
        "decimal_longitude",
        "coordinate_uncertainty_m",
        "depth_m",
        "individual_count",
    ):
        out[col] = pd.to_numeric(out[col], errors="coerce").astype("float64")
    for col in ("year", "month", "day"):
        out[col] = pd.to_numeric(out[col], errors="coerce").astype("Int64")
    for col in (
        "source",
        "source_record_id",
        "occurrence_id",
        "query_region",
        "scientific_name",
        "event_date",
        "basis_of_record",
        "dataset_name",
        "institution_code",
        "country_code",
        "locality",
    ):
        out[col] = out[col].astype("string")
    return out


def resolve_gbif_taxon_key(scientific_name: str) -> str | int | None:
    """Resolve GBIF backbone taxon key across pygbif v0.6 and v0.7+ response schemas."""
    resp = gbif_species.name_backbone(scientificName=scientific_name)
    if not isinstance(resp, dict):
        return None
    usage = resp.get("usage")
    if isinstance(usage, dict) and usage.get("key"):
        return usage["key"]
    return resp.get("usageKey")


def normalize_gbif_records(records: list[dict[str, Any]], region_name: str) -> pd.DataFrame:
    if not records:
        return _enforce_schema(empty_standard_df())

    rows: list[dict[str, Any]] = []
    for rec in records:
        year = _to_int_or_na(rec.get("year"))
        month = _to_int_or_na(rec.get("month"))
        day = _to_int_or_na(rec.get("day"))
        event_date = _extract_iso_date(rec.get("eventDate"), year, month, day)
        rows.append(
            {
                "source": "gbif",
                "source_record_id": str(rec.get("gbifID") or rec.get("key") or ""),
                "occurrence_id": rec.get("occurrenceID"),
                "query_region": region_name,
                "scientific_name": rec.get("species") or rec.get("scientificName"),
                "decimal_latitude": _to_float(rec.get("decimalLatitude")),
                "decimal_longitude": _to_float(rec.get("decimalLongitude")),
                "coordinate_uncertainty_m": _to_float(rec.get("coordinateUncertaintyInMeters")),
                "event_date": event_date,
                "year": year,
                "month": month,
                "day": day,
                "depth_m": _compute_depth(
                    rec.get("depth"),
                    rec.get("minimumDepthInMeters"),
                    rec.get("maximumDepthInMeters"),
                ),
                "basis_of_record": rec.get("basisOfRecord"),
                "dataset_name": rec.get("datasetName") or rec.get("datasetKey"),
                "institution_code": rec.get("institutionCode"),
                "country_code": rec.get("countryCode"),
                "locality": rec.get("locality") or rec.get("waterBody"),
                "individual_count": _to_float(rec.get("individualCount")),
            }
        )
    return _enforce_schema(pd.DataFrame(rows))


def normalize_obis_dataframe(raw_df: pd.DataFrame, region_name: str) -> pd.DataFrame:
    if raw_df is None or raw_df.empty:
        return _enforce_schema(empty_standard_df())

    rows: list[dict[str, Any]] = []
    for rec in raw_df.to_dict(orient="records"):
        year = _to_int_or_na(rec.get("date_year") or rec.get("year"))
        month = _to_int_or_na(rec.get("month"))
        day = _to_int_or_na(rec.get("day"))
        raw_date = rec.get("eventDate")
        if raw_date is None or (isinstance(raw_date, float) and np.isnan(raw_date)):
            raw_date = rec.get("date_mid")
        event_date = _extract_iso_date(raw_date, year, month, day)
        if pd.isna(month) and event_date and len(event_date) >= 7:
            month = _to_int_or_na(event_date[5:7])
        if pd.isna(day) and event_date and len(event_date) >= 10:
            day = _to_int_or_na(event_date[8:10])
        if pd.isna(year) and event_date and len(event_date) >= 4:
            year = _to_int_or_na(event_date[:4])

        rows.append(
            {
                "source": "obis",
                "source_record_id": str(rec.get("id") or ""),
                "occurrence_id": rec.get("occurrenceID"),
                "query_region": region_name,
                "scientific_name": rec.get("species") or rec.get("scientificName"),
                "decimal_latitude": _to_float(rec.get("decimalLatitude")),
                "decimal_longitude": _to_float(rec.get("decimalLongitude")),
                "coordinate_uncertainty_m": _to_float(rec.get("coordinateUncertaintyInMeters")),
                "event_date": event_date,
                "year": year,
                "month": month,
                "day": day,
                "depth_m": _compute_depth(
                    rec.get("depth"),
                    rec.get("minimumDepthInMeters"),
                    rec.get("maximumDepthInMeters"),
                ),
                "basis_of_record": rec.get("basisOfRecord"),
                "dataset_name": rec.get("datasetName") or rec.get("dataset_id"),
                "institution_code": rec.get("institutionCode"),
                "country_code": rec.get("countryCode"),
                "locality": rec.get("locality") or rec.get("waterBody"),
                "individual_count": _to_float(rec.get("individualCount")),
            }
        )
    return _enforce_schema(pd.DataFrame(rows))


def fetch_gbif_region(
    scientific_name: str,
    bbox: BoundingBox,
    taxon_key: str | int | None = None,
    page_size: int = 300,
    max_records: int = 100_000,
    has_geospatial_issue: bool = False,
) -> pd.DataFrame:
    """Paginate through GBIF occurrence search API for a given bounding box."""
    search_kwargs: dict[str, Any] = {
        "hasCoordinate": True,
        "hasGeospatialIssue": has_geospatial_issue,
        "decimalLongitude": f"{bbox.min_lon},{bbox.max_lon}",
        "decimalLatitude": f"{bbox.min_lat},{bbox.max_lat}",
    }
    if taxon_key is not None:
        search_kwargs["taxonKey"] = taxon_key
    else:
        search_kwargs["scientificName"] = scientific_name

    probe = gbif_occ.search(**search_kwargs, limit=0)
    total = int(probe.get("count", 0))
    logger.info("GBIF [%s] total matching records: %d", bbox.name, total)
    if total == 0:
        return _enforce_schema(empty_standard_df())

    target = min(total, max_records)
    offsets = list(range(0, target, page_size))

    def _fetch_page(page_offset: int) -> list[dict[str, Any]]:
        batch_limit = min(page_size, target - page_offset)
        for attempt in range(4):
            try:
                resp = gbif_occ.search(**search_kwargs, limit=batch_limit, offset=page_offset)
                return list((resp or {}).get("results", []))
            except Exception as exc:
                if attempt == 3:
                    raise
                wait = 2**attempt
                logger.warning("GBIF retry (%d/3) at offset %d: %s", attempt + 1, page_offset, exc)
                time.sleep(wait)
        return []

    records: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for batch in pool.map(_fetch_page, offsets):
            records.extend(batch)

    logger.info("GBIF [%s] fetched %d records", bbox.name, len(records))
    return normalize_gbif_records(records, region_name=bbox.name)


def fetch_obis_region(
    scientific_name: str,
    bbox: BoundingBox,
    timeout_s: int = 60,
) -> pd.DataFrame:
    """Fetch all OBIS occurrences in a bounding box using pyobis (with zero-count precheck)."""
    wkt = bbox.to_wkt_polygon()
    probe = requests.get(
        "https://api.obis.org/v3/occurrence",
        params={"scientificname": scientific_name, "geometry": wkt, "size": 1},
        timeout=timeout_s,
    )
    probe.raise_for_status()
    total = int(probe.json().get("total", 0))
    logger.info("OBIS [%s] total matching records: %d", bbox.name, total)
    if total == 0:
        return _enforce_schema(empty_standard_df())

    query = obis_occ.search(scientificname=scientific_name, geometry=wkt)
    raw_df = query.execute()
    if raw_df is None or len(raw_df) == 0:
        return _enforce_schema(empty_standard_df())

    logger.info("OBIS [%s] fetched %d records", bbox.name, len(raw_df))
    return normalize_obis_dataframe(raw_df, region_name=bbox.name)


def merge_and_deduplicate_occurrences(
    frames: list[pd.DataFrame],
    regions: dict[str, BoundingBox],
) -> pd.DataFrame:
    """Combine GBIF & OBIS frames, aggregate matched regions, and deduplicate exact duplicates."""
    non_empty = [df for df in frames if df is not None and not df.empty]
    if not non_empty:
        return _enforce_schema(empty_standard_df())

    combined = pd.concat(non_empty, ignore_index=True)

    # First deduplicate identical (source, source_record_id) caused by overlapping region boxes
    # while preserving all matched query regions as a sorted comma-separated string.
    region_map = (
        combined.groupby(["source", "source_record_id"], dropna=False)["query_region"]
        .apply(lambda s: ",".join(sorted({str(v) for v in s.dropna()})))
        .rename("matched_regions")
        .reset_index()
    )
    dedup = combined.drop_duplicates(subset=["source", "source_record_id"], keep="first").copy()
    dedup = dedup.merge(region_map, on=["source", "source_record_id"], how="left")

    # Cross-source deduplication: when GBIF & OBIS contain the exact same non-empty occurrence_id,
    # keep the row with better metadata (preferring explicit event_date & depth_m).
    dedup["_has_date"] = dedup["event_date"].notna().astype(int)
    dedup["_has_depth"] = dedup["depth_m"].notna().astype(int)
    dedup = dedup.sort_values(["_has_date", "_has_depth", "source"], ascending=[False, False, True])

    has_occ_id = dedup["occurrence_id"].notna() & (dedup["occurrence_id"].str.strip() != "")
    with_id = dedup[has_occ_id].drop_duplicates(subset=["occurrence_id"], keep="first")
    without_id = dedup[~has_occ_id]
    dedup = pd.concat([with_id, without_id], ignore_index=True)

    # Secondary cross-source dedup on identical rounded coordinate + exact date + species
    dedup["_lat_r"] = dedup["decimal_latitude"].round(5)
    dedup["_lon_r"] = dedup["decimal_longitude"].round(5)
    has_exact_date = dedup["event_date"].notna() & (dedup["event_date"].str.len() >= 10)
    dated = dedup[has_exact_date].drop_duplicates(subset=["_lat_r", "_lon_r", "event_date"], keep="first")
    undated = dedup[~has_exact_date]
    merged = pd.concat([dated, undated], ignore_index=True)
    merged = merged.drop(columns=["_has_date", "_has_depth", "_lat_r", "_lon_r"])

    # Tag whether each coordinate falls inside the target Turkish Aegean & Mediterranean prediction AOI
    pred_region_name = load_aoi_config().get("prediction_region", "aegean_med_tr")
    pred_bbox = regions.get(pred_region_name)
    if pred_bbox is not None:
        merged["in_prediction_aoi"] = (
            merged["decimal_longitude"].between(pred_bbox.min_lon, pred_bbox.max_lon)
            & merged["decimal_latitude"].between(pred_bbox.min_lat, pred_bbox.max_lat)
        )
    else:
        merged["in_prediction_aoi"] = False

    return merged.reset_index(drop=True)


def fetch_all_occurrences(
    region_names: list[str] | None = None,
    sources: list[str] | None = None,
) -> dict[str, Any]:
    """Fetch GBIF and OBIS occurrences for requested regions and write Parquet + JSON summary."""
    paths = ProjectPaths()
    paths.ensure_dirs()

    aoi_cfg = load_aoi_config()
    ds_cfg = load_datasets_config()
    regions = load_regions()

    scientific_name = ds_cfg["species"]["scientific_name"]
    selected_regions = region_names or aoi_cfg["default_fetch_regions"]
    selected_sources = sources or ds_cfg["occurrences"]["sources"]

    gbif_cfg = ds_cfg["occurrences"]["gbif"]
    obis_cfg = ds_cfg["occurrences"]["obis"]

    taxon_key = None
    if "gbif" in selected_sources:
        taxon_key = resolve_gbif_taxon_key(scientific_name)
        logger.info("Resolved GBIF taxon key for '%s': %s", scientific_name, taxon_key)

    frames: list[pd.DataFrame] = []
    per_source_region: dict[str, dict[str, int]] = {}

    for reg_name in selected_regions:
        if reg_name not in regions:
            raise KeyError(f"Unknown region '{reg_name}'. Available: {list(regions.keys())}")
        bbox = regions[reg_name]
        per_source_region[reg_name] = {}

        if "gbif" in selected_sources:
            df_gbif = fetch_gbif_region(
                scientific_name=scientific_name,
                bbox=bbox,
                taxon_key=taxon_key,
                page_size=int(gbif_cfg.get("page_size", 300)),
                max_records=int(gbif_cfg.get("max_records_per_region", 100_000)),
                has_geospatial_issue=bool(gbif_cfg.get("has_geospatial_issue", False)),
            )
            out_path = paths.raw_occurrences / f"gbif_{reg_name}.parquet"
            df_gbif.to_parquet(out_path, index=False)
            per_source_region[reg_name]["gbif"] = len(df_gbif)
            frames.append(df_gbif)

        if "obis" in selected_sources:
            df_obis = fetch_obis_region(
                scientific_name=scientific_name,
                bbox=bbox,
                timeout_s=int(obis_cfg.get("request_timeout_s", 60)),
            )
            out_path = paths.raw_occurrences / f"obis_{reg_name}.parquet"
            df_obis.to_parquet(out_path, index=False)
            per_source_region[reg_name]["obis"] = len(df_obis)
            frames.append(df_obis)

    raw_all = pd.concat([f for f in frames if not f.empty], ignore_index=True) if any(not f.empty for f in frames) else _enforce_schema(empty_standard_df())
    raw_all_path = paths.raw_occurrences / "mirmir_occurrences_raw_all.parquet"
    raw_all.to_parquet(raw_all_path, index=False)

    merged = merge_and_deduplicate_occurrences(frames, regions=regions)
    merged_path = paths.raw_occurrences / "mirmir_occurrences_merged.parquet"
    merged.to_parquet(merged_path, index=False)

    valid_years = merged["year"].dropna() if not merged.empty else pd.Series(dtype="Int64")
    exact_dates = int((merged["event_date"].notna() & (merged["event_date"].str.len() >= 10)).sum()) if not merged.empty else 0

    summary = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "species": scientific_name,
        "gbif_taxon_key": taxon_key,
        "regions_requested": selected_regions,
        "per_region_counts": per_source_region,
        "raw_total_rows": int(len(raw_all)),
        "merged_dedup_rows": int(len(merged)),
        "merged_by_source": merged["source"].value_counts().to_dict() if not merged.empty else {},
        "merged_in_aegean_med_tr": int(merged["in_prediction_aoi"].sum()) if not merged.empty else 0,
        "records_with_exact_date": exact_dates,
        "records_with_depth": int(merged["depth_m"].notna().sum()) if not merged.empty else 0,
        "year_min": int(valid_years.min()) if len(valid_years) > 0 else None,
        "year_max": int(valid_years.max()) if len(valid_years) > 0 else None,
        "files": {
            "raw_all": str(raw_all_path),
            "merged": str(merged_path),
        },
    }

    summary_path = paths.raw_occurrences / "fetch_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Saved occurrence summary to %s", summary_path)
    return summary
