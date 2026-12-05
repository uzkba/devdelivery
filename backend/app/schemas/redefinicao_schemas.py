import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class RedefinicaoCriadaOut(BaseModel):
    member_id: uuid.UUID
    name: str
    login: str
    expires_at: datetime
    token: str
    path: str


class RedefinicaoConsultaOut(BaseModel):
    name: str
    login: str
    restaurant_name: str
    expires_at: datetime


class RedefinirSenhaIn(BaseModel):
    password: str = Field(..., min_length=1)


class RedefinicaoConcluidaOut(BaseModel):
    message: str
    login: str