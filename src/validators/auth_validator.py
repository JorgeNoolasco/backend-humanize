from pydantic import BaseModel, EmailStr, Field

class LoginInput(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)
