"""Assistant: plans, answers and reviews, using the knowledge agent to search documents.

    START → understand ─┬─ needs documents → knowledge_agent ─┬─ tool needed → run_tools ─┐
                        ├─ tool needed ────→ run_tools ───────┼──────────────────────────┤
                        └─ neither ───────────────────────────→ answer ←─────────────────┘
                                                                  ↓
                                                               evaluate ── pass, or 3 attempts used → finalize → END
                                                                  └─ fail → knowledge_agent (new query, more passages)
                                                                            or answer (with feedback)

Run in the terminal:   python -m agents.assistant.agent
Run in the dev server: langgraph dev   (graph "assistant")
"""
from langgraph.graph import END, START, StateGraph

from agents.assistant.state import AssistantState, ChatState
from agents.knowledge_agent.agent import graph as knowledge_agent
from agents.assistant.nodes import MAX_ATTEMPTS, answer, evaluate, finalize, run_tools, understand

AGENT_ID = "assistant"  # used by the API and langgraph.json


# ---------- Routing ----------

def needs_tool(state: AssistantState) -> bool:
    return state.get("tool", "none") != "none" and not state.get("tool_results")


def after_understand(state: AssistantState) -> str:
    if state.get("needs_documents"):
        return "knowledge_agent"
    return "run_tools" if needs_tool(state) else "answer"


def after_knowledge(state: AssistantState) -> str:
    return "run_tools" if needs_tool(state) else "answer"


def after_evaluate(state: AssistantState) -> str:
    """The retry loop: stop on pass or after MAX_ATTEMPTS; otherwise try again."""
    if state.get("verdict") == "pass" or state.get("attempts", 0) >= MAX_ATTEMPTS:
        return "finalize"
    return "knowledge_agent" if state.get("needs_documents") else "answer"


# ---------- Graph ----------

builder = StateGraph(AssistantState, input_schema=ChatState, output_schema=ChatState)
builder.add_node("understand", understand)
builder.add_node("knowledge_agent", knowledge_agent)  # a whole graph used as one step
builder.add_node("run_tools", run_tools)
builder.add_node("answer", answer)
builder.add_node("evaluate", evaluate)
builder.add_node("finalize", finalize)

builder.add_edge(START, "understand")
builder.add_conditional_edges("understand", after_understand, ["knowledge_agent", "run_tools", "answer"])
builder.add_conditional_edges("knowledge_agent", after_knowledge, ["run_tools", "answer"])
builder.add_edge("run_tools", "answer")
builder.add_edge("answer", "evaluate")
builder.add_conditional_edges("evaluate", after_evaluate, ["finalize", "knowledge_agent", "answer"])
builder.add_edge("finalize", END)

# The dev server adds its own memory store, so `graph` is compiled without one.
graph = builder.compile()