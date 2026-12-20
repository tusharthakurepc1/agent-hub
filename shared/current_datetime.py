"""Current local date and time. Used by the assistant and by basic-agent's date-time tool."""
from datetime import datetime


def now_text() -> str:
    """The current local date and time as text, e.g. 'Sunday, 20 December 2026, 10:15:00 IST'."""
    return datetime.now().astimezone().strftime("%A, %d %B %Y, %H:%M:%S %Z")
