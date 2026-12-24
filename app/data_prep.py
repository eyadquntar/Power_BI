"""Build data/bookings_clean.parquet from the raw Kaggle CSV.

Cleaning is the same as Stage 1 (87,396 rows remain).
Run:  python data_prep.py path/to/hotel_bookings.csv
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent


def build(csv_path):
    df = pd.read_csv(csv_path)
    # Stage 1 cleaning
    df["children"] = df["children"].fillna(0).astype(int)
    df["country"] = df["country"].fillna("Unknown")
    df[["agent", "company"]] = df[["agent", "company"]].fillna(0)
    df = df.drop_duplicates().copy()
    df["arrival_date"] = pd.to_datetime(
        df["arrival_date_year"].astype(str) + "-" + df["arrival_date_month"] + "-"
        + df["arrival_date_day_of_month"].astype(str), format="%Y-%B-%d")

    # Extra columns for the dashboards
    df["nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    df["value"] = df["adr"] * df["nights"]
    df["lead_band"] = pd.cut(df["lead_time"], [-1, 7, 30, 90, 180, 10_000],
                             labels=["0-7 days", "8-30 days", "31-90 days", "91-180 days", "181+ days"]).astype(str)
    df["requests"] = df["total_of_special_requests"].clip(upper=3).map({0: "0", 1: "1", 2: "2", 3: "3+"})
    names = pd.read_csv(HERE / "data" / "countries.csv").rename(columns={"country": "country_name"})
    df = df.merge(names, left_on="country", right_on="country_code", how="left", validate="many_to_one")

    keep = ["hotel", "is_canceled", "lead_time", "lead_band", "arrival_date", "nights", "market_segment",
            "customer_type", "deposit_type", "requests", "adr", "value", "iso3", "country_name", "region"]
    return df[keep].reset_index(drop=True)


if __name__ == "__main__":
    out = build(sys.argv[1])
    out.to_parquet(HERE / "data" / "bookings_clean.parquet", index=False)
    print(f"{len(out):,} rows, {out['is_canceled'].mean():.2%} canceled")
