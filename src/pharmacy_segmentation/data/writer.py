import pandas as pd

from pharmacy_segmentation.data.connection import get_ch_client


def save_rfm(
    df: pd.DataFrame,
    table_name: str = "pharmacySegmentation",
    database: str = "default",
    batch_size: int = 10_000,
) -> int:
    """Insert RFM results into an existing ClickHouse table."""

    df["franchise_cycle"] = df["franchise_cycle"].fillna(0.0)

    if df.empty:
        print("No data to insert.")
        return 0

    client = get_ch_client()

    columns = df.columns.tolist()

    data = df.astype(object).where(pd.notna(df), None)

    total_inserted = 0

    client.command(f"TRUNCATE TABLE `{database}`.`{table_name}`")    
    for start in range(0, len(data), batch_size):
        batch = list(
            data.iloc[start:start + batch_size]
            .itertuples(index=False, name=None)
        )

        client.insert(
            table=table_name,
            data=batch,
            column_names=columns,
            database=database,
        )

        total_inserted += len(batch)

    print(f"Inserted {total_inserted} rows into {table_name}.")

    return total_inserted
