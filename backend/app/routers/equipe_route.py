import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Response, status
from app.core.websockets import manager
from sqlalchemy.orm import Session

from app.api.depedencias import require_permission
from app.core.database import get_db
from app.core.permissoes import ROTULO_E_RESUMO_DO_PAPEL, Permissao, permissoes_do_papel
from app.model.models import UserInvite
from app.schemas.equipe_schemas import (
    ConviteCreateIn,
    ConviteCriadoOut,
    ConviteOut,
    MembroOut,
    MembroUpdateIn,
    PapelOut,
)
from app.schemas.redefinicao_schemas import RedefinicaoCriadaOut
from app.services import convite_service, equipe_service, redefinicao_service

router = APIRouter(prefix="/admin/equipe", tags=["Equipe"])

gestor = require_permission(Permissao.EQUIPE_GERENCIAR)


def _convite_out(convite: UserInvite) -> ConviteOut:
    return ConviteOut(
        id=convite.id,
        name=convite.name,
        login=convite.login,
        contact=convite.contact,
        role=convite.role,
        status=convite_service.status_do_convite(convite),
        expires_at=convite.expires_at,
        created_at=convite.created_at,
    )


def _convite_criado_out(convite: UserInvite, token: str) -> ConviteCriadoOut:
    return ConviteCriadoOut(
        **_convite_out(convite).model_dump(),
        token=token,
        path=f"/convite/{token}",
    )


def _membro_out(membro, entregas_em_rota: int) -> MembroOut:
    return MembroOut.model_validate(membro).model_copy(
        update={"entregas_em_rota": entregas_em_rota}
    )


# --- pessoas ---------------------------------------------------------------
@router.get("", response_model=list[MembroOut])
def listar_membros(
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    membros = equipe_service.listar_membros(db, admin.restaurant_id)
    em_rota = equipe_service.contar_entregas_em_rota(db, admin.restaurant_id)
    return [_membro_out(m, em_rota.get(m.id, 0)) for m in membros]


@router.get("/papeis", response_model=list[PapelOut])
def listar_papeis(admin=Depends(gestor)):
    return [
        PapelOut(
            role=papel,
            label=rotulo,
            description=resumo,
            permissions=sorted(p.value for p in permissoes_do_papel(papel)),
        )
        for papel, (rotulo, resumo) in ROTULO_E_RESUMO_DO_PAPEL.items()
    ]


@router.patch("/{membro_id}", response_model=MembroOut)
def atualizar_membro(
    membro_id: uuid.UUID,
    payload: MembroUpdateIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    mudancas = {
        campo: valor
        for campo, valor in payload.model_dump(exclude_unset=True).items()
        if campo == "contact" or valor is not None
    }
    membro, sessoes_revogadas = equipe_service.atualizar_membro(
        db, admin.restaurant_id, admin.id, membro_id, mudancas
    )
    if sessoes_revogadas:
        background_tasks.add_task(manager.desconectar_usuario, membro.id)
    em_rota = equipe_service.contar_entregas_em_rota(db, admin.restaurant_id, [membro.id])
    return _membro_out(membro, em_rota.get(membro.id, 0))


@router.post(
    "/{membro_id}/redefinir-senha",
    response_model=RedefinicaoCriadaOut,
    status_code=status.HTTP_201_CREATED,
)
def gerar_redefinicao_de_senha(
    membro_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    redefinicao, membro, token = redefinicao_service.gerar_link(
        db, admin.restaurant_id, admin.id, membro_id
    )
    return RedefinicaoCriadaOut(
        member_id=membro.id,
        name=membro.name,
        login=membro.login,
        expires_at=redefinicao.expires_at,
        token=token,
        path=f"/redefinir-senha/{token}",
    )


# --- convites --------------------------------------------------------------
@router.post("/convites", response_model=ConviteCriadoOut, status_code=status.HTTP_201_CREATED)
def criar_convite(
    payload: ConviteCreateIn,
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    convite, token = convite_service.criar_convite(
        db,
        admin.restaurant_id,
        admin.id,
        payload.name,
        payload.login,
        payload.role,
        payload.contact,
    )
    return _convite_criado_out(convite, token)


@router.get("/convites", response_model=list[ConviteOut])
def listar_convites(
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    return [_convite_out(c) for c in convite_service.listar_convites(db, admin.restaurant_id)]


@router.post("/convites/{convite_id}/reenviar", response_model=ConviteCriadoOut)
def reenviar_convite(
    convite_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    convite, token = convite_service.reenviar_convite(db, admin.restaurant_id, convite_id)
    return _convite_criado_out(convite, token)


@router.delete("/convites/{convite_id}", status_code=status.HTTP_204_NO_CONTENT)
def revogar_convite(
    convite_id: uuid.UUID,
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    convite_service.revogar_convite(db, admin.restaurant_id, convite_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)