"""Copernicus Marine data downloader (Stage 2)."""

from __future__ import annotations

import logging
from pathlib import Path

from balik_tahmin.config import BoundingBox, ProjectPaths, check_credentials

logger = logging.getLogger(__name__)


def fetch_copernicus_subset(
    dataset_id: str,
    variables: list[str],
    bbox: BoundingBox,
    start_datetime: str,
    end_datetime: str,
    output_filename: str,
    minimum_depth: float | None = None,
    maximum_depth: float | None = None,
) -> Path:
    """Download a NetCDF subset from Copernicus Marine using environment credentials."""
    creds = check_credentials()
    if not (creds["copernicus_username"] and creds["copernicus_password"]):
        raise EnvironmentError(
            "COPERNICUSMARINE_SERVICE_USERNAME and COPERNICUSMARINE_SERVICE_PASSWORD must be set."
        )

    import copernicusmarine

    paths = ProjectPaths()
    paths.ensure_dirs()

    kwargs: dict[str, object] = {
        "dataset_id": dataset_id,
        "variables": variables,
        "minimum_longitude": bbox.min_lon,
        "maximum_longitude": bbox.max_lon,
        "minimum_latitude": bbox.min_lat,
        "maximum_latitude": bbox.max_lat,
        "start_datetime": start_datetime,
        "end_datetime": end_datetime,
        "output_directory": str(paths.raw_copernicus),
        "output_filename": output_filename,
        "overwrite": True,
    }
    if minimum_depth is not None:
        kwargs["minimum_depth"] = minimum_depth
    if maximum_depth is not None:
        kwargs["maximum_depth"] = maximum_depth

    logger.info("Downloading Copernicus dataset %s (%s)...", dataset_id, variables)
    result = copernicusmarine.subset(**kwargs)
    return Path(result.file_path)
