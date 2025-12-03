from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from logic.database import get_db
from services.month_closing_service import close_month, get_closing_status
from services.auth_service import get_current_user

router = APIRouter(prefix="/closing", tags=["Month Closing"])

@router.post("/close-month")
def close_month_route(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    return close_month(db, month, year)


@router.get("/status")
def closing_status_route(
    month: int,
    year: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    return get_closing_status(db, month, year)
