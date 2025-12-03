from fastapi import FastAPI
from logic.database import Base, engine
from routers.categories_router import  category_router 
from routers.expense_router import expense_router
from routers.budget_router import router as budget_router
from routers.auth_router import router as auth_router
from routers.month_closing_router import router as closing_router


Base.metadata.create_all(bind=engine)

app = FastAPI(title="Expense Tracker API")

app.include_router(auth_router)
app.include_router(category_router)
app.include_router(budget_router)
app.include_router(expense_router)
app.include_router(closing_router)

@app.get("/")
def root():
    print("test")
    return {"message": "Welcome to the Expense Tracker API"}
