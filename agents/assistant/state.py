"""State shared by the assistant steps and the knowledge agent for one conversation."""
from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class ChatState(TypedDict):
    """What goes in and comes out of the graph: only the conversation.

    Callers (and LangGraph Studio's Chat view) send and receive messages; the
    fields below stay internal to the steps.
    """
    messages: Annotated[list, add_messages]


class AssistantState(TypedDict, total=False):
    # Conversation (short-term memory): kept across turns, trimmed after each answer.
    messages: Annotated[list, add_messages]

    # Set by the "understand" step, once per turn.
    question: str          # the user's message rewritten as a standalone question
    needs_documents: bool  # should the knowledge agent search the user's documents?
    tool: str              # "calculator", "get_current_datetime" or "none"
    tool_input: str        # e.g. the math expression for the calculator
    tool_results: list[str]

    # Read and written by the knowledge agent.
    search_query: str
    top_n: int
    passages: list[dict]

    # The answer and its review.
    draft: str      # the latest candidate answer
    feedback: str   # what the evaluator wants fixed
    verdict: str    # "pass" or "fail"
    attempts: int   # answers written this turn (max 3)
