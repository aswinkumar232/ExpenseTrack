from pydantic import BaseModel

class BudgetBase(BaseModel):
    category_id: int
    amount_limit: float
    month: int
    year: int

class BudgetCreate(BudgetBase):
    pass

class BudgetUpdate(BaseModel):
    amount_limit: float | None = None

class BudgetOut(BudgetBase):
    id: int
    class Config:
        from_attributes = True
