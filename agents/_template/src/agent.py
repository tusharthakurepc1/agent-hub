"""Template agent. Copy agents/_template to agents/<your-agent> to start.

`graph` is what `langgraph dev` serves (registered in the root langgraph.json).
Keep this agent's code in this file, or in uniquely named modules: every graph
loads into one dev-server process, so two agents each with a `tools.py` would clash.
"""
from datetime import datetime

from langchain.agents import create_agent
from langchain_core.tools import tool

from shared.llm import get_llm

SYSTEM_PROMPT = "You are a helpful assistant. Use tools when they help."


@tool
def get_current_time() -> str:
    """Return the current local date and time."""
    return datetime.now().isoformat(timespec="seconds")


def build_graph(checkpointer=None):
    return create_agent(
        model=get_llm(),
        tools=[get_current_time],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
        name="template",
    )


# No checkpointer here: the LangGraph server provides persistence itself.
graph = build_graph()


if __name__ == "__main__":
    # Local CLI chat with memory saved to a SQLite file.
    import sqlite3

    from langgraph.checkpoint.sqlite import SqliteSaver

    conn = sqlite3.connect("checkpoints.sqlite", check_same_thread=False)
    app = build_graph(checkpointer=SqliteSaver(conn))
    config = {"configurable": {"thread_id": "cli"}}
    print("Chat with the agent (Ctrl+C to quit)")
    while True:
        try:
            user = input("> ")
        except (KeyboardInterrupt, EOFError):
            break
        result = app.invoke({"messages": [{"role": "user", "content": user}]}, config)
        print(result["messages"][-1].content)
