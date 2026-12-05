import uuid

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    login: str = Field(..., description="Login (usuário) do AdminUser")
    password: str = Field(..., min_length=1)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class AuthenticatedUser(BaseModel):
    id: uuid.UUID
    login: str
    name: str
    contact: str | None = None
    role: str
    restaurant_id: uuid.UUID
    permissions: list[str] = Field(default_factory=list)


class PerfilUpdateIn(BaseModel):
    name: str | None = Field(None, max_length=150)
    contact: str | None = Field(None, max_length=150)


class TrocarSenhaIn(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=1)
