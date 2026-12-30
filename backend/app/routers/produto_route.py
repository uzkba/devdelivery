import uuid
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.api.depedencias import AuthenticatedUser, require_permission
from app.core.armazenamento import get_armazenamento, get_armazenamento_opcional
from app.core.database import get_db
from app.core.permissoes import Permissao
from app.model.models import Food
from app.schemas.alimento_schemas import AtivoIn
from app.schemas.produto_schemas import ProdutoCreate, ProdutoOut, ProdutoUpdate
from app.services import produto_service, imagem_service, item_catalogo_service
from app.services import disponibilidade_service as disponibilidade

router = APIRouter(prefix="/produtos", tags=["Produtos"])


def _saida(db: Session, produto: Food) -> Food:
    disponibilidade.anotar_um(db, produto)
    return produto_service.anotar(db, produto.restaurant_id, [produto])[0]


@router.post("", response_model=ProdutoOut, status_code=status.HTTP_201_CREATED)
def criar_produto(
    payload: ProdutoCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    produto = produto_service.criar_produto(db, payload, current_user.restaurant_id)
    return _saida(db, produto)


@router.get("", response_model=List[ProdutoOut])
def listar_produtos(
    grupo: Optional[Literal["prato", "bebida"]] = None,
    categoria_id: Optional[uuid.UUID] = None,
    incluir_inativos: bool = False,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_LER)),
):
    itens = produto_service.listar_produtos(
        db, current_user.restaurant_id, grupo=grupo, categoria_id=categoria_id, incluir_inativos=incluir_inativos
    )
    disponibilidade.anotar_estado_hoje(db, Food, itens)
    return produto_service.anotar(db, current_user.restaurant_id, itens)


@router.get("/{produto_id}", response_model=ProdutoOut)
def detalhar_produto(
    produto_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    return _saida(db, produto_service.get_produto_por_id(db, produto_id, current_user.restaurant_id))


@router.put("/{produto_id}", response_model=ProdutoOut)
def atualizar_produto(
    produto_id: uuid.UUID,
    payload: ProdutoUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    produto = produto_service.atualizar_produto(db, produto_id, payload, current_user.restaurant_id)
    return _saida(db, produto)


@router.patch("/{produto_id}/ativo", response_model=ProdutoOut)
def definir_produto_ativo(
    produto_id: uuid.UUID,
    payload: AtivoIn,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
):
    produto = produto_service.get_produto_por_id(db, produto_id, current_user.restaurant_id)
    item_catalogo_service.definir_ativo(db, produto, payload.ativo)
    return _saida(db, produto)


@router.delete("/{produto_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_produto(
    produto_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
    armazenamento=Depends(get_armazenamento_opcional),
):
    produto = produto_service.get_produto_por_id(db, produto_id, current_user.restaurant_id)
    item_catalogo_service.excluir_item(db, produto, armazenamento)


@router.post("/{produto_id}/imagem", response_model=ProdutoOut)
def enviar_imagem_produto(
    produto_id: uuid.UUID,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
    armazenamento=Depends(get_armazenamento),
):
    produto = produto_service.get_produto_por_id(db, produto_id, current_user.restaurant_id)
    imagem_service.salvar_imagem(db, produto, "alimentos", arquivo, armazenamento)
    return _saida(db, produto)


@router.delete("/{produto_id}/imagem", response_model=ProdutoOut)
def remover_imagem_produto(
    produto_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(require_permission(Permissao.CATALOGO_GERENCIAR)),
    armazenamento=Depends(get_armazenamento),
):
    produto = produto_service.get_produto_por_id(db, produto_id, current_user.restaurant_id)
    imagem_service.remover_imagem(db, produto, armazenamento)
    return _saida(db, produto)