from pydantic import BaseModel
from pydantic.networks import EmailStr

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    id: int | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str
