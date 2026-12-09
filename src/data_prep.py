import csv
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv"
DB_PATH = ROOT / "data/processed/telco_churn.sqlite"
COLUMNS = (
    "customerID", "gender", "SeniorCitizen", "Partner", "Dependents",
    "tenure", "PhoneService", "MultipleLines", "InternetService",
    "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
    "StreamingTV", "StreamingMovies", "Contract", "PaperlessBilling",
    "PaymentMethod", "MonthlyCharges", "TotalCharges", "Churn",
)
TYPES = {
    "SeniorCitizen": "INTEGER NOT NULL CHECK (SeniorCitizen IN (0, 1))",
    "tenure": "INTEGER NOT NULL CHECK (tenure >= 0)",
    "MonthlyCharges": "REAL NOT NULL CHECK (MonthlyCharges >= 0)",
    "TotalCharges": "REAL CHECK (TotalCharges >= 0)",
    "customerID": "TEXT PRIMARY KEY",
    "Churn": "TEXT NOT NULL CHECK (Churn IN ('Yes', 'No'))",
}


def read_customers(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if sorted(reader.fieldnames or []) != sorted(COLUMNS):
            raise ValueError("The CSV headers do not match the Telco dataset.")

        customers = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed CSV row at line {reader.line_num}.")
            customers.append(tuple(row[column].strip() or None for column in COLUMNS))

    if not customers:
        raise ValueError("The CSV has no customer records.")
    return customers


def load_customers(customers, path):
    schema = ", ".join(
        f'"{column}" {TYPES.get(column, "TEXT NOT NULL")}' for column in COLUMNS
    )
    placeholders = ", ".join("?" for _ in COLUMNS)
    path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(path)) as database, database:
        # Keep the previous table intact if any row fails validation.
        database.execute("BEGIN")
        database.execute("DROP TABLE IF EXISTS customers")
        database.execute(f"CREATE TABLE customers ({schema}) STRICT")
        database.executemany(f"INSERT INTO customers VALUES ({placeholders})", customers)
        loaded = database.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if loaded != len(customers):
            raise RuntimeError("SQLite row count differs from the CSV row count.")
    return loaded


if __name__ == "__main__":
    count = load_customers(read_customers(CSV_PATH), DB_PATH)
    print(f"Loaded {count:,} customers into {DB_PATH}")
