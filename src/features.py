"""Build deterministic SQL features and export the saved modeling cohort."""

import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import pandas as pd

from src.data_prep import DB_PATH, ROOT

QUERY_PATH = ROOT / "sql/02_customer_features.sql"
SPLIT_PATH = ROOT / "data/processed/customer_split.csv"
OUTPUT_PATH = ROOT / "data/processed/customer_features.csv"
FEATURE_COLUMNS = [
    "tenure_bucket", "num_subscribed_services", "avg_monthly_spend",
    "has_support_services", "contract_risk", "monthly_to_average_ratio",
]


def build_features(db_path=DB_PATH, split_path=SPLIT_PATH):
    """Run row-level SQL and attach the existing split by customer ID."""
    uri = f"{Path(db_path).resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        features = pd.read_sql_query(QUERY_PATH.read_text(encoding="utf-8"), database)
    split = pd.read_csv(split_path, dtype={"customerID": "str", "split": "str"})
    for name, frame in [("features", features), ("split", split)]:
        if frame.empty or frame["customerID"].isna().any() or frame["customerID"].duplicated().any():
            raise ValueError(f"The {name} data must have unique, nonmissing customer IDs.")
    if not split["split"].isin(["train", "test"]).all():
        raise ValueError("Split assignments must be train or test.")
    if set(features["customerID"]) != set(split["customerID"]):
        raise ValueError("Feature customers differ from the saved split. Check the source data.")
    numeric = features.select_dtypes(include="number")
    if np.isinf(numeric.to_numpy()).any():
        raise ValueError("Features contain an infinite numeric value.")
    return features.merge(
        split[["customerID", "split"]], on="customerID", how="left", validate="one_to_one"
    )


def engineer_customer(attributes):
    """Apply the training SQL to one raw customer for dashboard inference."""
    with closing(sqlite3.connect(":memory:")) as database:
        pd.DataFrame([attributes]).to_sql("customers", database, index=False)
        return pd.read_sql_query(QUERY_PATH.read_text(encoding="utf-8"), database)


def export_features(features, path=OUTPUT_PATH):
    """Replace a complete CSV only after the new file has been written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=path.parent, suffix=".tmp", delete=False
    ) as temporary:
        temp_path = Path(temporary.name)
        try:
            features.to_csv(temporary, index=False, lineterminator="\n")
        except Exception:
            temporary.close()
            temp_path.unlink(missing_ok=True)
            raise
    try:
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def main():
    features = build_features()
    export_features(features)
    print(f"Exported {len(features):,} customers and {len(features.columns)} columns.")
    print(f"Saved to {OUTPUT_PATH}")
    print(features["split"].value_counts().to_string())
    print("\nMissing values in the six engineered features")
    print(features[FEATURE_COLUMNS].isna().sum().to_string())


if __name__ == "__main__":
    main()
