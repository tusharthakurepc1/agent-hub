"""Agent routes: list the agents and run one by its id.

Mounted under /agent-hub/api/v1/platform (see src/app.py), so:
    GET  /agent-hub/api/v1/platform/agent             list the agents and their ids
    POST /agent-hub/api/v1/platform/agent/{agent_id}  run one agent
"""
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.registry import AGENTS

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent", tags=["agent"])


class AgentRequest(BaseModel):
    message: str = Field(min_length=1, examples=["when was my internship"])
    thread_id: str | None = Field(
        default=None,
        min_length=1,
        description="Turns memory on. Any id you choose (e.g. a UUID or user id): send the same id to continue that "
        "conversation. Omit it for a one-off call without memory.",
    )
    options: dict[str, Any] = Field(default_factory=dict, description='Agent-specific settings, e.g. {"top_n": 5} for kb-agent.')


class AgentResponse(BaseModel):
    agent_id: str
    thread_id: str | None  # the id you sent, or None when the call had no memory
    output: dict[str, Any]  # chat agents: {"reply": ...}; kb-agent: {"passages": [...]}


class AgentInfo(BaseModel):
    id: str
    description: str
    memory: bool


@router.get("")
def list_agents() -> list[AgentInfo]:
    return [AgentInfo(id=a.id, description=a.description, memory=a.memory) for a in AGENTS.values()]


@router.post("/{agent_id}")
async def run_agent(agent_id: str, request: AgentRequest) -> AgentResponse:
    agent = AGENTS.get(agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail=f"Unknown agent {agent_id!r}. Known agents: {', '.join(AGENTS)}")

    # Memory only when the caller sends a thread_id; otherwise every call starts fresh.
    thread_id = request.thread_id
    if thread_id and not agent.memory:
        raise HTTPException(status_code=400, detail=f"Agent {agent_id!r} has no memory: leave out thread_id.")
    graph = agent.memory_graph if thread_id else agent.graph

    config = {
        "run_name": f"{agent_id}_api",
        "metadata": {"agent": agent_id, "thread_id": thread_id},
    }
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}

    try:
        state = await graph.ainvoke(agent.to_input(request.message, request.options), config)
    except Exception as exc:  # e.g. the model server is down
        logger.exception("Agent %s failed (thread %s)", agent_id, thread_id)
        raise HTTPException(status_code=502, detail=f"Agent {agent_id!r} failed: {exc}") from exc
    return AgentResponse(agent_id=agent_id, thread_id=thread_id, output=agent.to_output(state))
