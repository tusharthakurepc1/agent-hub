"""Short-term memory: keep only the most recent messages of a conversation."""
from langchain_core.messages import HumanMessage, RemoveMessage


def forget_old(messages: list, keep: int, adding: int = 1) -> list[RemoveMessage]:
    """Return RemoveMessage entries that trim the conversation to about `keep` messages.

    adding: how many messages are about to be added (e.g. 1 for the final reply).
    The kept part always starts at a user message, so a tool result is never kept
    without the tool call it answers (most providers reject that).
    """
    cut = len(messages) + adding - keep
    user_turns = [i for i, m in enumerate(messages) if isinstance(m, HumanMessage)]
    keep_from = next((i for i in user_turns if i >= cut), user_turns[-1] if user_turns else 0)
    return [RemoveMessage(id=m.id) for m in messages[:keep_from]]
