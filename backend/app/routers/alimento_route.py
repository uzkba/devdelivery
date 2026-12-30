import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.api.depedencias import AuthenticatedUser, require_permission
from app.core.armazenamento import get_armazenamento, get_armazenamento_opcional
from app.core.database import get_db
from app.core.permissoes import Permissao
from app.model.models import Food
from app.schemas.alimento_schemas import AlimentoCreate, AlimentoOut, AlimentoUpdate, AtivoIn
from app.services import alimento_service, imagem_service, item_catalogo_service
from app.services import disponibilidade_service as disponibilidade

router = APIRouter(prefix="/alimentos", tags=["Alimentos"])


def _saida(db: Session, alimento: Food) -> Food:
    return disponibilidade.anotar_um(db, alimento)


@router.post("", response_model=AlimentoOut, status_code=status.HTTP_201_CREATED)
def criar_alimento(
    payload: AlimentoCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    alimento = alimento_service.criar_alimento(db, payload, current_user.restaurant_id)
    return _saida(db, alimento)


@router.get("", response_model=List[AlimentoOut])
def listar_alimentos(
    categoria_id: Optional[uuid.UUID] = None,
    incluir_inativos: bool = False,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_LER)),
):
    itens = alimento_service.listar_alimentos(
        db, current_user.restaurant_id, categoria_id=categoria_id, incluir_inativos=incluir_inativos
    )
    disponibilidade.anotar_estado_hoje(db, Food, itens)
    return itens


@router.get("/{alimento_id}", response_model=AlimentoOut)
def detalhar_alimento(
    alimento_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    return _saida(db, alimento_service.get_alimento_por_id(db, alimento_id, current_user.restaurant_id))


@router.put("/{alimento_id}", response_model=AlimentoOut)
def atualizar_alimento(
    alimento_id: uuid.UUID,
    payload: AlimentoUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    alimento = alimento_service.atualizar_alimento(db, alimento_id, payload, current_user.restaurant_id)
    return _saida(db, alimento)


@router.patch("/{alimento_id}/ativo", response_model=AlimentoOut)
def definir_alimento_ativo(
    alimento_id: uuid.UUID,
    payload: AtivoIn,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    alimento = alimento_service.get_alimento_por_id(db, alimento_id, current_user.restaurant_id)
    item_catalogo_service.definir_ativo(db, alimento, payload.ativo)
    return _saida(db, alimento)


@router.delete("/{alimento_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_alimento(
    alimento_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
    armazenamento=Depends(get_armazenamento_opcional),
):
    alimento = alimento_service.get_alimento_por_id(db, alimento_id, current_user.restaurant_id)
    item_catalogo_service.excluir_item(db, alimento, armazenamento)


@router.post("/{alimento_id}/imagem", response_model=AlimentoOut)
def enviar_imagem_alimento(
    alimento_id: uuid.UUID,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
    armazenamento=Depends(get_armazenamento),
):
    alimento = alimento_service.get_alimento_por_id(db, alimento_id, current_user.restaurant_id)
    imagem_service.salvar_imagem(db, alimento, "alimentos", arquivo, armazenamento)
    return _saida(db, alimento)


@router.delete("/{alimento_id}/imagem", response_model=AlimentoOut)
def remover_imagem_alimento(
    alimento_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
    armazenamento=Depends(get_armazenamento),
):
    alimento = alimento_service.get_alimento_por_id(db, alimento_id, current_user.restaurant_id)
    imagem_service.remover_imagem(db, alimento, armazenamento)
    return _saida(db, alimento)