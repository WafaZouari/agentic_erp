# ERP AI Assistant

A local demonstration of an ERP assistant that routes questions to specialist agents. The project includes mock stock and order data, retrieval-backed company policies, and role-based stock-transfer approvals.

> **Demo only:** Clerk and Manager are selectable local demo identities, not real authentication. The API stores sessions in memory and the sample policies/data are not production records. Do not expose this service to the public internet or use it to make real HR, finance, or inventory decisions.

## What it demonstrates

- **Router and specialist agents:** a LangGraph router directs questions to Stock, Orders, HR, Finance, or company Documents agents. The HR and Finance agents only search their respective policy documents.
- **Role-based permissions:** sign in as Clerk to read data and draft transfers. Sign in as Manager to see shared pending drafts and execute them. The API issues an opaque session token and selects a role-configured MCP server; MCP enforces draft/commit permissions.
- **Human approval:** drafting a transfer does not alter stock. A manager explicitly approves a pending draft before inventory is changed.
- **MCP tools and retrieval:** the agents access ERP operations and policy search through MCP. Local Ollama models provide chat completions and document embeddings.

## Requirements

- Python 3.11 or newer
- Node.js and npm
- Ollama running locally, with the models below
- Docker Desktop only if using Docker Compose

Pull the default language and embedding models:

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

## Run locally on Windows

Open four terminals from the project directory.

### 1. Install Python dependencies

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run the venv executables directly, for example `.\.venv\Scripts\python.exe`.

### 2. Start the Clerk MCP server

```powershell
$env:ERP_ROLE = "clerk"
$env:MCP_PORT = "8003"
.\.venv\Scripts\python.exe -m mcp_servers.erp_server
```

### 3. Start the Manager MCP server

```powershell
$env:ERP_ROLE = "manager"
$env:MCP_PORT = "8002"
.\.venv\Scripts\python.exe -m mcp_servers.erp_server
```

Both servers use the same local SQLite database by default (`app/data/erp.db`), so Clerk-created drafts are visible to Manager.

### 4. Start the API

```powershell
$env:MCP_SERVER_URL_CLERK = "http://127.0.0.1:8003/mcp"
$env:MCP_SERVER_URL_MANAGER = "http://127.0.0.1:8002/mcp"
.\.venv\Scripts\uvicorn.exe api.server:app --host 127.0.0.1 --port 8001 --reload
```

### 5. Start the web app

```powershell
Set-Location web
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). Its `/api` requests are proxied to the API on port 8001.

## Run with Docker Compose

Ensure Docker Desktop and Ollama are running, then from the project root:

```powershell
docker compose up --build
```

The API is available at `http://127.0.0.1:8001`. Compose runs separate Clerk and Manager MCP services against a shared named data volume. The language model is expected at `http://host.docker.internal:11434`.

## Try the demo

1. Sign in as **Clerk**.
2. Ask: `Draft a transfer of 2 units of P-200 from Tunis to Sfax`.
3. Notice the draft appears as pending and cannot be executed by the Clerk.
4. Choose **Switch account**, then sign in as **Manager**.
5. Approve the pending transfer from the shared transfer queue.
6. Ask HR questions such as `How much annual leave do employees receive?` and Finance questions such as `When are supplier invoices due?`; the response badge shows which agent the router selected.

Switching account ends the previous demo session. Chat history is session-specific; transfer drafts are shared in the database.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `MCP_SERVER_URL_CLERK` | `http://127.0.0.1:8003/mcp` | Clerk-role MCP endpoint |
| `MCP_SERVER_URL_MANAGER` | `http://127.0.0.1:8002/mcp` | Manager-role MCP endpoint |
| `MCP_HOST` | `127.0.0.1` | MCP bind address |
| `MCP_PORT` | `8000` | MCP listen port; use `8003` for Clerk and `8002` for local Manager service |
| `ERP_ROLE` | `clerk` | Role enforced by the MCP service |
| `ERP_DB` | `app/data/erp.db` | SQLite database path |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `qwen2.5:3b` | Chat model |
| `EMBED_MODEL` | `nomic-embed-text` | Document embedding model |

Optional local settings can be placed in an ignored `.env` file. Never put credentials or production secrets in source control.

## Tests and checks

From the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

For frontend checks:

```powershell
Set-Location web
npm run lint
npm run build
```

## Project layout

| Path | Purpose |
| --- | --- |
| `api/server.py` | Demo sessions, account-aware API, chat and transfer endpoints |
| `ai/graph.py` | Router graph and agent dispatch |
| `ai/agents/` | Stock, Orders, Documents, HR, and Finance agents |
| `mcp_servers/tools/` | MCP operations; role is configured on each server |
| `app/services/` | Stock, transfer, and retrieval logic |
| `docs/` | Source policies used by retrieval and policy agents |
| `web/` | React and TypeScript user interface |
| `tests/` | Permission and service tests |
