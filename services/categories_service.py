from fastapi import HTTPException
from sqlalchemy.orm import Session
from models.categoreies_models import Category
from schemas.categories_schemas import CategoryCreate, CategoryUpdate
from sqlalchemy import func
from models.categoreies_models import Category
from models.expenses_model import Expense

def create_category(db: Session, data: CategoryCreate, user_id: int):
    category = Category(**data.dict(), user_id=user_id)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def get_categories(db: Session, user_id: int | None = None):
    query = db.query(Category)
    if user_id:
        query = query.filter(Category.user_id == user_id)
    return query.all()

def get_category(db: Session, category_id: int, user_id: int):
    return db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == user_id
    ).first()

def update_category(db: Session, category_id: int, data: CategoryUpdate, user_id: int):
    category = get_category(db, category_id, user_id)
    if not category:
        return None

    for key, value in data.dict(exclude_unset=True).items():
        setattr(category, key, value)

    db.commit()
    db.refresh(category)
    return category



def delete_category(db: Session, category_id: int, user_id: int):
    # 1️⃣ Get the category
    category = db.query(Category).filter(
        Category.id == category_id,
        Category.user_id == user_id
    ).first()

    if not category:
        raise HTTPException(404, "Category not found.")

    # 2️⃣ Check if any related expenses exist (excluding soft-deleted if applicable)
    expenses_exist = db.query(Expense).filter(
        Expense.category_id == category_id,
        Expense.user_id == user_id,
        Expense.is_deleted == False
        # Uncomment the next line if you use soft delete
        # Expense.is_deleted == False
    ).first()

    if expenses_exist:
        raise HTTPException(
            400,
            "Cannot delete category. Expenses are linked to this category."
        )

    # 3️⃣ Delete the category
    category.is_deleted = True
    db.commit()
    db.refresh(category)
    return category


