# This module provides functions to interact with the "documents" table in the PostgreSQL database.
from psycopg2.extras import RealDictCursor

from config import settings


CREATE_DOCUMENTS_TABLE = """
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    content_type VARCHAR(100),
    file_size BIGINT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'processing',
    chunk_count INTEGER NOT NULL DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def get_connection():
    import psycopg2

    return psycopg2.connect(
        settings.DATABASE_URL,
        connect_timeout=5,
    )


def ensure_documents_table():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(CREATE_DOCUMENTS_TABLE)

        connection.commit()

    finally:
        connection.close()


def create_document(
    document_id,
    filename,
    content_type,
    file_size,
    source_url=None,

):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO documents (
                    id,
                    filename,
                    content_type,
                    file_size,
                    status,
                    source_url
                )
                VALUES (%s, %s, %s, %s, 'processing', %s)
                """,
                (
                    document_id,
                    filename,
                    content_type,
                    file_size,
                    source_url
                ),
            )

        connection.commit()

    finally:
        connection.close()


def complete_document(document_id, chunk_count):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE documents
                SET status = 'completed',
                    chunk_count = %s,
                    error_message = NULL,
                    updated_at = NOW()
                WHERE id = %s
                """,
                (chunk_count, document_id),
            )

        connection.commit()

    finally:
        connection.close()


def fail_document(document_id, error_message):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE documents
                SET status = 'failed',
                    error_message = %s,
                    updated_at = NOW()
                WHERE id = %s
                """,
                (error_message[:2000], document_id),
            )

        connection.commit()

    finally:
        connection.close()


def list_documents():
    connection = get_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT *
                FROM documents
                ORDER BY created_at DESC
                """
            )

            return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_document(document_id):
    connection = get_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT *
                FROM documents
                WHERE id = %s
                """,
                (document_id,),
            )

            row = cursor.fetchone()

            return dict(row) if row else None

    finally:
        connection.close()


def delete_document_record(document_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM documents
                WHERE id = %s
                """,
                (document_id,),
            )

            deleted = cursor.rowcount > 0

        connection.commit()

        return deleted

    finally:
        connection.close()

def ensure_source_url_column():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                ALTER TABLE documents
                ADD COLUMN IF NOT EXISTS source_url TEXT;
                """
            )

        connection.commit()

    finally:
        connection.close()