"""Tools any agent can use. Add a tool in its own file, then import it here.

    from tools import calculator, get_current_datetime
"""
from tools.calculator import calculator
from tools.current_datetime import get_current_datetime
from tools.document_loader import load_document

__all__ = ["calculator", "get_current_datetime", "load_document"]
