from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from datetime import date
from sqlalchemy import func

from logic.database import get_db
from services.auth_service import get_current_user
from services.expense_service import filter_expenses


from services.expense_service import (
    create_expense,
    get_expense,
    update_expense,
    delete_expense,
    list_expenses,
    monthly_summary,
    export_expenses_to_csv
)

from schemas.expense_schemas import ExpenseOut, ExpenseUpdate, ExpenseCreate
from models.expenses_model import Expense
from models.categoreies_models import Category
from models.users_model import User


expense_router = APIRouter(prefix="/expenses", tags=["Expenses"])


# ➤ CREATE EXPENSE (Budget will be checked automatically in service)
@expense_router.post("/", response_model=ExpenseOut)
def create_expense_route(
    data: ExpenseCreate,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    expense_data = data.dict()
    expense_data["user_id"] = user.id  # attach logged-in user ID

    return create_expense(db, expense_data)


# ➤ LIST ALL EXPENSES FOR LOGGED-IN USER
@expense_router.get("/", response_model=list[ExpenseOut])
def list_expenses_route(
    min_amount: float | None = None,
    max_amount: float | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    return list_expenses(
        db=db,
        user_id=user.id,
        min_amount=min_amount,
        max_amount=max_amount,
        from_date=from_date,
        to_date=to_date
    )


# ➤ GET SINGLE EXPENSE
@expense_router.get("/user/{user_id}", response_model=list[ExpenseOut])
def get_expenses_by_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    if user_id != current_user.id:
        raise HTTPException(403, "You are not allowed to view other users' expenses")

    # ✔ return only the logged-in user’s expenses
    expenses = db.query(Expense).filter(
        Expense.user_id == current_user.id
    ).all()

    return expenses

# ➤ FILTER EXPENSE
@expense_router.get("/filter")
def filter_expenses_route(
    category_ids: str | None = None,   # e.g. "1,3,5"
    keyword: str | None = None,
    min_amount: float | None = None,
    max_amount: float | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "expense_date",
    sort_dir: str = "desc",
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):

    parsed_category_ids = None
    if category_ids:
        parsed_category_ids = [int(cid.strip()) for cid in category_ids.split(",")]

    return filter_expenses(
        db=db,
        user_id=user.id,
        category_ids=parsed_category_ids,
        keyword=keyword,
        min_amount=min_amount,
        max_amount=max_amount,
        from_date=from_date,
        to_date=to_date,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_dir=sort_dir
    )


# ➤ UPDATE EXPENSE
@expense_router.put("/{id}", response_model=ExpenseOut)
def update_expense_route(
    id: int,
    data: ExpenseUpdate,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    expense = get_expense(db, id, user.id)
    if not expense:
        raise HTTPException(404, "Expense not found")

    # Safe update
    updated = update_expense(db, id, data)
    return updated


# ➤ DELETE EXPENSE
@expense_router.delete("/{id}")
def delete_expense_route(
    id: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    expense = get_expense(db, id, user.id)
    if not expense:
        raise HTTPException(404, "Expense not found")

    delete_expense(db, id)
    return {"detail": "Expense deleted successfully"}


# ➤ MONTHLY SUMMARY
@expense_router.get("/summary/monthly")
def monthly_summary_route(
    year: int,
    month: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    return monthly_summary(db, user.id, year, month)


# ➤ TOP EXPENSE CATEGORIES
@expense_router.get("/top")
def top_expense_categories_route(
    limit: int = 3,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):

    result = (
        db.query(
            Category.name.label("category"),
            func.sum(Expense.amount).label("total_amount")
        )
        .join(Expense, Expense.category_id == Category.id)
        .filter(Category.user_id == user.id)
        .group_by(Category.id, Category.name)
        .order_by(func.sum(Expense.amount).desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "category": row.category,
            "total_amount": float(row.total_amount),
        }
        for row in result
    ]


# ➤ EXPORT EXPENSES AS CSV
@expense_router.get("/export")
def export_expenses(
    from_date: date,
    to_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    csv_data = export_expenses_to_csv(
        db=db,
        user_id=current_user.id,
        start_date=from_date,
        end_date=to_date
    )

    filename = f"expenses_{from_date}_to_{to_date}.csv"

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )
