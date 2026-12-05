# Pharmacy Segmentation

A Python project for **pharmacy segmentation using RFM (Recency, Frequency, Monetary) analysis**.

The project extracts pharmacy sales data, calculates customer-level purchasing behavior, derives RFM scores, assigns business segments, and inserts the resulting dataset into an existing ClickHouse table.

## Table of Contents

- [Overview](#overview)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Project](#running-the-project)
- [RFM Methodology](#rfm-methodology)
## Overview

The pipeline performs the following operations:

1. Loads sales data from the configured source.
2. Cleans and validates the input data.
3. Aggregates sales at the pharmacy and franchise level.
4. Calculates RFM metrics:
   - **Recency:** How recently a pharmacy purchased.
   - **Frequency:** How often a pharmacy purchases.
   - **Monetary:** How much a pharmacy spends.
5. Estimates purchasing cycles using historical purchase dates.
6. Calculates RFM scores and assigns segments.
7. Inserts the resulting records into an existing ClickHouse table.

The segmentation process considers purchasing cycles, helping distinguish pharmacies that are overdue relative to their typical purchasing behavior.

## Project Structure

```text
pharmacy-segmentation/
│
├── config/
│   └── config.yml
│
├── notebooks/
│   └── test.ipynb
│
├── src/
│   └── pharmacy_segmentation/
│       ├── __init__.py
│       ├── main.py
│       ├── config.py
│       ├── utils.py
│       │
│       ├── data/
│       │   ├── __init__.py
│       │   ├── connection.py
│       │   ├── loader.py
│       │   └── writer.py
│       │
│       ├── calculations/
│       │   ├── __init__.py
│       │   └── rfm.py
│       │
│       └── sql/
│           ├── __init__.py
│           └── pharmacy_sales.sql
│
├── tests/
│   └── test_rfm.py
│
├── .env
├── .env.example
├── .gitignore
├── pyproject.toml
└── README.md
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `main.py` | Orchestrates the complete pipeline |
| `config.py` | Loads YAML configuration and connection settings |
| `utils.py` | Provides shared utility functions |
| `data/connection.py` | Creates database connections |
| `data/loader.py` | Loads, validates, and cleans sales data |
| `data/writer.py` | Inserts RFM results into ClickHouse |
| `calculations/rfm.py` | Calculates RFM metrics, scores, and segments |
| `sql/pharmacy_sales.sql` | Contains the source sales query |
| `config/config.yml` | Stores business and segmentation parameters |

## How It Works

```text
             Source Database
                    |
                    v
              Load Sales Data
                    |
                    v
             Data Validation
                    |
                    v
           Daily Sales Aggregation
                    |
                    v
              RFM Metrics
                    |
                    v
          Purchasing Cycle Analysis
                    |
                    v
              RFM Scoring
                    |
                    v
            Segment Assignment
                    |
                    v
              ClickHouse
```

## Requirements

- Python 3.10 or newer
- Access to the source database
- Access to a ClickHouse instance
- An existing ClickHouse destination table
- Required database drivers and credentials

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd pharmacy-segmentation
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Linux / macOS**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

Install the project and its dependencies:

```bash
pip install -e .
```

For development dependencies:

```bash
pip install -e ".[dev]"
```

## Configuration

The project uses two configuration sources:

- `config/config.yml` for segmentation parameters.
- `.env` for database connection settings.

### 1. Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

Configure the connection values:

```dotenv
# Source SQL database
SQL_SERVER=your_sql_server
SQL_DATABASE=your_database
SQL_USERNAME=your_username
SQL_PASSWORD=your_password
SQL_DRIVER=ODBC Driver 17 for SQL Server

# ClickHouse
CLICKHOUSE_HOST=your_clickhouse_host
CLICKHOUSE_PORT=8123
CLICKHOUSE_USERNAME=your_username
CLICKHOUSE_PASSWORD=your_password
CLICKHOUSE_DATABASE=your_database
CLICKHOUSE_SECURE=false
```

Use the exact variable names expected by the settings classes in `config.py`. Do not commit `.env` or expose credentials in source control.

### 2. Segmentation Configuration

Edit `config/config.yml`:

```yaml
RFM:
  min_purchase: 3
  overdue_cycle_multiplier: 1.5
  n_score_bins: 5

Group_Keys:
  - pharmacy_id
  - franchise
```

| Parameter | Description |
|---|---|
| `min_purchase` | Minimum number of distinct purchase dates required to estimate a pharmacy-specific purchasing cycle |
| `overdue_cycle_multiplier` | Multiplier applied to the expected purchasing cycle to determine overdue behavior |
| `n_score_bins` | Number of quantile bins used for frequency and monetary scoring |
| `Group_Keys` | Columns defining the pharmacy grouping level |

### 3. Source SQL Query

Update `src/pharmacy_segmentation/sql/pharmacy_sales.sql` with the actual sales extraction query.

The query must return the following columns:

| Column | Description |
|---|---|
| `pharmacy_id` | Unique pharmacy identifier |
| `franchise` | Pharmacy franchise or business group |
| `purchase_date` | Date of purchase |
| `val_net` | Net sales value |
| `qty_net` | Net quantity sold |

Make sure the query returns data at the appropriate transaction or sales-detail level. The Python pipeline handles subsequent aggregation.

## Running the Project

Run the pipeline from the project root:

```bash
python -m pharmacy_segmentation.main
```

If the package is not installed in editable mode, install it first or configure your Python path appropriately.

The main execution flow:

```python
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
    df=rfm,
    table_name="pharmacy_rfm",
    database="your_database",
)
```

Replace `your_database` with the actual destination database.

## RFM Methodology

### 1. Daily Sales Aggregation

Sales are aggregated by the configured grouping keys and purchase date.

For each pharmacy and franchise, the pipeline calculates daily net sales value and quantity.

### 2. RFM Metrics

The pipeline calculates:

| Metric | Calculation |
|---|---|
| Recency | Number of days between the snapshot date and the last purchase date |
| Frequency | Number of distinct purchase dates |
| Monetary | Total net sales value |
| Quantity | Total net quantity sold |

Additional normalized metrics, such as monthly frequency and monthly monetary value, are calculated using the observation period.

### 3. Purchasing Cycle Estimation

The purchasing cycle is estimated using the median number of days between consecutive purchase dates.

The pipeline uses a fallback hierarchy:

1. Pharmacy-specific median purchasing cycle.
2. Franchise-level median purchasing cycle.
3. Overall median purchasing cycle.

This allows pharmacies with insufficient purchase history to receive an estimated cycle based on broader purchasing behavior.

### 4. Recency Scoring

Recency is evaluated relative to the expected purchasing cycle.

The pipeline calculates:

```text
Recency Ratio = Days Since Last Purchase / Expected Purchasing Cycle
```

A lower ratio indicates more recent purchasing behavior relative to the expected cycle.

The ratio is converted into an R score using configured thresholds.

### 5. Frequency and Monetary Scoring

Frequency and monetary values are scored using quantile-based segmentation within each franchise.

This makes scores more comparable among pharmacies operating in similar business contexts.

### 6. RFM Score and Segment Assignment

The pipeline combines the R, F, and M scores to generate:

- Individual R, F, and M scores.
- Combined RFM score.
- RFM code.
- Final business segment.

### 7. RFM Customer Segments

After calculating the R, F, and M scores, each pharmacy is assigned to one of eight business segments based on predefined conditions.

| Segment | Conditions | Description |
| --- | --- | --- |
| Champions | R ≥ 4, F ≥ 4, M ≥ 4 | Pharmacies with recent purchases, high purchase frequency, and high monetary value. |
| Loyal | R ≥ 3, F ≥ 4 | Pharmacies that purchase frequently and demonstrate consistent purchasing behavior. |
| Potential Loyalists | R ≥ 4, F ≥ 2 | Recently active pharmacies with potential to become loyal customers. |
| At Risk | R ≤ 2, F ≥ 3 | Previously frequent purchasers who have not purchased recently and may be at risk of becoming inactive. |
| Lost | R = 1 | Pharmacies with the lowest recency score, indicating very long periods without purchasing. |
| Hibernating | R ≤ 2, F ≤ 2 | Inactive pharmacies with low purchase frequency and poor recent engagement. |
| Big Spenders | M ≥ 4, R ≥ 3 | Pharmacies with high monetary value that have maintained relatively recent purchasing activity. |
| New / Developing | R ≥ 4, F ≤ 2 | Recently active pharmacies with relatively low purchase frequency. |