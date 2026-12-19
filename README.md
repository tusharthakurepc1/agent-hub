# agent-hub

A monorepo of Python agents built with [LangGraph](https://langchain-ai.github.io/langgraph/). Each agent lives in its own folder under `agents/`. All agents share one `.env`, which sets the model they use.

**Agents**
- **assistant:** answers questions about your documents. It plans and answers, the knowledge agent searches, and each answer is reviewed, with up to 3 attempts.
- **knowledge_agent:** loads PDFs into ChromaDB and searches them.
- **basic_agent:** a chat agent with tools that answers using the last 10 messages of the conversation.

## Repo layout

```
agent-hub/
├── agents/
│   ├── assistant/        # plans, answers, reviews; uses knowledge_agent (agent.py, nodes.py, prompts.py, state.py)
│   ├── knowledge_agent/  # load + search documents (knowledge.py, agent.py)
│   └── basic_agent/      # chat agent with tools (agent.py, prompt.py)
├── shared/
│   ├── config.py         # loads .env
│   ├── llm.py            # get_llm() and call_llm()
│   └── memory.py         # forget_old(): short-term memory trimming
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

# Load a PDF into the knowledge base
python -m agents.knowledge_agent.knowledge path/to/file.pdf

# Chat in the terminal
python -m agents.assistant.agent
python -m agents.basic_agent.agent

# Dev server and Studio in the browser (runs every agent in langgraph.json)
langgraph dev
```
