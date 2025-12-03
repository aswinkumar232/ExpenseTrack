from sqlalchemy.orm import Session
from sqlalchemy import func
from models.budget_alert_model import BudgetAlert
from models.expenses_model import Expense
from models.budget_model import Budget

def check_and_trigger_budget_alert(db: Session, category_id: int, user_id: int, month: int, year: int):
    # Total spent for this category for the month
    total_spent = db.query(func.sum(Expense.amount)).filter(
        Expense.category_id == category_id,
        Expense.user_id == user_id,
        Expense.month == month,
        Expense.year == year
    ).scalar() or 0

    # Get the monthly budget
    budget = db.query(Budget).filter(
        Budget.category_id == category_id,
        Budget.month == month,
        Budget.year == year,
        Budget.user_id == user_id
    ).first()

    if not budget:
        return  # No budget = no alert

    limit_amount = budget.amount_limit

    # Calculate percentage used
    percentage_used = (total_spent / limit_amount) * 100

    alert_type = None
    if 80 <= percentage_used < 100:
        alert_type = "warning"
    elif percentage_used == 100:
        alert_type = "critical"
    elif percentage_used > 100:
        alert_type = "exceeded"

    if not alert_type:
        return

    # Avoid duplicate alerts for same user/month/category/type
    existing_alert = db.query(BudgetAlert).filter(
        BudgetAlert.category_id == category_id,
        BudgetAlert.month == month,
        BudgetAlert.year == year,
        BudgetAlert.alert_type == alert_type,
        BudgetAlert.user_id == user_id    # FIXED
    ).first()

    if existing_alert:
        return

    # Create alert
    alert = BudgetAlert(
        user_id=user_id,
        category_id=category_id,
        month=month,
        year=year,
        alert_type=alert_type,
        current_spent_amount=total_spent
    )

    db.add(alert)
    db.commit()
    db.refresh(alert)

    return alert
