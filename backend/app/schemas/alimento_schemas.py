"""Alimentos = ingredientes das marmitas. Pratos e bebidas ficam em produto_schemas."""
import uuid
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AlimentoCreate(BaseModel):
    nome: str = Field(..., min_length=1, max_length=120)
    descricao: Optional[str] = Field(None, max_length=300)
    categoria_id: uuid.UUID
    vegetariano: bool = False


class AlimentoUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=1, max_length=120)
    descricao: Optional[str] = Field(None, max_length=300)
    categoria_id: Optional[uuid.UUID] = None
    vegetariano: Optional[bool] = None


class AtivoIn(BaseModel):
    ativo: bool


class AlimentoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    nome: str = Field(validation_alias="name")
    descricao: Optional[str] = Field(default=None, validation_alias="description")
    categoria_id: uuid.UUID = Field(validation_alias="composition_category_id")
    vegetariano: bool = Field(validation_alias="is_vegetarian")
    imagem_url: Optional[str] = Field(default=None, validation_alias="image_url")
    ativo: bool = Field(validation_alias="is_active")
    serve_hoje: bool = Field(validation_alias="serves_today")
    esgotado_hoje: bool = Field(validation_alias="sold_out_today")