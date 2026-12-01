import numpy as np
import pandas as pd

def quantile_score(
    series: pd.Series,
    bins: int,
    ascending: bool = True,
) -> pd.Series:
    """
    Return integer quantile scores from 1 to `bins`.

    Ties are handled using rank(method='first').
    Missing values remain missing.
    """

    if bins < 1:
        raise ValueError("bins must be at least 1")

    scores = pd.Series(
        pd.NA,
        index=series.index,
        dtype="Int64",
    )

    valid = series.dropna()

    if valid.empty:
        return scores

    ranked = valid.rank(
        method="first",
        ascending=ascending,
    )

    quantiles = pd.qcut(
        ranked,
        q=min(bins, len(ranked)),
        labels=False,
    )

    scores.loc[valid.index] = (
        quantiles.astype(int) + 1
    )

    return scores


def assign_segments(data: pd.DataFrame) -> pd.Series:
    """Assign mutually exclusive business segments."""

    conditions = [
        (
            (data["R_score"] >= 4)
            & (data["F_score"] >= 4)
            & (data["M_score"] >= 4)
        ),
        (
            (data["R_score"] >= 3)
            & (data["F_score"] >= 4)
        ),
        (
            (data["R_score"] >= 4)
            & (data["F_score"] >= 2)
        ),
        (
            (data["R_score"] <= 2)
            & (data["F_score"] >= 3)
        ),
        data["R_score"] == 1,
        (
            (data["R_score"] <= 2)
            & (data["F_score"] <= 2)
        ),
        (
            (data["M_score"] >= 4)
            & (data["R_score"] >= 3)
        ),
        (
            (data["R_score"] >= 4)
            & (data["F_score"] <= 2)
        ),
    ]

    choices = [
        "Champions",
        "Loyal",
        "Potential Loyalists",
        "At Risk",
        "Lost",
        "Hibernating",
        "Big Spenders",
        "New / Developing",
    ]

    return pd.Series(
        np.select(
            conditions,
            choices,
            default="Others",
        ),
        index=data.index,
        name="segment",
    )


def aggregate_daily_sales(
    data: pd.DataFrame,
    keys: list[str],
) -> pd.DataFrame:
    """Aggregate sales by pharmacy, franchise and date."""

    return (
        data.groupby(
            keys + ["purchase_date"],
            as_index=False,
        )
        .agg(
            revenue=("val_net", "sum"),
            quantity=("qty_net", "sum"),
        )
        .sort_values(
            keys + ["purchase_date"]
        )
    )



def calculate_rfm_metrics(
    daily: pd.DataFrame,
    keys: list[str],
    snapshot: pd.Timestamp,
) -> pd.DataFrame:
    """Calculate basic RFM metrics."""

    pair_history = (
        daily.groupby(keys)
        .agg(
            first_purchase=("purchase_date", "min"),
            last_purchase=("purchase_date", "max"),
            frequency=("purchase_date", "nunique"),
            monetary=("revenue", "sum"),
            quantity=("quantity", "sum"),
        )
        .reset_index()
    )

    pair_history["recency"] = (
        snapshot - pair_history["last_purchase"]
    ).dt.days.clip(lower=0)

    pair_history["observation_days"] = (
        snapshot - pair_history["first_purchase"]
    ).dt.days.clip(lower=1)

    pair_history["frequency_monthly"] = (
        pair_history["frequency"]
        / pair_history["observation_days"]
        * 30
    )

    pair_history["monetary_monthly"] = (
        pair_history["monetary"]
        / pair_history["observation_days"]
        * 30
    )

    return pair_history


def calculate_purchase_cycles(
    daily: pd.DataFrame,
    keys: list[str],
    min_purchases: int,
) -> pd.DataFrame:
    """
    Estimate pharmacy-specific and franchise-level
    purchase cycles using median purchase gaps.
    """

    if min_purchases < 2:
        raise ValueError(
            "min_purchases must be at least 2"
        )

    orders = (
        daily[keys + ["purchase_date"]]
        .drop_duplicates()
        .sort_values(
            keys + ["purchase_date"]
        )
        .copy()
    )

    orders["gap_days"] = (
        orders.groupby(keys)["purchase_date"]
        .diff()
        .dt.days
    )

    pair_counts = (
        orders.groupby(keys)["purchase_date"]
        .transform("size")
    )

    gaps = orders.loc[
        (pair_counts >= min_purchases)
        & orders["gap_days"].notna()
    ].copy()

    per_pair = (
        gaps.groupby(keys)["gap_days"]
        .median()
        .rename("median_gap")
        .reset_index()
    )

    franchise_cycle = (
        per_pair.groupby("franchise")["median_gap"]
        .median()
        .rename("franchise_cycle")
        .reset_index()
    )

    return per_pair.merge(
        franchise_cycle,
        on="franchise",
        how="left",
    )


