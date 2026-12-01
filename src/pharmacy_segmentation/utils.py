import pandas as pd


def get_snapshot_date() -> pd.Timestamp:
    """Return the current UTC date as a timezone-naive timestamp."""

    return (
        pd.Timestamp.now(tz="UTC")
        .normalize()
        .tz_localize(None)
    )