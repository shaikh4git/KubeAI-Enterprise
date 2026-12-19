# This module implements the KubeAI Enterprise RAG chat API.

import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database.conversations import (
    create_conversation,
    get_conversation,
    add_message,
    get_conversation_messages,
    list_conversations,
    delete_conversation,
)

from services.retriever import retrieve_relevant_chunks
from services.llm import generate_answer


router = APIRouter(prefix="/api/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    conversation_id: uuid.UUID | None = None
    top_k: int = Field(default=5, ge=1, le=20)
    score_threshold: float | None = None


@router.post("/")
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty.",
        )

    # Step 1: Create or retrieve the conversation.

    if request.conversation_id:

        conversation_id = str(request.conversation_id)

        conversation = get_conversation(conversation_id)

        if not conversation:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

        # Load previous messages before saving the new question.
        conversation_history = get_conversation_messages(
            conversation_id
        )

    else:

        conversation_id = create_conversation(
            title=question[:255]
        )

        conversation_history = []

    # Step 2: Save the user's current message.

    add_message(
        conversation_id=conversation_id,
        role="user",
        content=question,
    )

    try:

        # Step 3: Retrieve relevant document chunks.

        chunks = retrieve_relevant_chunks(
            question=question,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
        )

        # Step 4: Build context from retrieved chunks.

        if not chunks:

            answer = (
                "The provided documents do not contain "
                "sufficient information to answer this question."
            )

        else:

            context_parts = []

            for chunk in chunks:

                context_parts.append(
                    f"""
Source: {chunk.get('filename')}
URL: {chunk.get('source_url') or 'Uploaded document'}
Chunk: {chunk.get('chunk_index')}

{chunk.get('text')}
"""
                )

            context = "\n".join(context_parts)

            # Step 5: Generate the answer using local vLLM
            # with previous conversation history.

            answer = generate_answer(
                question=question,
                context=context,
                conversation_history=conversation_history,
            )

        # Step 6: Save the assistant's response.

        add_message(
            conversation_id=conversation_id,
            role="assistant",
            content=answer,
        )

        # Step 7: Format source references.

        sources = [
            {
                "document_id": chunk.get("document_id"),
                "filename": chunk.get("filename"),
                "chunk_index": chunk.get("chunk_index"),
                "score": chunk.get("score"),
                "source_url": chunk.get("source_url"),
            }
            for chunk in chunks
        ]

        return {
            "conversation_id": conversation_id,
            "question": question,
            "answer": answer,
            "sources": sources,
        }

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Chat processing failed: {exc}",
        ) from exc

# List all conversations for the chat history sidebar.

@router.get("/")
def get_chat_conversations(limit: int = 50):

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100.",
        )

    conversations = list_conversations(limit=limit)

    return {
        "total": len(conversations),
        "conversations": [
            {
                "conversation_id": str(conversation["id"]),
                "title": conversation["title"],
                "created_at": conversation["created_at"],
                "updated_at": conversation["updated_at"],
            }
            for conversation in conversations
        ],
    }

# Retrieve an existing conversation and its messages.

@router.get("/{conversation_id}")
def get_chat_history(conversation_id: uuid.UUID):

    conversation = get_conversation(str(conversation_id))

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    messages = get_conversation_messages(
        str(conversation_id)
    )

    return {
        "conversation_id": str(conversation["id"]),
        "title": conversation["title"],
        "created_at": conversation["created_at"],
        "updated_at": conversation["updated_at"],
        "messages": messages,
    }

# Delete a conversation and its associated messages.

@router.delete("/{conversation_id}")
def remove_chat_conversation(conversation_id: uuid.UUID):

    deleted = delete_conversation(
        str(conversation_id)
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found.",
        )

    return {
        "message": "Conversation deleted successfully.",
        "conversation_id": str(conversation_id),
    }