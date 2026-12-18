"""Keep an older database working after an update, without deleting your data.

`create_all()` only creates tables that are missing; it never adds new columns to a table
that already exists. This adds the few marketplace columns to old SQLite databases.
(A bigger project would use Alembic migrations instead.)
"""
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

NEW_COLUMNS = {
    "products": {"pharmacy_id": "INTEGER REFERENCES pharmacies(id)", "leaflet_text_tr": "TEXT"},
    "orders": {
        "pharmacy_id": "INTEGER REFERENCES pharmacies(id)",
        "commission_rate": "NUMERIC(5, 2)",
        "commission_amount": "NUMERIC(10, 2)",
        "delivery_fee": "NUMERIC(10, 2)",
    },
}


def add_missing_columns(engine: Engine) -> list[str]:
    added = []
    insp = inspect(engine)
    with engine.begin() as conn:
        for table, columns in NEW_COLUMNS.items():
            if not insp.has_table(table):
                continue
            existing = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in columns.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))
                    added.append(f"{table}.{name}")
    return added
