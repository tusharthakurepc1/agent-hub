# agent-hub

A monorepo of Python agents built with [LangGraph](https://langchain-ai.github.io/langgraph/). Each agent lives in its own folder under `agents/`. All agents share one `.env`, which sets the model they use.

**basic_agent:** a chat agent with a calculator and a date/time tool that answers using the last 10 messages of the conversation.

## Repo layout

```
agent-hub/
├── agents/
│   └── basic_agent/
│       ├── agent.py      # the agent
│       └── prompt.py     # its system prompt
├── shared/
│   ├── config.py         # loads .env
│   └── llm.py            # get_llm() and call_llm()
├── tools/                # tools any agent can use, one file per tool
├── langgraph.json        # agents served by `langgraph dev`
├── requirements.txt
├── pyproject.toml
└── .env.example
```

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
cp .env.example .env
```

Set the model in `.env`. To switch models, change only these lines:

```bash
MODEL=ollama/llama3.2:1b          # <provider>/<model-name>
BASE_URL=http://localhost:11434
API_KEY=
```

Run the agents from the repo root:

```bash
source .venv/bin/activate

# Chat in the terminal (pick either line)
python -m agents.basic_agent.agent
python agents/basic_agent/agent.py

# Dev server and Studio in the browser (runs every agent in langgraph.json)
langgraph dev
```
