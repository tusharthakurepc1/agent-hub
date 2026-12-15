"""Basic chat agent with short-term memory.

It remembers only the last MEMORY_SIZE messages of each conversation (thread),
so replies use recent context and old messages are dropped.

Run in the terminal:   python agents/basic_agent/agent.py
Run in the dev server: langgraph dev   (the server keeps memory per thread)
"""
from langchain_core.messages import RemoveMessage, SystemMessage
from langgraph.graph import START, MessagesState, StateGraph

from agents.basic_agent.prompt import SYSTEM_PROMPT
from shared.llm import get_llm

MEMORY_SIZE = 10  # messages to keep: 5 user turns + 5 replies


def chat(state: MessagesState) -> dict:
    """Reply using the recent messages, then forget anything older than MEMORY_SIZE."""
    reply = get_llm().invoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])

    messages = [*state["messages"], reply]
    forget = [RemoveMessage(id=m.id) for m in messages[:-MEMORY_SIZE]]
    return {"messages": [reply, *forget]}


builder = StateGraph(MessagesState)
builder.add_node("chat", chat)
builder.add_edge(START, "chat")

# The dev server adds its own memory store, so `graph` is compiled without one.
graph = builder.compile()


if __name__ == "__main__":
    from langgraph.checkpoint.memory import InMemorySaver

    app = builder.compile(checkpointer=InMemorySaver())  # memory lasts while this runs
    config = {"configurable": {"thread_id": "terminal"}}

    print("Chat with the agent. Type 'exit' to quit.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if text.lower() in ("exit", "quit"):
            break
        if not text:
            continue
        result = app.invoke({"messages": [{"role": "user", "content": text}]}, config)
        print("Agent:", result["messages"][-1].content)
