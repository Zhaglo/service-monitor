import os

from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import URL


def get_database_url() -> URL:
    load_dotenv(Path(__file__).resolve().parents[2] / '.env')

    database_url = URL.create(
        drivername='postgresql+psycopg',
        username='monitor',
        password=os.environ['POSTGRES_PASSWORD'],
        host='127.0.0.1',
        port=5433,
        database='monitor',
    )

    return database_url
