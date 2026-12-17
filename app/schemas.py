from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.categories import Category


class ExpenseCreate(BaseModel):
    model_config = ConfigDict(use_enum_values=True)  # store plain strings in the DB

    title: str = Field(min_length=1, max_length=100)
    amount: float = Field(gt=0)
    category: Category = Category.other
    spent_on: date = Field(default_factory=date.today)


class ExpenseUpdate(BaseModel):
    title: str | None = None
    amount: float | None = Field(default=None, gt=0)
    category: Category | None = None
    spent_on: date | None = None

    model_config = ConfigDict(use_enum_values=True)


class ExpenseOut(ExpenseCreate):
    id: int
    category: str  # plain str so old rows with unknown categories still display
    model_config = ConfigDict(from_attributes=True)
