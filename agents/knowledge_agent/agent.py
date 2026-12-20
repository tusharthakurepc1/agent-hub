"""Knowledge agent: searches the knowledge base for a query.

Used as a step inside the assistant graph, and runnable on its own in
`langgraph dev` as "kb-agent" (input: {"search_query": "...", "top_n": 5}).
"""
from typing import TypedDict

from langgraph.graph import START, StateGraph

from agents.knowledge_agent.knowledge import search

AGENT_ID = "kb-agent"  # used by the API and langgraph.json


class KnowledgeState(TypedDict, total=False):
    search_query: str  # in: what to look for
    top_n: int         # in: how many passages to return
    passages: list[dict]  # out: the matching chunks, best first


def retrieve(state: KnowledgeState) -> dict:
    return {"passages": search(state.get("search_query", ""), state.get("top_n", 5))}


builder = StateGraph(KnowledgeState)
builder.add_node("retrieve", retrieve)
builder.add_edge(START, "retrieve")

graph = builder.compile()
