from sqlalchemy import Column, Integer, Boolean
from logic.database import Base

class MonthClosing(Base):
    __tablename__ = "month_closing"

    id = Column(Integer, primary_key=True, index=True)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    is_closed = Column(Boolean, default=False)
