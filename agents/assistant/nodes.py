"""Assistant steps: understand the question, pick tools, answer and review.

Each function is a LangGraph node: it reads the shared AssistantState and returns
the fields it changes. The assistant graph (agents/assistant/agent.py) wires them up.

Tools are chosen by the model in a structured plan, then run here in code by calling
shared/calculator.py and shared/current_datetime.py directly. That is
more reliable for small models than letting them emit tool calls themselves.
"""
import logging
import re
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from agents.assistant.prompts import ANSWER_PROMPT, EVALUATE_PROMPT, RETRY_NOTE, UNDERSTAND_PROMPT
from agents.assistant.state import AssistantState
from agents.knowledge_agent.knowledge import format_passages
from shared.calculator import calculate
from shared.current_datetime import now_text
from shared.llm import get_llm
from shared.memory import forget_old

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3    # answers per turn, including retries
MEMORY_SIZE = 10    # conversation messages kept between turns
FIRST_TOP_N = 5     # passages on the first search
TOP_N_STEP = 4      # extra passages on each retry


class Plan(BaseModel):
    question: str = Field(description="The latest message as a complete, standalone question")
    needs_documents: bool = Field(description="True if the answer could be in the user's own documents")
    search_query: str = Field(description="2 to 6 keywords to search the documents with")
    tool: Literal["none", "calculator", "get_current_datetime"] = "none"
    tool_input: str = Field(default="", description="For the calculator: only the math expression")


class Review(BaseModel):
    verdict: Literal["pass", "fail"]
    feedback: str = Field(default="", description="On fail: what to fix")
    better_search_query: str = Field(default="", description="On fail: other keywords to search the documents with")


# Backup rules for tool selection, for when a small model's plan misses an obvious tool.
MATH = re.compile(r"\d[\d\s.]*[-+*/x×÷^%][\d\s.()+\-*/x×÷^%]*\d")
MATH_WORDS = re.compile(r"\b(what is|what's|calculate|compute|solve|how much|minus)\b|=", re.I)
TIME_WORDS = re.compile(r"\b(what time|current time|time is it|today'?s date|what date|what day|date today|day is it)\b", re.I)


def _detect_tool(text: str) -> tuple[str, str]:
    """Return (tool, tool_input) when the message obviously needs a tool, else ("none", "")."""
    match = MATH.search(text)
    # A lone "-" is often a range ("2024 - 2025"), so it counts only with a math word.
    if match and (re.search(r"[+*/x×÷^%]", match.group()) or MATH_WORDS.search(text)):
        expression = match.group().replace("x", "*").replace("×", "*").replace("÷", "/").replace("^", "**")
        return "calculator", expression.strip()
    if TIME_WORDS.search(text):
        return "get_current_datetime", ""
    return "none", ""


def _latest_user_text(state: AssistantState) -> str:
    users = [m for m in state.get("messages", []) if isinstance(m, HumanMessage)]
    return str(users[-1].content) if users else ""


def _context(state: AssistantState) -> dict:
    return {
        "question": state.get("question", ""),
        "passages": format_passages(state.get("passages", [])) if state.get("needs_documents") else "Not searched.",
        "tool_results": "\n".join(state.get("tool_results", [])) or "None.",
    }


# ---------- Nodes ----------

def understand(state: AssistantState) -> dict:
    """Read the conversation and plan: standalone question, document search, tool. Resets the turn."""
    latest = _latest_user_text(state)
    try:
        planner = get_llm().with_structured_output(Plan)
        plan = planner.invoke([SystemMessage(UNDERSTAND_PROMPT), *state["messages"]])
    except Exception as exc:  # a broken plan shouldn't stop the turn: search with the raw message
        logger.warning("understand failed, using fallback plan: %s", exc)
        plan = Plan(question=latest, needs_documents=True, search_query=latest)

    tool, tool_input = plan.tool, plan.tool_input
    if tool == "none":  # the model may miss an obvious tool: fall back to the rules
        tool, tool_input = _detect_tool(latest)

    return {
        "question": plan.question.strip() or latest,
        "needs_documents": plan.needs_documents,
        "search_query": plan.search_query.strip() or latest,
        "top_n": FIRST_TOP_N,
        "tool": tool,
        "tool_input": tool_input,
        # reset everything from the previous turn
        "passages": [],
        "tool_results": [],
        "draft": "",
        "feedback": "",
        "verdict": "",
        "attempts": 0,
    }


def run_tools(state: AssistantState) -> dict:
    """Run the tool chosen in the plan."""
    name = state.get("tool", "none")
    if name == "calculator":
        expression = state.get("tool_input") or state.get("question", "")
        try:
            result = str(calculate(expression))
        except Exception as exc:  # the answer step sees the error and can say so
            result = f"Error: could not calculate: {exc}"
        return {"tool_results": [f"calculator({expression!r}) = {result}"]}
    if name == "get_current_datetime":
        return {"tool_results": [f"current date and time: {now_text()}"]}
    return {"tool_results": []}


def answer(state: AssistantState) -> dict:
    """Write a candidate answer from the passages, tool results and conversation."""
    retry = ""
    if state.get("feedback"):
        retry = RETRY_NOTE.format(draft=state.get("draft", ""), feedback=state["feedback"])
    system = ANSWER_PROMPT.format(**_context(state), retry=retry)

    reply = get_llm().invoke([SystemMessage(system), *state["messages"]])
    return {"draft": str(reply.text).strip()}


def evaluate(state: AssistantState) -> dict:
    """Review the draft. On fail, give feedback and widen the next search."""
    attempts = state.get("attempts", 0) + 1
    draft = state.get("draft", "")

    if not draft:
        review = Review(verdict="fail", feedback="The answer was empty. Answer the question.")
    elif not state.get("needs_documents"):
        # Math, time and general answers have no passages to check against, and a
        # small reviewer then rejects correct answers. Only document answers get reviewed.
        review = Review(verdict="pass")
    else:
        try:
            reviewer = get_llm().with_structured_output(Review)
            review = reviewer.invoke(EVALUATE_PROMPT.format(**_context(state), draft=draft))
        except Exception as exc:  # if the reviewer breaks, don't burn retries on it
            logger.warning("evaluate failed, accepting the draft: %s", exc)
            review = Review(verdict="pass")

    update = {"attempts": attempts, "verdict": review.verdict, "feedback": review.feedback}
    if review.verdict == "fail":
        update["search_query"] = review.better_search_query.strip() or state.get("search_query", "")
        update["top_n"] = state.get("top_n", FIRST_TOP_N) + TOP_N_STEP
    return update


def finalize(state: AssistantState) -> dict:
    """Send the answer and trim the conversation to MEMORY_SIZE."""
    final = state.get("draft") or "Sorry, I couldn't produce an answer."
    if state.get("verdict") != "pass":
        final += f"\n\n(Note: this answer did not pass review after {MAX_ATTEMPTS} attempts.)"
    return {"messages": [AIMessage(final), *forget_old(state["messages"], MEMORY_SIZE)]}
