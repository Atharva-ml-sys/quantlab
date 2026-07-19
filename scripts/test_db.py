"""Verify that Python can reach the QuantLab database and see the tables."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from quantlab.data.db import get_engine, get_supabase


def main() -> None:
    print("\n--- 1. Raw SQL connection (SQLAlchemy) ---")
    engine = get_engine()
    with engine.connect() as conn:
        version = conn.execute(text("select version()")).scalar_one()
        print(f"✅ Connected to Postgres")
        print(f"   {version[:60]}...")

    print("\n--- 2. Tables exist and are empty ---")
    with engine.connect() as conn:
        for table in ("symbols", "candles"):
            count = conn.execute(
                text(f"select count(*) from {table}")
            ).scalar_one()
            print(f"   {table}: {count} rows")

    print("\n--- 3. Supabase client (REST API) ---")
    sb = get_supabase()
    result = sb.table("symbols").select("*").execute()
    print(f"✅ Supabase client works, symbols returned: {len(result.data)}")

    print("\n✅ Database is reachable and schema is in place.\n")


if __name__ == "__main__":
    main()