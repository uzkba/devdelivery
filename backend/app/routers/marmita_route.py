import uuid
from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session
from app.model.models import MealBox, MealBoxKind
from app.core.database import get_db
from app.core.permissoes import Permissao
from app.core.armazenamento import get_armazenamento, get_armazenamento_opcional
from app.api.depedencias import require_permission
from app.schemas.autenticacao_schemas import AuthenticatedUser
from app.schemas.marmita_schemas import (
    AtivoIn,
    MarmitaIn,
    MarmitaListOut,
    MarmitaOut,
)
from app.services import marmita_service as service, disponibilidade_service as disponibilidade, imagem_service
from app.services.contagem_pedidos import anotar_pedidos_30d


router = APIRouter(prefix="/admin/marmitas", tags=["Admin - Marmitas"])

require_admin = require_permission(Permissao.CATALOGO_GERENCIAR)
require_leitura = require_permission(Permissao.CATALOGO_LER)


def _saida(db: Session, marmita: MealBox):
    disponibilidade.anotar_um(db, marmita)
    return anotar_pedidos_30d(db, marmita.restaurant_id, "marmita", [marmita])[0]


@router.post("", response_model=MarmitaOut, status_code=status.HTTP_201_CREATED)
def criar_marmita(
    payload: MarmitaIn,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    marmita = service.create_meal_box(db, admin.restaurant_id, payload)
    return _saida(db, marmita)


@router.get("", response_model=MarmitaListOut)
def listar_marmitas(
    tipo: MealBoxKind | None = None,
    ativo: bool | None = None,
    busca: str | None = Query(default=None, max_length=80),
    limite: int = Query(default=50, ge=1, le=100),
    deslocamento: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    usuario: AuthenticatedUser = Depends(require_leitura),
):
    items, total = service.list_meal_boxes(
        db,
        usuario.restaurant_id,
        kind=tipo,
        active=ativo,
        search=busca,
        limit=limite,
        offset=deslocamento,
    )
    disponibilidade.anotar_estado_hoje(db, MealBox, items)
    anotar_pedidos_30d(db, usuario.restaurant_id, "marmita", items)
    return {"itens": items, "total": total}


@router.get("/{marmita_id}", response_model=MarmitaOut)
def buscar_marmita(
    marmita_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    marmita = service.get_meal_box(db, admin.restaurant_id, marmita_id)
    return _saida(db, marmita)


@router.put("/{marmita_id}", response_model=MarmitaOut)
def atualizar_marmita(
    marmita_id: uuid.UUID,
    payload: MarmitaIn,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    marmita = service.update_meal_box(db, admin.restaurant_id, marmita_id, payload)
    return _saida(db, marmita)


@router.patch("/{marmita_id}/ativo", response_model=MarmitaOut)
def alternar_marmita_ativa(
    marmita_id: uuid.UUID,
    payload: AtivoIn,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    marmita = service.set_meal_box_active(db, admin.restaurant_id, marmita_id, payload.ativo)
    return _saida(db, marmita)


@router.delete("/{marmita_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_marmita(
    marmita_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
    armazenamento=Depends(get_armazenamento_opcional),
):
    imagem_url = service.get_meal_box(db, admin.restaurant_id, marmita_id).image_url
    service.delete_meal_box(db, admin.restaurant_id, marmita_id)
    imagem_service.apagar_arquivo_do_item(armazenamento, imagem_url)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{marmita_id}/imagem", response_model=MarmitaOut)
def enviar_imagem_marmita(
    marmita_id: uuid.UUID,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
    armazenamento=Depends(get_armazenamento),
):
    marmita = service.get_meal_box(db, admin.restaurant_id, marmita_id)
    imagem_service.salvar_imagem(db, marmita, "marmitas", arquivo, armazenamento)
    return _saida(db, marmita)


@router.delete("/{marmita_id}/imagem", response_model=MarmitaOut)
def remover_imagem_marmita(
    marmita_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
    armazenamento=Depends(get_armazenamento),
):
    marmita = service.get_meal_box(db, admin.restaurant_id, marmita_id)
    imagem_service.remover_imagem(db, marmita, armazenamento)
    return _saida(db, marmita)