"""Pseudo-absence / target-group background sampling (Stage 2)."""

from __future__ import annotations

import pandas as pd


def generate_pseudo_absences(
    presences: pd.DataFrame,
    target_group: pd.DataFrame | None = None,
    ratio: float = 3.0,
) -> pd.DataFrame:
    """Generate bias-corrected background / pseudo-absence samples.

    Planned implementation:
    - Combine target-group coastal Sparidae records (observer-bias control)
      with depth-constrained marine grid samples (0-150 m).
    - Enforce minimum spatial/temporal separation from positive observations.
    """
    raise NotImplementedError(
        "Pseudo-absence generation will be implemented after Copernicus bathymetry/mask setup."
    )
