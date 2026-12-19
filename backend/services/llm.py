# This module communicates with the LLM inference server
# using an OpenAI-compatible API.

from openai import OpenAI
from config import settings


# Initialize the OpenAI-compatible client.
client = OpenAI(
    base_url=settings.LLM_BASE_URL,
    api_key=settings.LLM_API_KEY,
    timeout=120.0,
)


def generate_answer(
    question: str,
    context: str,
    conversation_history: list[dict] | None = None,
    temperature: float = 0.2,
    max_tokens: int = 700,
) -> str:

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not context or not context.strip():
        raise ValueError("Context cannot be empty.")

    # System prompt defines how the LLM should answer.
    system_prompt = """
You are KubeAI Enterprise, an enterprise knowledge assistant.

Answer the user's question using only the information
provided in the retrieved document context.

Instructions:
1. Use the supplied context as your primary and only source
   of factual information.
2. Use conversation history to understand follow-up questions
   and references to earlier messages.
3. Do not treat previous assistant answers as independent
   sources of factual information.
4. Do not invent facts or make unsupported assumptions.
5. If the answer is not available in the retrieved context,
   clearly state that the provided documents do not contain
   sufficient information.
6. Provide clear, accurate and structured answers.
7. Do not mention internal implementation details unless
   they are relevant to the question.
"""

    messages = [
        {
            "role": "system",
            "content": system_prompt,
        }
    ]

    # Include previous conversation messages.
    if conversation_history:

        for message in conversation_history[-10:]:

            role = message.get("role")
            content = message.get("content")

            if role in {"user", "assistant"} and content:
                messages.append({
                    "role": role,
                    "content": content,
                })

    # Add the current question and retrieved document context.
    user_prompt = f"""
Retrieved document context:

{context}

Current user question:

{question}
"""

    messages.append({
        "role": "user",
        "content": user_prompt,
    })

    try:
        response = client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        answer = response.choices[0].message.content

        if not answer:
            raise RuntimeError("The LLM returned an empty response.")

        return answer.strip()

    except Exception as exc:
        raise RuntimeError(
            f"LLM generation failed: {exc}"
        ) from exc
