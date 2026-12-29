# agent-hub

A monorepo of Python agents built with [LangGraph](https://langchain-ai.github.io/langgraph/). Each agent lives in its own folder under `agents/`. All agents share one `.env`, which sets the model they use.

**Agents**
- **assistant** (`assistant`): answers questions about your documents. It plans and answers, the knowledge agent searches, and each answer is reviewed, with up to 3 attempts.
- **knowledge_agent** (`kb-agent`): loads PDFs into ChromaDB and searches them.
- **basic_agent** (`basic-agent`): a chat agent with tools that answers using the last 10 messages of the conversation.

## Repo layout

```
agent-hub/
├── agents/
│   ├── assistant/        # plans, answers, reviews; uses knowledge_agent (agent.py, nodes.py, prompts.py, state.py)
│   ├── knowledge_agent/  # load + search documents (knowledge.py, agent.py)
│   └── basic_agent/      # chat agent; the model calls its tools (agent.py, prompt.py, tools.py)
├── shared/
│   ├── config.py         # reads .env: all settings, as `settings`
│   ├── calculator.py     # safe arithmetic (assistant + basic-agent)
│   ├── current_datetime.py
│   ├── llm.py            # get_llm() and call_llm(): Ollama or OpenAI (via LiteLLM)
│   ├── db/chroma.py      # get_chroma_client()
│   └── memory.py         # forget_old(): short-term memory trimming
├── src/
│   ├── app.py            # FastAPI app, mounts the routers under /agent-hub
│   ├── api/routers/      # health.py, agent.py (mounted at /agent-hub/api/v1/platform/agent)
│   └── registry.py       # agent ids -> graphs
├── langgraph.json        # agents served by `langgraph dev`
├── requirements.txt
├── pyproject.toml
└── .env.example
```

## Installation

```bash
# 1. Clone and enter
git clone <repo>
cd agent-hub

# 2. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
pip install -e .

# 4. Configure environment
cp .env.example .env
# Edit .env: set MODEL (see .env.example for ENV, LITELLM_*)

# 5. Start the Chroma server (keep it running in its own terminal)
chroma run --path chroma_data --port 8001

# 6. Run the API server
uvicorn src.app:app --reload
```

The API is then at http://localhost:8000 (docs at http://localhost:8000/docs).
Use `--port 9000` for another port, and `--host 0.0.0.0` to reach it from other machines.

Set the model in `.env`. All settings are read by `shared/config.py`. `MODEL` is the provider (`ollama` or `openai`); the model each one uses is set in `MODEL_MAPPER` in `shared/llm.py`:

| `ENV` | `MODEL` | Client |
|---|---|---|
| `development` (default) | `ollama` | Ollama directly (`OLLAMA_BASE_URL`) |
| any | `openai` | OpenAI through LiteLLM, using `LITELLM_BASE_URL` (required) and `OPEN_AI_API_KEY` |
| `production` | `ollama` | Not supported: Ollama is for development only |

Run the agents from the repo root:

```bash
source .venv/bin/activate

# Load a PDF into the knowledge base
python -m agents.knowledge_agent.knowledge path/to/file.pdf

# Chat in the terminal
python -m agents.assistant.agent
python -m agents.basic_agent.agent

# Dev server and Studio in the browser (runs every agent in langgraph.json)
langgraph dev
```
