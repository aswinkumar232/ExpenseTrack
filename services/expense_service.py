from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import date
from sqlalchemy.sql import or_
from models.budget_model import Budget
from models.expenses_model import Expense
from models.categoreies_models import Category
from services.budget_alert_service import check_and_trigger_budget_alert
from services.month_closing_service import is_month_closed




# -----------------------------------------------------------
# CREATE EXPENSE
# -----------------------------------------------------------
def create_expense(db: Session, data: dict):

    category_id = data["category_id"]
    expense_date = data["expense_date"]
    amount = data["amount"]
    user_id = data["user_id"]
    
    if is_month_closed(db, expense_date.month, expense_date.year):
        raise HTTPException(
            400,
            "This month is closed. No further changes allowed."
        )

    # 1️⃣ Ensure budget exists
    ensure_budget_exists(db, category_id, expense_date, user_id)

    # 2️⃣ Create expense entry
    expense = Expense(
        title=data["title"],
        amount=amount,
        category_id=category_id,
        expense_date=expense_date,
        notes=data.get("notes"),
        user_id=user_id,
        month=expense_date.month,
        year=expense_date.year
    )

    db.add(expense)
    db.commit()
    db.refresh(expense)
    
     # Trigger alert check
    check_and_trigger_budget_alert(
        db=db,
        category_id=category_id,
        user_id=user_id,
        month=expense.month,
        year=expense.year
    )

    return expense


# -----------------------------------------------------------
# ENSURE BUDGET EXISTS BEFORE EXPENSE CREATION
# -----------------------------------------------------------
def ensure_budget_exists(db: Session, category_id: int, expense_date: date, user_id: int):

    month = expense_date.month
    year = expense_date.year

    budget = db.query(Budget).filter(
        Budget.category_id == category_id,
        Budget.month == month,
        Budget.year == year,
        Budget.user_id == user_id
    ).first()

    if not budget:
        raise HTTPException(
            status_code=400,
            detail=f"❌ No budget set for category {category_id} for {month}/{year}. Please create budget first."
        )

    return budget


# -----------------------------------------------------------
# GET EXPENSE BY ID
# -----------------------------------------------------------
def get_expense(db: Session, expense_id: int, user_id: int):
    return db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.user_id == user_id
    ).first()


# -----------------------------------------------------------
# UPDATE EXPENSE
# -----------------------------------------------------------
def update_expense(db: Session, expense_id: int, data):

    expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if not expense:
        return None
    if is_month_closed(db, expense.month, expense.year):
        raise HTTPException(400, "This month is closed. No changes allowed.")

    # Convert Pydantic model → dict
    if hasattr(data, "dict"):
        data = data.dict(exclude_unset=True)

    # If category/date changes → must validate budget again
    category_changed = "category_id" in data
    date_changed = "expense_date" in data

    if category_changed or date_changed:
        new_category = data.get("category_id", expense.category_id)
        new_date = data.get("expense_date", expense.expense_date)

            # ❌ Prevent update if original month is closed
    if is_month_closed(db, expense.month, expense.year):
        raise HTTPException(400, "This month is closed. No changes allowed.")
    
    ensure_budget_exists(db, new_category, new_date, expense.user_id)

    # Apply updates
    for key, value in data.items():
        setattr(expense, key, value)

    # keep month/year synced with expense_date
    if "expense_date" in data:
        expense.month = data["expense_date"].month
        expense.year = data["expense_date"].year

    db.commit()
    db.refresh(expense)

       # Trigger alert check after update
    check_and_trigger_budget_alert(
        db=db,
        category_id=expense.category_id,
        user_id=expense.user_id,
        month=expense.month,
        year=expense.year
    )

    return expense


# -----------------------------------------------------------
# DELETE EXPENSE
# -----------------------------------------------------------
def delete_expense(db: Session, expense_id: int):
    expense = db.query(Expense).filter(Expense.id == expense_id).first()
    if not expense:
        return None
       
    if is_month_closed(db, expense.month, expense.year):
        raise HTTPException(400, "This month is closed. No deletions allowed.")

    db.delete(expense)
    db.commit()

    return expense


