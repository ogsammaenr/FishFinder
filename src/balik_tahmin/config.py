"""Project configuration, paths, and environment credential helpers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIGS_DIR = PROJECT_ROOT / "configs"
DATA_DIR = PROJECT_ROOT / "data"


@dataclass(frozen=True)
class BoundingBox:
    """Geographic bounding box in WGS84 degrees."""

    name: str
    description: str
    min_lon: float
    max_lon: float
    min_lat: float
    max_lat: float

    def to_wkt_polygon(self) -> str:
        """Return counter-clockwise WKT POLYGON for OBIS/GBIF spatial queries."""
        return (
            f"POLYGON(({self.min_lon} {self.min_lat}, "
            f"{self.max_lon} {self.min_lat}, "
            f"{self.max_lon} {self.max_lat}, "
            f"{self.min_lon} {self.max_lat}, "
            f"{self.min_lon} {self.min_lat}))"
        )

    def contains(self, lon: float, lat: float) -> bool:
        return self.min_lon <= lon <= self.max_lon and self.min_lat <= lat <= self.max_lat


@dataclass(frozen=True)
class ProjectPaths:
    root: Path = PROJECT_ROOT
    configs: Path = CONFIGS_DIR
    data: Path = DATA_DIR
    raw_occurrences: Path = DATA_DIR / "raw" / "occurrences"
    raw_copernicus: Path = DATA_DIR / "raw" / "copernicus"
    interim: Path = DATA_DIR / "interim"
    processed: Path = DATA_DIR / "processed"
    predictions: Path = DATA_DIR / "predictions"

    def ensure_dirs(self) -> None:
        for path in (
            self.raw_occurrences,
            self.raw_copernicus,
            self.interim,
            self.processed,
            self.predictions,
        ):
            path.mkdir(parents=True, exist_ok=True)


def load_yaml(filename: str) -> dict[str, Any]:
    path = CONFIGS_DIR / filename
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_regions() -> dict[str, BoundingBox]:
    cfg = load_yaml("aoi.yaml")
    regions: dict[str, BoundingBox] = {}
    for name, spec in cfg["regions"].items():
        regions[name] = BoundingBox(
            name=name,
            description=spec.get("description", name),
            min_lon=float(spec["min_lon"]),
            max_lon=float(spec["max_lon"]),
            min_lat=float(spec["min_lat"]),
            max_lat=float(spec["max_lat"]),
        )
    return regions


def load_aoi_config() -> dict[str, Any]:
    return load_yaml("aoi.yaml")


def load_datasets_config() -> dict[str, Any]:
    return load_yaml("datasets.yaml")


def load_train_config() -> dict[str, Any]:
    return load_yaml("train.yaml")


def check_credentials() -> dict[str, bool]:
    """Check whether required environment variables are set (without exposing values)."""
    return {
        "copernicus_username": bool(os.getenv("COPERNICUSMARINE_SERVICE_USERNAME")),
        "copernicus_password": bool(os.getenv("COPERNICUSMARINE_SERVICE_PASSWORD")),
        "gbif_user": bool(os.getenv("GBIF_USER")),
        "gbif_pwd": bool(os.getenv("GBIF_PWD")),
        "gbif_email": bool(os.getenv("GBIF_EMAIL")),
    }
