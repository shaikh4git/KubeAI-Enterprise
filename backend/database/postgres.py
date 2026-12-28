# This file is part of the backend services for interacting with the PostgreSQL database.
import psycopg2

from config import settings


def check_postgres() -> dict:
    connection = None

    try:
        connection = psycopg2.connect(
            settings.DATABASE_URL,
            connect_timeout=3,
        )

        with connection.cursor() as cursor:
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]

        return {
            "status": "connected",
            "database": "postgres",
            "version": version,
        }

    finally:
        if connection:
            connection.close()