"""
seed_mysql.py: Seeds the MySQL or SQLite database with demo accounts and data.
Usage:
    python seed_mysql.py
"""

import os
import re
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

basedir = Path(__file__).resolve().parent
load_dotenv(basedir / '.env')

def run_sql_seed():
    db_url = os.environ.get('DATABASE_URL')
    if not db_url:
        # Default to local MySQL connection or ask
        db_url = "mysql+pymysql://root:password@localhost:3306/community_food_rescue"
        print(f"DATABASE_URL not set in .env. Attempting MySQL default: {db_url}")

    print(f"Connecting to database: {db_url.split('@')[-1] if '@' in db_url else db_url}")

    try:
        engine = create_engine(db_url, echo=False)
        with engine.connect() as conn:
            print("Successfully connected to MySQL server!")
            
            # Read schema.sql
            sql_file = basedir / "schema.sql"
            with open(sql_file, "r", encoding="utf-8") as f:
                sql_content = f.read()

            # Split statements by semicolon (ignoring comments)
            statements = []
            current = []
            for line in sql_content.splitlines():
                stripped = line.strip()
                if stripped.startswith("--") or not stripped:
                    continue
                current.append(line)
                if stripped.endswith(";"):
                    stmt = "\n".join(current)
                    statements.append(stmt)
                    current = []

            print(f"Executing {len(statements)} schema and seed statements...")
            for stmt in statements:
                if not stmt.strip():
                    continue
                try:
                    conn.execute(text(stmt))
                except Exception as err:
                    # Ignore 'database already exists' or display
                    if "already exists" not in str(err).lower():
                        print(f"Notice during SQL execution: {err}")

            conn.commit()
            print("\n" + "=" * 60)
            print("  MYSQL DATABASE SEEDED SUCCESSFULLY!")
            print("=" * 60)
            print("Demo accounts ready:")
            print("  - Admin:     admin@foodrescue.org     (password: password123)")
            print("  - Donor:     greenbakery@donor.org    (password: password123)")
            print("  - NGO:       hopehaven@ngo.org        (password: password123)")
            print("  - Volunteer: alex.runner@volunteer.org (password: password123)")
            print("=" * 60 + "\n")

    except Exception as e:
        print(f"\n[Error connecting to MySQL]: {e}")
        print("\nIf you are currently using SQLite for local development:")
        print("Run: python seed.py")
        print("To switch to MySQL, set DATABASE_URL in your .env file:")
        print("DATABASE_URL=mysql+pymysql://USERNAME:PASSWORD@localhost:3306/community_food_rescue")

if __name__ == '__main__':
    run_sql_seed()
