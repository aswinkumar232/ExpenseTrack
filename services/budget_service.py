from sqlalchemy.orm import Session
from models.budget_model import Budget
from schemas.budget_schemas import BudgetCreate, BudgetUpdate
from sqlalchemy import func
from models.expenses_model import Expense



def create_budget(data: BudgetCreate, user_id: int, db: Session):
    budget = Budget(**data.dict(), user_id=user_id)
    db.add(budget)
    db.commit()
    db.refresh(budget)
    return budget


def get_budget(budget_id: int, user_id: int, db: Session):
    return db.query(Budget).filter(Budget.id == budget_id, Budget.user_id == user_id).first()


def get_budgets_for_month(month: int, year: int, user_id: int, db: Session):
    return db.query(Budget).filter(
        Budget.month == month,
        Budget.year == year,
        Budget.user_id == user_id
    ).all()


def update_budget(budget_id: int, data: BudgetUpdate, user_id: int, db: Session):
    budget = get_budget(budget_id, user_id, db)
    if not budget:
        return None

    for key, value in data.dict(exclude_unset=True).items():
        setattr(budget, key, value)

    db.commit()
    db.refresh(budget)
    return budget


def delete_budget(db, budget_id, user_id):
    budget = (
        db.query(Budget)
        .filter(Budget.id == budget_id, Budget.user_id == user_id)
        .first()
    )

    if not budget:
        return None

    db.delete(budget)
    db.commit()

    return budget


def get_monthly_summary(month: int, year: int, user_id: int, db: Session):
    budgets = get_budgets_for_month(month, year, user_id, db)
    summary = []

    for b in budgets:
        spent = db.query(Expense).filter(
            Expense.category_id == b.category_id,
            Expense.user_id == user_id,
            Expense.month == month,
            Expense.year == year
        ).with_entities(func.sum(Expense.amount)).scalar() or 0

        summary.append({
            "category": b.category.id,
            "spent": spent,
            "budget_limit": b.amount_limit,
            "remaining": b.amount_limit - spent,
            "percentage_used": round((spent / b.amount_limit) * 100, 2) if b.amount_limit else 0
        })

    return summary
