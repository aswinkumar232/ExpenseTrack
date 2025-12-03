from pydantic import BaseModel


class CategoryBase(BaseModel):
    name: str
    description: str | None = None
   

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class CategoryOut(CategoryBase):
    user_id: int

    class Config:
        from_attributes = True