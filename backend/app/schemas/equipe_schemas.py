import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PapelConvidavel = Literal["atendente", "caixa", "entregador"]
PapelAtribuivel = Literal["admin", "atendente", "caixa", "entregador"]


class ConviteCreateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    login: str | None = Field(None, max_length=60)
    contact: str | None = Field(None, max_length=150)
    role: PapelConvidavel


class ConviteOut(BaseModel):
    id: uuid.UUID
    name: str
    login: str
    contact: str | None
    role: str
    status: Literal["pendente", "expirado"]
    expires_at: datetime
    created_at: datetime


class ConviteCriadoOut(ConviteOut):
    """Única resposta que carrega o token em texto. Ele não é recuperável depois."""

    token: str
    path: str


class ConviteConsultaOut(BaseModel):
    name: str
    login: str
    role: str
    restaurant_name: str
    expires_at: datetime


class AceitarConviteIn(BaseModel):
    password: str = Field(..., min_length=1)


class MembroOut(BaseModel):
    id: uuid.UUID
    name: str
    login: str
    contact: str | None
    role: str
    is_active: bool
    created_at: datetime | None
    entregas_em_rota: int = 0

    model_config = ConfigDict(from_attributes=True)


class MembroUpdateIn(BaseModel):
    """Só os campos enviados mudam. `contact: null` limpa o contato."""

    name: str | None = Field(None, max_length=150)
    contact: str | None = Field(None, max_length=150)
    role: PapelAtribuivel | None = None
    is_active: bool | None = None


class PapelOut(BaseModel):
    role: str
    label: str
    description: str
    permissions: list[str]