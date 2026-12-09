import sqlite3
from contextlib import closing

from src.data_prep import DB_PATH, ROOT


def main():
    sql = (ROOT / "sql/01_data_checks.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)) as database:
        for statement in sql.split(";"):
            if statement.strip():
                cursor = database.execute(statement)
                print("\t".join(column[0] for column in cursor.description))
                for row in cursor:
                    print("\t".join(map(str, row)))
                print()


if __name__ == "__main__":
    main()
