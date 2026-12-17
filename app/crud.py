"""All database logic lives here.
Both the REST API (main.py) and the MCP server (mcp_server.py) call these functions,
so business logic is written only once."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.categories import Category


def create_expense(db: Session, data: schemas.ExpenseCreate) -> models.Expense:
    expense = models.Expense(**data.model_dump())
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


def list_expenses(db: Session, category: Category | None = None) -> list[models.Expense]:
    query = select(models.Expense).order_by(models.Expense.spent_on.desc())
    if category:
        query = query.where(models.Expense.category == Category(category).value)
    return list(db.scalars(query))


def get_expense(db: Session, expense_id: int) -> models.Expense | None:
    return db.get(models.Expense, expense_id)


def update_expense(db: Session, expense_id: int, data: schemas.ExpenseUpdate) -> models.Expense | None:
    expense = db.get(models.Expense, expense_id)
    if expense is None:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(expense, field, value)
    db.commit()
    db.refresh(expense)
    return expense


def delete_expense(db: Session, expense_id: int) -> bool:
    expense = db.get(models.Expense, expense_id)
    if expense is None:
        return False
    db.delete(expense)
    db.commit()
    return True


def total_by_category(db: Session) -> dict[str, float]:
    rows = db.execute(
        select(models.Expense.category, func.sum(models.Expense.amount)).group_by(models.Expense.category)
    )
    return {category: round(total, 2) for category, total in rows}
