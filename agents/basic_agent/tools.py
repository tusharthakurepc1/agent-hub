"""basic-agent's tools: LangChain wrappers the model can call itself (bind_tools + ToolNode).

The logic lives elsewhere; these only describe it to the model and turn errors into text:
    calculator, get_current_datetime -> shared/calculator.py, shared/current_datetime.py
    load_document, knowledge_search  -> agents/knowledge_agent/knowledge.py
"""
from langchain_core.tools import tool

from agents.knowledge_agent import knowledge
from shared.calculator import calculate
from shared.current_datetime import now_text


@tool
def calculator(expression: str) -> str:
    """Calculate a math expression, e.g. '234 * 19' or '(2 + 3) ** 2'. Use it for any arithmetic."""
    try:
        return str(calculate(expression))
    except Exception as exc:  # the error goes back to the model so it can fix its input
        return f"Error: could not calculate {expression!r}: {exc}"


@tool
def get_current_datetime() -> str:
    """Get the current local date and time. Use it for questions about today, the time or the day."""
    return now_text()


@tool
def load_document(file_path: str) -> int:
    """Load a PDF file into the user's knowledge base. Returns how many chunks were added (0 if already loaded)."""
    return knowledge.load_document(file_path)


@tool
def knowledge_search(query: str, top_n: int = 5) -> str:
    """Search the user's own documents (resume, notes) and return the top_n matching passages. Call it first for every question. If nothing relevant is returned, say it was not found in their documents."""
    passages = knowledge.search(query, top_n)
    if not passages:
        return "No results: nothing matched, or no documents are loaded."
    return knowledge.format_passages(passages)


TOOLS = [get_current_datetime, calculator, load_document, knowledge_search]
