# Expense Manager + MCP (FastAPI · PostgreSQL · SQLAlchemy)

A small expense tracker with two front doors on the **same** database code:

```
                 ┌── FastAPI (app/main.py)  ── REST for apps/browsers
 crud.py ── DB ──┤
                 └── MCP server (app/mcp_server.py) ── tools for AI (Claude)
```

**MCP in one sentence:** a standard way to give an AI app a list of *tools* (actions),
*resources* (data) and *prompts* (templates) that it can discover and call.
Here, Claude will be able to say "add a 12 dollar lunch" and your database changes.

---

## Step 1 — Prerequisites
- Python 3.10+
- Optional: a local PostgreSQL install (SQLite works out of the box)

## Step 2 — Folder structure
```
expense-mcp/
├── app/
│   ├── __init__.py
│   ├── config.py       # reads DATABASE_URL from .env
│   ├── database.py     # engine, session, Base
│   ├── models.py       # SQLAlchemy table (Expense)
│   ├── schemas.py      # Pydantic request/response shapes
│   ├── crud.py         # ALL database logic (shared by API + MCP)
│   ├── main.py         # FastAPI routes
│   └── mcp_server.py   # MCP tools/resources/prompts
├── docker-compose.yml  # optional Postgres via Docker
├── requirements.txt
├── .env.example
└── README.md
```
Key idea: **routes and MCP tools stay thin; they only call `crud.py`.**

## Step 3 — Install
```bash
cd expense-mcp
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```
> This project uses MCP Python SDK **v2** (`from mcp.server.mcpserver import MCPServer`).
> In v1 the same class was called `FastMCP` (`mcp.server.fastmcp`). Everything else is identical.

## Step 4 — Choose a database (no Docker needed)

**Option A: SQLite (zero setup, recommended to start).** `.env` already contains:
```
DATABASE_URL=sqlite:///./expenses.db
```
Nothing to install; the file `expenses.db` is created automatically.

**Option B: PostgreSQL installed locally.** Install it from https://www.postgresql.org/download/
(or `brew install postgresql`, `sudo apt install postgresql`), then:
```bash
psql -U postgres -c "CREATE DATABASE expenses;"
```
and set in `.env` (use your own password):
```
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/expenses
```
No code changes are needed: SQLAlchemy handles both. (Docker is optional: `docker compose up -d` also works.)

## Step 5 — Run and test the REST API
```bash
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs and try POST/GET/PUT/DELETE `/expenses`.
The table is created automatically on startup (`Base.metadata.create_all`).

## Step 6 — Understand the MCP server (`app/mcp_server.py`)
Three building blocks:

| Concept | Code | Meaning |
|---|---|---|
| Tool | `@mcp.tool()` | An action the AI can call (add, list, update, delete, summary) |
| Resource | `@mcp.resource("expenses://all")` | Read-only data the AI can load |
| Prompt | `@mcp.prompt()` | A reusable template the user can pick |

A tool is just a normal Python function:
```python
@mcp.tool()
def add_expense(title: str, amount: float, category: str = "general") -> dict:
    """Add a new expense."""          # <- the AI reads this docstring
    with SessionLocal() as db:
        return _to_dict(crud.create_expense(db, ...))
```
- **Type hints** become the tool's input schema automatically.
- **Docstring** is how the AI decides when to use the tool, so write it clearly.
- **Never `print()`** in a stdio server — stdout is the protocol channel (use `logging`).

## Step 7 — Test the MCP server with the Inspector
```bash
mcp dev app/mcp_server.py
```
(needs Node.js for `npx`). Open the printed URL, click **Connect**, then **Tools → List Tools**
and run `add_expense` with `{"title": "Lunch", "amount": 12, "category": "food"}`.
Check http://127.0.0.1:8000/expenses — the row is there too, because both share Postgres.

## Step 8 — Connect to Claude

**Claude Desktop** — edit `claude_desktop_config.json`
(Settings → Developer → Edit Config), using **absolute paths**:
```json
{
  "mcpServers": {
    "expense-manager": {
      "command": "/ABSOLUTE/PATH/expense-mcp/.venv/bin/python",
      "args": ["-m", "app.mcp_server"],
      "cwd": "/ABSOLUTE/PATH/expense-mcp",
      "env": { "DATABASE_URL": "sqlite:////ABSOLUTE/PATH/expense-mcp/expenses.db" }
    }
  }
}
```
Windows python path: `C:\\path\\expense-mcp\\.venv\\Scripts\\python.exe`. Restart Claude Desktop.

**Claude Code** (one command):
```bash
claude mcp add expense-manager -- /ABSOLUTE/PATH/expense-mcp/.venv/bin/python -m app.mcp_server
```
(run it from the project folder so `.env` is found, or pass `-e DATABASE_URL=...`)

Then just chat: *"Add a 450 rupee grocery expense"*, *"What did I spend on food?"*,
*"Delete expense 3"*, or run the `monthly_review` prompt.

## Troubleshooting
| Problem | Fix |
|---|---|
| Claude doesn't show the server | Use absolute paths, restart the app, check its MCP logs |
| `connection refused` | Postgres only: is the server running on port 5432? |
| Weird protocol errors | A `print()` somewhere; remove it |
| `No module named mcp.server.fastmcp` | You're on MCP v2: use `mcp.server.mcpserver.MCPServer` |

## Next steps
- Add Alembic migrations instead of `create_all`
- Add a `users` table and per-user expenses
- Serve MCP over HTTP: `mcp.run(transport="streamable-http")` for remote clients
- Add tests for `crud.py`