def apply_cycle_fallback(
    rfm: pd.DataFrame,
    cycles: pd.DataFrame,
) -> pd.DataFrame:
    """
    Apply pharmacy-specific, franchise-level,
    and overall purchase-cycle benchmarks.
    """

    rfm = rfm.merge(
        cycles,
        on=["pharmacy_id", "franchise"],
        how="left",
    )

    rfm["expected_cycle"] = np.nan

    rfm["cycle_source"] = "Unavailable"

    pharmacy_mask = rfm["median_gap"].notna()

    rfm.loc[
        pharmacy_mask,
        "expected_cycle",
    ] = rfm.loc[
        pharmacy_mask,
        "median_gap",
    ]

    rfm.loc[
        pharmacy_mask,
        "cycle_source",
    ] = "Pharmacy-specific"

    franchise_mask = (
        rfm["expected_cycle"].isna()
        & rfm["franchise_cycle"].notna()
    )

    rfm.loc[
        franchise_mask,
        "expected_cycle",
    ] = rfm.loc[
        franchise_mask,
        "franchise_cycle",
    ]

    rfm.loc[
        franchise_mask,
        "cycle_source",
    ] = "Franchise benchmark"

    overall_cycle = cycles["median_gap"].median()

    overall_mask = rfm["expected_cycle"].isna()

    if pd.notna(overall_cycle):

        rfm.loc[
            overall_mask,
            "expected_cycle",
        ] = overall_cycle

        rfm.loc[
            overall_mask,
            "cycle_source",
        ] = "Overall benchmark"

    invalid_cycle = rfm["expected_cycle"] <= 0

    rfm.loc[
        invalid_cycle,
        "expected_cycle",
    ] = np.nan

    rfm.loc[
        invalid_cycle,
        "cycle_source",
    ] = "Unavailable"

    return rfm


def calculate_recency_scores(
    rfm: pd.DataFrame,
    overdue_cycle_multiplier: float,
) -> pd.DataFrame:
    """Calculate recency ratio, overdue flag and R score."""

    if overdue_cycle_multiplier <= 0:
        raise ValueError(
            "overdue_cycle_multiplier must be positive"
        )

    rfm = rfm.copy()

    rfm["recency_ratio"] = (
        rfm["recency"]
        / rfm["expected_cycle"]
    )

    rfm["overdue"] = (
        rfm["recency_ratio"]
        > overdue_cycle_multiplier
    ).astype("boolean")

    rfm["R_score"] = pd.cut(
        rfm["recency_ratio"],
        bins=[
            -np.inf,
            0.5,
            1,
            2,
            3,
            np.inf,
        ],
        labels=[5, 4, 3, 2, 1],
    ).astype("Int64")

    return rfm


def calculate_rfm_scores(
    rfm: pd.DataFrame,
    n_score_bins: int,
) -> pd.DataFrame:
    """Calculate F, M scores and RFM segments."""

    rfm = rfm.copy()

    rfm["F_score"] = (
        rfm.groupby(
            "franchise",
            group_keys=False,
        )["frequency_monthly"]
        .apply(
            quantile_score,
            bins=n_score_bins,
        )
        .reindex(rfm.index)
    )

    rfm["M_score"] = (
        rfm.groupby(
            "franchise",
            group_keys=False,
        )["monetary_monthly"]
        .apply(
            quantile_score,
            bins=n_score_bins,
        )
        .reindex(rfm.index)
    )

    complete_scores = (
        rfm[
            ["R_score", "F_score", "M_score"]
        ]
        .notna()
        .all(axis=1)
    )

    rfm["RFM_score"] = (
        rfm[
            ["R_score", "F_score", "M_score"]
        ]
        .sum(
            axis=1,
            min_count=3,
        )
        .astype("Int64")
    )

    rfm["RFM_code"] = (
        rfm["R_score"].astype("string")
        + rfm["F_score"].astype("string")
        + rfm["M_score"].astype("string")
    )

    rfm["segment"] = "Insufficient cycle history"

    if complete_scores.any():

        rfm.loc[
            complete_scores,
            "segment",
        ] = assign_segments(
            rfm.loc[complete_scores]
        )

    return rfm


def calculate_rfm(
    data: pd.DataFrame,
    keys: list[str],
    snapshot: pd.Timestamp,
    min_purchases: int,
    overdue_cycle_multiplier: float,
    n_score_bins: int,
) -> pd.DataFrame:
    """
    Execute the complete RFM calculation pipeline.
    """

    if data.empty:
        raise ValueError("Input sales data is empty")

    required_keys = {
        "pharmacy_id",
        "franchise",
    }

    if not required_keys.issubset(keys):
        raise ValueError(
            "keys must include pharmacy_id and franchise"
        )

    daily = aggregate_daily_sales(
        data=data,
        keys=keys,
    )

    rfm = calculate_rfm_metrics(
        daily=daily,
        keys=keys,
        snapshot=snapshot,
    )

    cycles = calculate_purchase_cycles(
        daily=daily,
        keys=keys,
        min_purchases=min_purchases,
    )


    rfm = apply_cycle_fallback(
        rfm=rfm,
        cycles=cycles,
    )

    rfm = calculate_recency_scores(
        rfm=rfm,
        overdue_cycle_multiplier=overdue_cycle_multiplier,
    )

    rfm = calculate_rfm_scores(
        rfm=rfm,
        n_score_bins=n_score_bins,
    )

    return rfm