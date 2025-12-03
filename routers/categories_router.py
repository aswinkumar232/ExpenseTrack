from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from logic.database import get_db
from services.auth_service import get_current_user
from schemas.categories_schemas import CategoryCreate, CategoryOut, CategoryUpdate
from services.categories_service import create_category, get_categories, get_category, update_category, delete_category
from typing import List
from models.users_model import User

category_router = APIRouter(prefix="/categories", tags=["Categories"])

@category_router.post("/", response_model=CategoryOut)
def create(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    
    return create_category(db, data, current_user.id)



# Get all categories optionally filtered by user_id
@category_router.get("/", response_model=List[CategoryOut])
def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_categories(db, user_id=current_user.id)



@category_router.put("/{id}", response_model=CategoryOut)
def update(id: int, data: CategoryUpdate, db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    updated = update_category(db, id, data,current_user.id)
    if not updated:
        raise HTTPException(404, "Category not found")
    return updated

@category_router.delete("/{id}")
def delete_category_route(
    id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    delete_category(db, id, current_user.id)
    return {"detail": "Category deleted successfully."}

