from pydantic import BaseModel, Field, model_validator


class LoginRequest(BaseModel):
    login: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=3, max_length=128)


class RegisterRequest(BaseModel):
    login: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=4, max_length=128)
    password_confirm: str = Field(min_length=4, max_length=128)

    @model_validator(mode="after")
    def check_passwords_match(self) -> "RegisterRequest":
        if self.password != self.password_confirm:
            raise ValueError("Пароли не совпадают")
        return self