# -----------------------------------------------------------
# LIST EXPENSES
# -----------------------------------------------------------
def list_expenses(db: Session, user_id: int,
                  min_amount=None, max_amount=None,
                  from_date=None, to_date=None):

    query = db.query(Expense).filter(Expense.user_id == user_id)

    if min_amount is not None:
        query = query.filter(Expense.amount >= min_amount)

    if max_amount is not None:
        query = query.filter(Expense.amount <= max_amount)

    if from_date is not None:
        query = query.filter(Expense.expense_date >= from_date)

    if to_date is not None:
        query = query.filter(Expense.expense_date <= to_date)

    return query.all()


# -----------------------------------------------------------
# MONTHLY SUMMARY
# -----------------------------------------------------------
def monthly_summary(db: Session, user_id: int, year: int, month: int):

    q = db.query(
        Category.name,
        func.sum(Expense.amount)
    ).join(Category, Expense.category_id == Category.id) \
     .filter(
         Expense.user_id == user_id,
         extract('year', Expense.expense_date) == year,
         extract('month', Expense.expense_date) == month
     ) \
     .group_by(Category.name)

    breakdown = {name: total for name, total in q.all()}
    total_expense = sum(breakdown.values()) if breakdown else 0

    return {
        "year": year,
        "month": month,
        "total_expense": total_expense,
        "category_breakdown": breakdown
    }


# -----------------------------------------------------------
# TOP CATEGORIES
# -----------------------------------------------------------
def top_Expenses(db: Session, user_id: int, limit: int):

    q = db.query(
        Category.name,
        func.sum(Expense.amount).label("total")
    ).join(Category, Expense.category_id == Category.id) \
     .filter(Expense.user_id == user_id) \
     .group_by(Category.name) \
     .order_by(func.sum(Expense.amount).desc()) \
     .limit(limit)

    return [{"category": name, "total": total} for name, total in q.all()]


# -----------------------------------------------------------
# EXPORT TO CSV
# -----------------------------------------------------------
import csv
from io import StringIO

def export_expenses_to_csv(db: Session, user_id: int, start_date: date, end_date: date):

    expenses = (
        db.query(Expense)
        .join(Category)
        .filter(
            Expense.user_id == user_id,
            Expense.expense_date >= start_date,
            Expense.expense_date <= end_date
        )
        .all()
    )

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow(["date", "title", "amount", "category", "notes"])

    for exp in expenses:
        writer.writerow([
            exp.expense_date.isoformat(),
            exp.title,
            exp.amount,
            exp.category.name,
            exp.notes or ""
        ])

    return output.getvalue()




def filter_expenses(
    db: Session,
    user_id: int,
    category_ids=None,
    min_amount=None,
    max_amount=None,
    from_date=None,
    to_date=None,
    keyword: str | None = None,
    page: int = 1,
    page_size: int = 20,
    sort_by: str = "expense_date",
    sort_dir: str = "desc"
):

    query = (
        db.query(Expense)
        .join(Category, Category.id == Expense.category_id)
        .filter(Expense.user_id == user_id)
    )

    # Category filter
    if category_ids:
        query = query.filter(Expense.category_id.in_(category_ids))

    # Amount range
    if min_amount is not None:
        query = query.filter(Expense.amount >= min_amount)

    if max_amount is not None:
        query = query.filter(Expense.amount <= max_amount)

    # Date range
    if from_date:
        query = query.filter(Expense.expense_date >= from_date)

    if to_date:
        query = query.filter(Expense.expense_date <= to_date)

    # Keyword search
    if keyword:
        keywords = keyword.lower().replace(',', ' ').split()

    conditions = []
    for kw in keywords:
        key = f"%{kw}%"
        conditions.append(func.lower(Expense.title).like(key))
        conditions.append(func.lower(Expense.notes).like(key))
        conditions.append(func.lower(Category.name).like(key))

    # OR between conditions
    query = query.filter(or_(*conditions))

    # Sorting
    sort_column = getattr(Expense, sort_by, Expense.expense_date)
    if sort_dir.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # Pagination
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items
    }




