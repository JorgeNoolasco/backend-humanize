from pydantic import BaseModel, ConfigDict, EmailStr, Field

class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    senha: str = Field(min_length=8, max_length=128)
