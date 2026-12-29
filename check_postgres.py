
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

print("Starting PostgreSQL connection test...")

# Load .env from project root
ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=True)

database_url = os.getenv("DATABASE_URL")

if not database_url:
    print("ERROR: DATABASE_URL not found in .env")
    raise SystemExit(1)

try:
    print("Connecting to PostgreSQL...")

    engine = create_engine(database_url)

    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    current_database(),
                    current_user,
                    inet_server_port()
            """)
        )

        database, username, port = result.fetchone()

        print("\nSUCCESS: PostgreSQL connected!")
        print("Database:", database)
        print("Username:", username)
        print("Port:", port)

    engine.dispose()

except Exception as error:
    print("\nPOSTGRESQL CONNECTION FAILED")
    print("Error:", str(error))
