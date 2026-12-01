"""Stations are found by their index, because names and ids are not unique."""

import numpy as np
import pandas as pd
import xarray as xr

from cht_tide.tide_stations import TideStationsDataset


def _dataset() -> TideStationsDataset:
    """Three stations, two of them with the same name and id, without files."""
    ds = TideStationsDataset.__new__(TideStationsDataset)
    ds.name = "test"
    ds.is_read = True
    ds.components = ["M2", "S2"]
    ds.station = [
        {"name": "GEORGETOWN", "id": "1", "lon": -79.3, "lat": 33.4},
        {"name": "OTHER", "id": "2", "lon": 0.0, "lat": 50.0},
        {"name": "GEORGETOWN", "id": "1", "lon": -58.2, "lat": 6.8},
    ]
    # amplitude of M2: 1.0, 2.0 and 3.0 m
    ds.data = xr.Dataset(
        {
            "amplitude": (
                ("component", "station"),
                np.array([[1.0, 2.0, 3.0], [0.1, 0.2, 0.3]]),
            ),
            "phase": (
                ("component", "station"),
                np.array([[10.0, 20.0, 30.0], [0.0, 0.0, 0.0]]),
            ),
        }
    )
    return ds


def test_get_components_by_index():
    ds = _dataset()
    assert ds.get_components(index=0).loc["M2", "amplitude"] == 1.0
    assert ds.get_components(index=2).loc["M2", "amplitude"] == 3.0
    # by name the second GEORGETOWN cannot be reached
    assert ds.get_components(name="GEORGETOWN").loc["M2", "amplitude"] == 1.0
    assert ds.get_components(id="2").loc["M2", "amplitude"] == 2.0
    # the index wins when both are given, and an index outside the list finds nothing
    assert ds.get_components(name="OTHER", index=2).loc["M2", "amplitude"] == 3.0
    assert ds.get_components(index=3) is None
    assert ds.get_components(index=-1) is None


def test_predict_by_index():
    ds = _dataset()
    period = dict(start="2026-01-01", end="2026-01-03", dt=600.0)
    first = ds.predict(index=0, **period)
    third = ds.predict(index=2, **period)
    by_name = ds.predict(name="GEORGETOWN", **period)
    assert isinstance(first, (pd.DataFrame, pd.Series))
    amplitude = lambda p: float(np.nanmax(np.abs(np.asarray(p, dtype=float))))  # noqa: E731
    assert amplitude(third) > 2.5 > amplitude(first)
    assert amplitude(by_name) == amplitude(first)
    assert ds.predict(index=5, **period) is None
