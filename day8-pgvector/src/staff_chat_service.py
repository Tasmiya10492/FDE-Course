"""Staff Chat message protection before AI processing."""

from src.rag_service import ask
from src.staff_chat_guard import require_safe_staff_chat_message


def ask_staff_chat(
    message: str,
    user_id: str,
) -> dict:
    """Block sensitive messages before calling the existing RAG service."""
    safe_message = require_safe_staff_chat_message(message)

    return ask(
        question=safe_message,
        tenant_id="tenant_a",
        user_roles=["Employee"],
        limit=5,
        user_id=user_id,
    )
