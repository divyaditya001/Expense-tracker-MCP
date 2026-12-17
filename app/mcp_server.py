"""MCP server: exposes the same expense logic as tools an AI client (Claude Desktop, etc.) can call.

Run it:   python -m app.mcp_server
Inspect:  mcp dev app/mcp_server.py   (opens the MCP Inspector in your browser)

IMPORTANT: this runs over stdio, so never use print() here - stdout is the protocol channel.
"""
from datetime import date

from mcp.server.mcpserver import MCPServer
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from app import crud, schemas
from app.categories import Category
from app.database import Base, SessionLocal, engine

Base.metadata.create_all(bind=engine)

mcp = MCPServer(
    "ExpenseManager",
    stateless_http=True,
    # Allow Render's hostname (you can replace "*" with your exact .onrender.com domain later)
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    ),
)


def _to_dict(e) -> dict:
    return schemas.ExpenseOut.model_validate(e).model_dump(mode="json")


# ---- TOOLS: actions the AI can perform. The docstring is what the AI reads to decide when to use it. ----

@mcp.tool()
def add_expense(title: str, amount: float, category: Category = Category.other, spent_on: str | None = None) -> dict:
    """Add a new expense. category must be one of the allowed values. spent_on is an ISO date (YYYY-MM-DD); defaults to today."""
    data = schemas.ExpenseCreate(
        title=title, amount=amount, category=category,
        spent_on=date.fromisoformat(spent_on) if spent_on else date.today(),
    )
    with SessionLocal() as db:
        return _to_dict(crud.create_expense(db, data))


@mcp.tool()
def list_expenses(category: Category | None = None) -> list[dict]:
    """List expenses, newest first. Optionally filter by category."""
    with SessionLocal() as db:
        return [_to_dict(e) for e in crud.list_expenses(db, category)]


@mcp.tool()
def update_expense(expense_id: int, title: str | None = None, amount: float | None = None,
                   category: Category | None = None, spent_on: str | None = None) -> dict:
    """Update fields of an existing expense by id. Only the fields you pass are changed."""
    data = schemas.ExpenseUpdate(
        title=title, amount=amount, category=category,
        spent_on=date.fromisoformat(spent_on) if spent_on else None,
    )
    with SessionLocal() as db:
        expense = crud.update_expense(db, expense_id, data)
        return _to_dict(expense) if expense else {"error": f"Expense {expense_id} not found"}


@mcp.tool()
def delete_expense(expense_id: int) -> str:
    """Delete an expense by id."""
    with SessionLocal() as db:
        ok = crud.delete_expense(db, expense_id)
    return "Deleted" if ok else f"Expense {expense_id} not found"


@mcp.tool()
def list_categories() -> list[str]:
    """List the allowed expense categories."""
    return [c.value for c in Category]


@mcp.tool()
def spending_summary() -> dict:
    """Total spending grouped by category."""
    with SessionLocal() as db:
        return crud.total_by_category(db)


# ---- RESOURCE: read-only data the AI can load as context ----

@mcp.resource("expenses://all")
def all_expenses_resource() -> list[dict]:
    """Every expense in the database."""
    with SessionLocal() as db:
        return [_to_dict(e) for e in crud.list_expenses(db)]


# ---- PROMPT: a reusable template the user can trigger ----

@mcp.prompt()
def monthly_review() -> str:
    return ("Use spending_summary and list_expenses to review my spending. "
            "Tell me the biggest category, anything unusual, and one suggestion to save money.")


if __name__ == "__main__":
    mcp.run()
