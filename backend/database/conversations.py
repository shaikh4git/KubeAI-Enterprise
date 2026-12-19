
# This module manages conversation and message persistence
# using PostgreSQL.

import uuid

from psycopg2.extras import RealDictCursor

from database.documents import get_connection


CREATE_CONVERSATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

CREATE_MESSAGES_TABLE = """
CREATE TABLE IF NOT EXISTS messages (
    id BIGSERIAL PRIMARY KEY,
    conversation_id UUID NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL
        CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

CREATE_MESSAGES_INDEX = """
CREATE INDEX IF NOT EXISTS idx_messages_conversation_id
ON messages(conversation_id, created_at);
"""


def ensure_conversations_tables():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(CREATE_CONVERSATIONS_TABLE)
            cursor.execute(CREATE_MESSAGES_TABLE)
            cursor.execute(CREATE_MESSAGES_INDEX)

        connection.commit()

    finally:
        connection.close()


def create_conversation(title: str) -> str:
    conversation_id = str(uuid.uuid4())

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO conversations (id, title)
                VALUES (%s, %s)
                """,
                (conversation_id, title[:255]),
            )

        connection.commit()

        return conversation_id

    finally:
        connection.close()


def get_conversation(conversation_id: str):
    connection = get_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT *
                FROM conversations
                WHERE id = %s
                """,
                (conversation_id,),
            )

            row = cursor.fetchone()

            return dict(row) if row else None

    finally:
        connection.close()


def add_message(
    conversation_id: str,
    role: str,
    content: str,
):
    if role not in {"user", "assistant"}:
        raise ValueError("Invalid message role.")

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO messages (
                    conversation_id,
                    role,
                    content
                )
                VALUES (%s, %s, %s)
                """,
                (conversation_id, role, content),
            )

            cursor.execute(
                """
                UPDATE conversations
                SET updated_at = NOW()
                WHERE id = %s
                """,
                (conversation_id,),
            )

        connection.commit()

    finally:
        connection.close()


def get_conversation_messages(conversation_id: str):
    connection = get_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT id, role, content, created_at
                FROM messages
                WHERE conversation_id = %s
                ORDER BY created_at ASC, id ASC
                """,
                (conversation_id,),
            )

            return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def list_conversations(limit: int = 50):
    connection = get_connection()

    try:
        with connection.cursor(
            cursor_factory=RealDictCursor
        ) as cursor:

            cursor.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM conversations
                ORDER BY updated_at DESC
                LIMIT %s
                """,
                (limit,),
            )

            return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()
def delete_conversation(conversation_id: str) -> bool:
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM conversations
                WHERE id = %s
                """,
                (conversation_id,),
            )

            deleted = cursor.rowcount > 0

        connection.commit()

        return deleted

    finally:
        connection.close()