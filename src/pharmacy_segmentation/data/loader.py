from importlib.resources import files

import numpy as np
import pandas as pd

from pharmacy_segmentation.data.connection import get_ch_client


def _read_sql_file(name: str) -> str:

    return (
        files("pharmacy_segmentation.sql")
        .joinpath(name)
        .read_text(encoding="utf-8")
    )


def load_sales() -> pd.DataFrame:
    """Load pharmacy sales from ClickHouse."""

    query = _read_sql_file("pharmacy_sales.sql")

    client = get_ch_client()

    result = client.query(query)

    return pd.DataFrame(
        result.result_rows,
        columns=result.column_names,
    )


def process_data(df: pd.DataFrame) -> pd.DataFrame:
    """Validate and preprocess pharmacy sales data."""

    required_columns = {
        "pharmacy_id",
        "franchise",
        "purchase_date",
        "val_net",
        "qty_net",
    }

    missing_columns = required_columns.difference(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    df = df.copy()

    df["franchise"] = df["franchise"].replace("[NA]", np.nan)

    df = df.dropna(
        subset=[
            "pharmacy_id",
            "franchise",
            "purchase_date",
        ]
    )

    df["pharmacy_id"] = df["pharmacy_id"].astype(str)
    df["franchise"] = df["franchise"].astype(str)

    df["purchase_date"] = pd.to_datetime(
        df["purchase_date"],
        errors="coerce",
    )

    df["val_net"] = pd.to_numeric(
        df["val_net"],
        errors="raise",
    )

    df["qty_net"] = pd.to_numeric(
        df["qty_net"],
        errors="raise",
    )

    df = df.dropna(
        subset=[
            "purchase_date",
            "val_net",
            "qty_net",
        ]
    )

    return df.reset_index(drop=True)


def load_data() -> pd.DataFrame:
    """Load and preprocess pharmacy sales."""

    data = load_sales()

    return process_data(data)