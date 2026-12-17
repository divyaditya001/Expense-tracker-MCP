from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app import crud, models, schemas
from app.categories import Category
from app.database import Base, engine, get_db

from mcp.server.transport_security import TransportSecuritySettings
from contextlib import asynccontextmanager
from app.mcp_server import mcp

# MCP server -> Streamable HTTP ASGI app (path "/" because we mount under /mcp)
mcp_app = mcp.streamable_http_app(
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    ),
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():   # MCP needs this running
        yield

app = FastAPI(title="Expense Manager", lifespan=lifespan)

# Creates the table if it does not exist (fine for learning; use Alembic in real projects)
Base.metadata.create_all(bind=engine)

@app.post("/expenses", response_model=schemas.ExpenseOut, status_code=201)
def create(data: schemas.ExpenseCreate, db: Session = Depends(get_db)):
    return crud.create_expense(db, data)


@app.get("/expenses", response_model=list[schemas.ExpenseOut])
def read_all(category: Category | None = None, db: Session = Depends(get_db)):
    return crud.list_expenses(db, category)


@app.get("/categories")
def categories():
    return [c.value for c in Category]


@app.get("/expenses/summary")
def summary(db: Session = Depends(get_db)):
    return crud.total_by_category(db)


@app.get("/expenses/{expense_id}", response_model=schemas.ExpenseOut)
def read_one(expense_id: int, db: Session = Depends(get_db)):
    expense = crud.get_expense(db, expense_id)
    if expense is None:
        raise HTTPException(404, "Expense not found")
    return expense


@app.put("/expenses/{expense_id}", response_model=schemas.ExpenseOut)
def update(expense_id: int, data: schemas.ExpenseUpdate, db: Session = Depends(get_db)):
    expense = crud.update_expense(db, expense_id, data)
    if expense is None:
        raise HTTPException(404, "Expense not found")
    return expense


@app.delete("/expenses/{expense_id}", status_code=204)
def delete(expense_id: int, db: Session = Depends(get_db)):
    if not crud.delete_expense(db, expense_id):
        raise HTTPException(404, "Expense not found")

app.mount("/", mcp_app)