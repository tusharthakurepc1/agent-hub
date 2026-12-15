# agent-hub

A monorepo of Python agents built with [LangGraph](https://langchain-ai.github.io/langgraph/) and Google Gemini. Each agent lives in its own folder under `agents/`. All agents share one virtual environment, one `.env` file, and one LangGraph dev server.

## Repo layout

```
agent-hub/
├── agents/
│   └── _template/            # copy this folder to start a new agent
│       ├── src/agent.py      # defines `graph`, the agent the server runs
│       └── requirements.txt  # packages only this agent needs
├── shared/                   # code every agent can import
│   ├── config.py             # loads the root .env
│   └── llm.py                # get_llm(): the shared Gemini model
├── langgraph.json            # lists every agent for the dev server and deploys
├── requirements.txt          # packages all agents use
├── pyproject.toml            # makes `shared` importable from any agent
├── .env.example              # template for .env
└── .env                      # your keys (not committed to git)
```

## Setup

You need Python 3.11 or newer.

```bash
# 1. Create and activate the virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install the shared packages, plus this repo itself so `shared` can be imported
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

# 3. Create your .env and fill in the keys
cp .env.example .env
```

These are the keys in `.env`:

| Key | Required | What it is |
|---|---|---|
| `GOOGLE_API_KEY` | Yes | Gemini API key, from https://aistudio.google.com/apikey |
| `GEMINI_MODEL` | No | Model to use. Default: `gemini-2.5-flash` |
| `LANGSMITH_TRACING` | No | Set to `true` to send traces to LangSmith |
| `LANGSMITH_API_KEY` | No | LangSmith key, from https://smith.langchain.com |
| `LANGSMITH_PROJECT` | No | LangSmith project name |

If an agent needs its own key, start the name with the agent's name, for example `MY_AGENT_API_KEY`.

## Run the agents

**Dev server and LangGraph Studio** (serves every agent in `langgraph.json`):

```bash
langgraph dev
```

This opens LangGraph Studio in your browser, where you can chat with an agent, step through its graph, and inspect its state. The API runs at http://127.0.0.1:2024. The server won't start until `GOOGLE_API_KEY` is set.

**A single agent in the terminal** (its memory is saved to `checkpoints.sqlite`):

```bash
python agents/_template/src/agent.py
```

## Add a new agent

```bash
# 1. Copy the template
cp -r agents/_template agents/my-agent

# 2. Edit agents/my-agent/src/agent.py: change the prompt, tools and `name`

# 3. Add the agent to "graphs" in langgraph.json:
#      "my-agent": "./agents/my-agent/src/agent.py:graph"

# 4. If the agent needs extra packages, list them in its requirements.txt, then:
pip install -r agents/my-agent/requirements.txt
```

**Avoid generic module names.** The dev server loads every agent into one Python process. If two agents each have a module named `tools.py`, one will overwrite the other. Either keep an agent's code in `agent.py`, or give its modules unique names, such as `my_agent_tools.py`. Put code that several agents need in `shared/`.

## Ship

```bash
# Build a production Docker image that contains every agent in langgraph.json
langgraph build -t agent-hub:latest

# Or generate a Dockerfile you can customize
langgraph dockerfile Dockerfile
```

The image runs the LangGraph server, which handles persistence, streaming and threads. You can also deploy the repo directly to LangGraph Platform (LangSmith Deployments) from GitHub.

## What's installed

| Package | What it's for |
|---|---|
| `langgraph` | Graphs, state and agent runtime |
| `langchain`, `langchain-core` | `create_agent`, tools, messages |
| `langchain-google-genai` | Gemini chat models |
| `langgraph-cli[inmem]` | `langgraph dev`, `build` and `dockerfile` |
| `langgraph-checkpoint-sqlite` | Saves conversation memory between local runs |
| `langsmith` | Tracing, debugging and evals |
| `python-dotenv`, `pydantic` | Loading `.env`, data models |
