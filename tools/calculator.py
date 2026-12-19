"""Tool: safe calculator for arithmetic expressions."""
import ast
import operator

from langchain_core.tools import tool

# Only these operations are allowed, so the calculator can't run arbitrary code.
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _evaluate(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large (max 100)")
        return OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        return OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ValueError("only numbers and + - * / // % ** ( ) are allowed")


@tool
def calculator(expression: str) -> str:
    """Calculate a math expression, e.g. '234 * 19' or '(2 + 3) ** 2'. Use it for any arithmetic."""
    try:
        return str(_evaluate(ast.parse(expression, mode="eval").body))
    except Exception as exc:  # the error goes back to the model so it can fix its input
        return f"Error: could not calculate {expression!r}: {exc}"
