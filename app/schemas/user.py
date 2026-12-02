from pydantic import BaseModel, EmailStr


class UserLogin(BaseModel):
    login: str
    password: str


class UserOut(BaseModel):
    id: int
    login: str
    first_name: str
    last_name: str
    email: str
    role: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"