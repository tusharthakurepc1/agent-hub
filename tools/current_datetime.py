"""Tool: current local date and time."""
from datetime import datetime

from langchain_core.tools import tool


@tool
def get_current_datetime() -> str:
    """Get the current local date and time. Use it for questions about today, the time or the day."""
    return datetime.now().astimezone().strftime("%A, %d %B %Y, %H:%M:%S %Z")
