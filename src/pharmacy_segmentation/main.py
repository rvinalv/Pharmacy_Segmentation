import pandas as pd

from pharmacy_segmentation.config import get_config
from pharmacy_segmentation.data.loader import load_data
from pharmacy_segmentation.calculations.rfm import calculate_rfm
from pharmacy_segmentation.utils import get_snapshot_date
from pharmacy_segmentation.data.writer import save_rfm

def main() -> pd.DataFrame:
    """Run the pharmacy segmentation pipeline."""

    config = get_config()

    data = load_data()

    rfm = calculate_rfm(
        data=data,
        keys=config["Group_Keys"],
        snapshot=get_snapshot_date(),
        min_purchases=config["RFM"]["min_purchase"],
        overdue_cycle_multiplier=config["RFM"][
            "overdue_cycle_multiplier"
        ],
        n_score_bins=config["RFM"]["n_score_bins"],
    )

    save_rfm(
        df=rfm
    )
    return rfm


if __name__ == "__main__":

    result = main()

    print(result.head())

    print("\nSegment distribution:")
    print(result["segment"].value_counts())
    print("\nSnapshot date: ", get_snapshot_date())