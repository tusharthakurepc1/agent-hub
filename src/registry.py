"""Every agent the API can run, by its identifier.

To expose a new agent: give its module an AGENT_ID and add an Agent entry below.
Chat agents take a message; others map the message onto their own input
(kb-agent uses it as the search query).

Memory: every agent runs without memory by default (`graph`). Agents with
memory=True also have `memory_graph`, which keeps a conversation per thread_id;
the API uses it only when the request sends a thread_id.
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph

from agents.assistant import agent as assistant
from agents.basic_agent import agent as basic_agent
from agents.knowledge_agent import agent as kb_agent


@dataclass
class Agent:
    id: str
    description: str
    builder: StateGraph
    to_input: Callable[[str, dict], dict]     # (message, options) -> graph input
    to_output: Callable[[dict], dict]          # final graph state -> API output
    memory: bool = True                        # can it keep a conversation per thread_id?
    graph: Any = field(init=False)             # no memory: every call starts fresh
    memory_graph: Any = field(init=False)      # remembers per thread_id (None if memory=False)

    def __post_init__(self):
        self.graph = self.builder.compile()
        # Each agent gets its own store, so thread ids never mix between agents.
        self.memory_graph = self.builder.compile(checkpointer=InMemorySaver()) if self.memory else None


def _chat_input(message: str, options: dict) -> dict:
    return {"messages": [{"role": "user", "content": message}]}


def _chat_output(state: dict) -> dict:
    return {"reply": str(state["messages"][-1].content)}


AGENTS: dict[str, Agent] = {
    agent.id: agent
    for agent in [
        Agent(
            id=assistant.AGENT_ID,
            description="Plans, searches your documents, answers and reviews its answer (up to 3 attempts).",
            builder=assistant.builder,
            to_input=_chat_input,
            to_output=_chat_output,
        ),
        Agent(
            id=basic_agent.AGENT_ID,
            description="Chat agent that calls its tools itself (calculator, date-time, knowledge search).",
            builder=basic_agent.builder,
            to_input=_chat_input,
            to_output=_chat_output,
        ),
        Agent(
            id=kb_agent.AGENT_ID,
            description="Searches the knowledge base. The message is the search query; options.top_n sets how many passages.",
            builder=kb_agent.builder,
            to_input=lambda message, options: {"search_query": message, "top_n": int(options.get("top_n", 5))},
            to_output=lambda state: {"passages": state.get("passages", [])},
            memory=False,
        ),
    ]
}
