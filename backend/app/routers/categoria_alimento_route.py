import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.depedencias import AuthenticatedUser, require_permission
from app.core.database import get_db
from app.schemas.categoria_alimento_schemas import (
    CategoriaAlimentoCreate,
    CategoriaAlimentoResponse,
    CategoriaAlimentoUpdate,
    CategoriaAlimentoUpdateResponse,
)
from app.services import categoria_alimento_service as service
from app.core.permissoes import Permissao

router = APIRouter(prefix="/categorias", tags=["Categorias de Alimento"])


@router.post("", response_model=CategoriaAlimentoResponse, status_code=status.HTTP_201_CREATED)
def criar_categoria(
    dados: CategoriaAlimentoCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    return service.criar_categoria(db, current_user.restaurant_id, dados)


@router.get("", response_model=list[CategoriaAlimentoResponse])
def listar_categorias(
    tipo: Optional[Literal["composicao", "venda"]] = Query(None, description="Filtra pelo tipo da categoria"),
    grupo: Optional[Literal["prato", "bebida"]] = Query(None, description="Filtra pelo grupo (venda)"),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_LER)),
):
    return service.listar_categorias(db, current_user.restaurant_id, tipo=tipo, grupo=grupo)


@router.get("/{categoria_id}", response_model=CategoriaAlimentoResponse)
def buscar_categoria(
    categoria_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_LER)),
):
    return service.buscar_categoria_por_id(db, current_user.restaurant_id, categoria_id)


@router.put("/{categoria_id}", response_model=CategoriaAlimentoUpdateResponse)
def atualizar_categoria(
    categoria_id: uuid.UUID,
    dados: CategoriaAlimentoUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    return service.atualizar_categoria(db, current_user.restaurant_id, categoria_id, dados)


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover_categoria(
    categoria_id: uuid.UUID,
    mover_para: Optional[uuid.UUID] = Query(None, description="Categoria da mesma seção que recebe os itens"),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    service.remover_categoria(db, current_user.restaurant_id, categoria_id, mover_para=mover_para)