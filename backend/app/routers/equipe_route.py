import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.depedencias import require_permission
from app.core.database import get_db
from app.core.permissoes import Permissao
from app.model.models import UserInvite
from app.schemas.equipe_schemas import ConviteCreateIn, ConviteCriadoOut, ConviteOut
from app.services import convite_service

router = APIRouter(prefix="/admin/equipe", tags=["Equipe"])

gestor = require_permission(Permissao.EQUIPE_GERENCIAR)


def _convite_out(convite: UserInvite) -> ConviteOut:
    return ConviteOut(
        id=convite.id,
        name=convite.name,
        login=convite.login,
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


@router.post("/convites", response_model=ConviteCriadoOut, status_code=status.HTTP_201_CREATED)
def criar_convite(
    payload: ConviteCreateIn,
    db: Session = Depends(get_db),
    admin=Depends(gestor),
):
    convite, token = convite_service.criar_convite(
        db, admin.restaurant_id, admin.id, payload.name, payload.login, payload.role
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