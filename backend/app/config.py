import os

from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import URL


def get_database_url() -> URL:
    load_dotenv(Path(__file__).resolve().parents[2] / '.env')

    database_url = URL.create(
        drivername='postgresql+psycopg',
        username=os.getenv('POSTGRES_USER', 'monitor'),
        password=os.environ['POSTGRES_PASSWORD'],
        host=os.getenv('POSTGRES_HOST', '127.0.0.1'),
        port=int(os.getenv('POSTGRES_PORT', 5433)),
        database=os.getenv('POSTGRES_DB', 'monitor'),
    )

    return database_url
