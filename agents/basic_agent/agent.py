"""Basic chat agent with tools and short-term memory.

Each turn: the model replies, or asks for tools; tools run and the model sees
their results, until it gives a final answer. After that, only the last
MEMORY_SIZE messages of the conversation (thread) are kept.

Run in the terminal:   python -m agents.basic_agent.agent
Run in the dev server: langgraph dev   (graph "basic-agent"; the server keeps memory per thread)
"""
from langchain_core.messages import RemoveMessage, SystemMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agents.basic_agent.prompt import SYSTEM_PROMPT
from agents.basic_agent.tools import TOOLS  # the tools this agent can use
from shared.llm import get_llm
from shared.memory import forget_old

AGENT_ID = "basic-agent"  # used by the API and langgraph.json
MEMORY_SIZE = 10  # messages to keep, including tool calls and results


def chat(state: MessagesState) -> dict:
    """Ask the model for a reply. Once the turn is over, forget old messages."""
    llm = get_llm().bind_tools(TOOLS)
    reply = llm.invoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])

    if reply.tool_calls:  # the turn isn't over: the tools run next
        for call in reply.tool_calls:
            # Small models sometimes wrap arguments as {"parameters": {...}}: unwrap them.
            if isinstance(call["args"].get("parameters"), dict):
                call["args"] = call["args"]["parameters"]
        return {"messages": [reply]}

    return {"messages": [reply, *forget_old(state["messages"], MEMORY_SIZE)]}


builder = StateGraph(MessagesState)
builder.add_node("chat", chat)
builder.add_node("tools", ToolNode(TOOLS))
builder.add_edge(START, "chat")
builder.add_conditional_edges("chat", tools_condition)  # tool calls -> "tools", else end
builder.add_edge("tools", "chat")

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
        for update in app.stream({"messages": [{"role": "user", "content": text}]}, config):
            for message in update.get("chat", {}).get("messages", []):
                for call in getattr(message, "tool_calls", []):
                    print(f"  [tool] {call['name']}({call['args']})")
                if isinstance(message, RemoveMessage) or getattr(message, "tool_calls", None):
                    continue
                print("Agent:", message.content)
