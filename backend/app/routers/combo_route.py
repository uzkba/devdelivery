import uuid

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissoes import Permissao
from app.core.armazenamento import get_armazenamento, get_armazenamento_opcional
from app.api.depedencias import require_permission
from app.model.models import Combo
from app.schemas.autenticacao_schemas import AuthenticatedUser
from app.schemas.combo_schemas import ComboIn, ComboListOut, ComboOut
from app.schemas.marmita_schemas import AtivoIn
from app.services import combo_service as service, disponibilidade_service as disponibilidade, imagem_service
from app.services.contagem_pedidos import anotar_pedidos_30d

router = APIRouter(prefix="/admin/combos", tags=["Admin - Combos"])

require_admin = require_permission(Permissao.CATALOGO_GERENCIAR)
require_leitura = require_permission(Permissao.CATALOGO_LER)

def _saida(db: Session, combo: Combo):
    disponibilidade.anotar_um(db, combo)
    return anotar_pedidos_30d(db, combo.restaurant_id, "combo", [combo])[0]


@router.post("", response_model=ComboOut, status_code=status.HTTP_201_CREATED)
def criar_combo(
    payload: ComboIn,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    combo = service.create_combo(db, admin.restaurant_id, payload)
    return _saida(db, combo)


@router.get("", response_model=ComboListOut)
def listar_combos(
    ativo: bool | None = None,
    busca: str | None = Query(default=None, max_length=80),
    limite: int = Query(default=50, ge=1, le=100),
    deslocamento: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    usuario: AuthenticatedUser = Depends(require_leitura),
):
    items, total = service.list_combos(
        db,
        usuario.restaurant_id,
        active=ativo,
        search=busca,
        limit=limite,
        offset=deslocamento,
    )
    disponibilidade.anotar_estado_hoje(db, Combo, items)
    anotar_pedidos_30d(db, usuario.restaurant_id, "combo", items)
    return {"itens": items, "total": total}


@router.get("/{combo_id}", response_model=ComboOut)
def buscar_combo(
    combo_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    combo = service.get_combo(db, admin.restaurant_id, combo_id)
    return _saida(db, combo)


@router.put("/{combo_id}", response_model=ComboOut)
def atualizar_combo(
    combo_id: uuid.UUID,
    payload: ComboIn,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    combo = service.update_combo(db, admin.restaurant_id, combo_id, payload)
    return _saida(db, combo)


@router.patch("/{combo_id}/ativo", response_model=ComboOut)
def alternar_combo_ativo(
    combo_id: uuid.UUID,
    payload: AtivoIn,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
):
    combo = service.set_combo_active(db, admin.restaurant_id, combo_id, payload.ativo)
    return _saida(db, combo)


@router.delete("/{combo_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir_combo(
    combo_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
    armazenamento=Depends(get_armazenamento_opcional),
):
    imagem_url = service.get_combo(db, admin.restaurant_id, combo_id).image_url
    service.delete_combo(db, admin.restaurant_id, combo_id)
    imagem_service.apagar_arquivo_do_item(armazenamento, imagem_url)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{combo_id}/imagem", response_model=ComboOut)
def enviar_imagem_combo(
    combo_id: uuid.UUID,
    arquivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
    armazenamento=Depends(get_armazenamento),
):
    combo = service.get_combo(db, admin.restaurant_id, combo_id)
    imagem_service.salvar_imagem(db, combo, "combos", arquivo, armazenamento)
    return _saida(db, combo)


@router.delete("/{combo_id}/imagem", response_model=ComboOut)
def remover_imagem_combo(
    combo_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_admin),
    armazenamento=Depends(get_armazenamento),
):
    combo = service.get_combo(db, admin.restaurant_id, combo_id)
    imagem_service.remover_imagem(db, combo, armazenamento)
    return _saida(db, combo)