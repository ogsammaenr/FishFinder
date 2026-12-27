"""Unit tests for config loading, occurrence normalization, deduplication, and cleaning."""

from __future__ import annotations

import unittest

import pandas as pd

from balik_tahmin.config import load_regions
from balik_tahmin.data.clean_occurrences import clean_occurrences
from balik_tahmin.data.fetch_occurrences import (
    merge_and_deduplicate_occurrences,
    normalize_gbif_records,
    normalize_obis_dataframe,
)


def test_regions_loaded_and_wkt_valid() -> None:
    regions = load_regions()
    for name in ("mediterranean", "eastern_pacific", "eastern_atlantic", "aegean_med_tr"):
        assert name in regions
        wkt = regions[name].to_wkt_polygon()
        assert wkt.startswith("POLYGON((") and wkt.endswith("))")


def test_gbif_and_obis_deduplication_preserves_regions() -> None:
    regions = load_regions()
    gbif_df = normalize_gbif_records(
        [
            {
                "gbifID": "101",
                "occurrenceID": "urn:shared:1",
                "species": "Lithognathus mormyrus",
                "decimalLatitude": 38.42,
                "decimalLongitude": 27.14,
                "eventDate": "2023-07-15T10:00:00Z",
                "year": 2023,
                "month": 7,
                "day": 15,
                "depth": 8.0,
            }
        ],
        region_name="mediterranean",
    )
    obis_df = normalize_obis_dataframe(
        pd.DataFrame(
            [
                {
                    "id": "obis-1",
                    "occurrenceID": "urn:shared:1",
                    "species": "Lithognathus mormyrus",
                    "decimalLatitude": 38.42,
                    "decimalLongitude": 27.14,
                    "eventDate": "2023-07-15",
                    "date_year": 2023,
                    "depth": 8.0,
                },
                {
                    "id": "obis-2",
                    "occurrenceID": "urn:unique:2",
                    "species": "Lithognathus mormyrus",
                    "decimalLatitude": 36.85,
                    "decimalLongitude": 30.70,
                    "eventDate": "2024-06-10",
                    "date_year": 2024,
                    "depth": 12.0,
                },
            ]
        ),
        region_name="mediterranean",
    )

    merged = merge_and_deduplicate_occurrences([gbif_df, obis_df], regions=regions)
    assert len(merged) == 2
    assert bool(merged["in_prediction_aoi"].all())


def test_clean_occurrences_drops_zero_island_and_high_uncertainty() -> None:
    df = normalize_gbif_records(
        [
            {
                "gbifID": "1",
                "species": "Lithognathus mormyrus",
                "decimalLatitude": 0.0,
                "decimalLongitude": 0.0,
                "eventDate": "2022-05-01",
                "year": 2022,
            },
            {
                "gbifID": "2",
                "species": "Lithognathus mormyrus",
                "decimalLatitude": 37.0,
                "decimalLongitude": 27.4,
                "coordinateUncertaintyInMeters": 50000.0,
                "eventDate": "2022-05-01",
                "year": 2022,
            },
            {
                "gbifID": "3",
                "species": "Lithognathus mormyrus",
                "decimalLatitude": 37.05,
                "decimalLongitude": 27.42,
                "coordinateUncertaintyInMeters": 250.0,
                "eventDate": "2022-05-02",
                "year": 2022,
            },
        ],
        region_name="mediterranean",
    )
    cleaned = clean_occurrences(df, max_uncertainty_m=10000.0, min_year=1990, h3_resolution=8)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["source_record_id"] == "3"
    assert pd.notna(cleaned.iloc[0]["h3_index"])


def test_missing_dates_and_na_handled_safely() -> None:
    df = normalize_gbif_records(
        [
            {
                "gbifID": "999",
                "species": "Lithognathus mormyrus",
                "decimalLatitude": 38.0,
                "decimalLongitude": 26.5,
                "eventDate": None,
                "year": None,
                "month": None,
                "day": None,
            }
        ],
        region_name="mediterranean",
    )
    assert len(df) == 1
    assert pd.isna(df.iloc[0]["event_date"])
    assert pd.isna(df.iloc[0]["year"])


class TestOccurrences(unittest.TestCase):
    def test_regions(self) -> None:
        test_regions_loaded_and_wkt_valid()

    def test_dedup(self) -> None:
        test_gbif_and_obis_deduplication_preserves_regions()

    def test_cleaning(self) -> None:
        test_clean_occurrences_drops_zero_island_and_high_uncertainty()

    def test_missing_dates(self) -> None:
        test_missing_dates_and_na_handled_safely()


if __name__ == "__main__":
    unittest.main()

