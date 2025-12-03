from sqlalchemy.orm import Session
from fastapi import HTTPException
from models.month_closing_model import MonthClosing

def is_month_closed(db: Session, month: int, year: int):
    record = db.query(MonthClosing).filter(
        MonthClosing.month == month,
        MonthClosing.year == year,
        MonthClosing.is_closed == True
    ).first()

    return record is not None


def close_month(db: Session, month: int, year: int):
    # Already closed?
    existing = db.query(MonthClosing).filter(
        MonthClosing.month == month,
        MonthClosing.year == year
    ).first()

    if existing:
        existing.is_closed = True
    else:
        new_record = MonthClosing(
            month=month,
            year=year,
            is_closed=True
        )
        db.add(new_record)

    db.commit()
    return {"message": f"Month {month}/{year} is now CLOSED."}


def get_closing_status(db: Session, month: int, year: int):
    record = db.query(MonthClosing).filter(
        MonthClosing.month == month,
        MonthClosing.year == year
    ).first()

    if not record:
        return {
            "month": month,
            "year": year,
            "is_closed": False
        }

    return {
        "month": record.month,
        "year": record.year,
        "is_closed": record.is_closed
    }
