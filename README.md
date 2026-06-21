# demo_microsoft_agent_framework

Demo project exploring the Microsoft Agent Framework (MAF) in Python — a single-agent example with tools and middleware, served via the agent framework DevUI.

## Contents

- `demo_agent.py` — defines a `research_helper` agent using `OpenAIChatClient` (Azure OpenAI), two tools (`web_lookup`, `calculator`), and a `LoggingMiddleware`. Includes an `asyncio` runner that demos multi-turn session usage.
- `run_devui.py` — launches the agent framework DevUI on `http://127.0.0.1:9898` so the agent can be exercised from a browser.
- `requirements.txt` — Python dependencies (`agent-framework`, `agent-framework-devui`, `python-dotenv`).

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate    # Windows
pip install -r requirements.txt
```

Create a `.env` file in the project root with your Azure OpenAI credentials:

```
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_API_KEY=<your-key>
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini
AZURE_OPENAI_API_VERSION=preview
```

> `.env` is gitignored — never commit secrets.

## Run

CLI demo:

```bash
python demo_agent.py
```

DevUI:

```bash
python run_devui.py
```
