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


def _trace(node: str, update: dict) -> str | None:
    """One line describing what a step did, for the terminal."""
    if node == "understand":
        docs = f"search {update['search_query']!r}" if update["needs_documents"] else "no document search"
        tool = f", tool {update['tool']}({update['tool_input']!r})" if update["tool"] != "none" else ""
        return f"[understand] {update['question']!r} → {docs}{tool}"
    if node == "knowledge_agent":
        return f"[knowledge] {len(update.get('passages', []))} passages"
    if node == "run_tools":
        return f"[tools] {'; '.join(update['tool_results']) or 'none'}"
    if node == "evaluate":
        note = f": {update['feedback']}" if update["verdict"] == "fail" and update.get("feedback") else ""
        return f"[evaluate] attempt {update['attempts']}/{MAX_ATTEMPTS} → {update['verdict']}{note}"
    return None


if __name__ == "__main__":
    from langgraph.checkpoint.memory import InMemorySaver

    app = builder.compile(checkpointer=InMemorySaver())  # memory lasts while this runs
    config = {"configurable": {"thread_id": "terminal"}}

    print("Chat with the assistant. Type 'exit' to quit.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if text.lower() in ("exit", "quit"):
            break
        if not text:
            continue
        for chunk in app.stream({"messages": [{"role": "user", "content": text}]}, config, stream_mode="updates"):
            for node, update in chunk.items():
                if line := _trace(node, update or {}):
                    print("  " + line)
        print("Agent:", app.get_state(config).values["messages"][-1].content)
