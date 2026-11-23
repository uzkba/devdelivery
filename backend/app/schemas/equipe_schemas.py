import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

PapelConvidavel = Literal["atendente", "caixa", "entregador"]


class ConviteCreateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    login: str = Field(..., min_length=3, max_length=60)
    role: PapelConvidavel


class ConviteOut(BaseModel):
    id: uuid.UUID
    name: str
    login: str
    role: str
    status: Literal["pendente", "expirado"]
    expires_at: datetime
    created_at: datetime


class ConviteCriadoOut(ConviteOut):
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