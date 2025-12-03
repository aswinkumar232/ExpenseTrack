from sqlalchemy import create_engine
from sqlalchemy.orm import  declarative_base, sessionmaker

DATABASE_URL = "postgresql://postgres:aswin123@localhost:5432/Expensivedb"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

