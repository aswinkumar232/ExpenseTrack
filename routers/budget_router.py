# routers/budget_router.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from schemas.budget_schemas import BudgetCreate, BudgetUpdate, BudgetOut
from services.budget_service import (
    create_budget,get_budgets_for_month, update_budget , get_monthly_summary, delete_budget
)
from logic.database import get_db
from services.auth_service import get_current_user 
from models.budget_model import Budget 
from models.budget_alert_model import BudgetAlert



router = APIRouter(prefix="/budgets", tags=["Budgets"])

@router.post("/", response_model=BudgetOut)
def create_new_budget(
    data: BudgetCreate, 
    db: Session = Depends(get_db), 
    current_user = Depends(get_current_user)
):
    return create_budget(data, user_id=current_user.id, db=db)

@router.get("/")
def get_budgets(
    user_id: int | None = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    # If no user_id provided → return budgets for logged-in user
    if user_id is None:
        user_id = current_user.id

    budgets = (
        db.query(Budget)
        .filter(Budget.user_id == user_id)
        .all()
    )

    return budgets

@router.get("/alerts")
def get_budget_alerts(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    alerts = db.query(BudgetAlert).filter(
        BudgetAlert.month == month,
        BudgetAlert.year == year,
        BudgetAlert.user_id == user.id
    ).all()

    return alerts

@router.get("/monthly-summary/", response_model=list[dict])
def monthly_summary(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    return get_monthly_summary(month, year, current_user.id, db)


@router.get("/for-month/", response_model=list[BudgetOut])
def read_budgets_for_month(
    month: int, 
    year: int, 
    db: Session = Depends(get_db), 
    current_user = Depends(get_current_user)
):
    return get_budgets_for_month(month, year, user_id=current_user.id, db=db)


@router.put("/{id}", response_model=BudgetOut)
def update_budget_by_id(
    id: int, 
    data: BudgetUpdate, 
    db: Session = Depends(get_db), 
    current_user = Depends(get_current_user)
):
    updated = update_budget(id, data, user_id=current_user.id, db=db)
    if not updated:
        raise HTTPException(404, "Budget not found")
    return updated

@router.delete("/{id}")
def delete_budget_by_id(id: int, db: Session = Depends(get_db),current_user = Depends(get_current_user)):
    deleted = delete_budget(db, id,current_user.id)
    if not deleted:
        raise HTTPException(404, "Budget not found")
    return {"detail": "Budget deleted"}