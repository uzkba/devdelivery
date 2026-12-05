import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.model.models import AdminUser, Order, OrderStatus

STATUS_EM_ROTA = "SAIU_PARA_ENTREGA"
ORDEM_DO_PAPEL = {"admin": 0, "atendente": 1, "caixa": 2, "entregador": 3}


def _erro(codigo: int, detalhe: str) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def listar_membros(db: Session, restaurant_id: uuid.UUID) -> list[AdminUser]:
    membros = db.query(AdminUser).filter(AdminUser.restaurant_id == restaurant_id).all()
    return sorted(
        membros,
        key=lambda m: (not m.is_active, ORDEM_DO_PAPEL.get(m.role, 9), m.name.lower()),
    )


def contar_entregas_em_rota(
    db: Session,
    restaurant_id: uuid.UUID,
    membro_ids: list[uuid.UUID] | None = None,
) -> dict[uuid.UUID, int]:
    consulta = (
        select(Order.driver_id, func.count(Order.id))
        .join(OrderStatus, OrderStatus.id == Order.status_id)
        .where(
            Order.restaurant_id == restaurant_id,
            Order.driver_id.is_not(None),
            OrderStatus.code == STATUS_EM_ROTA,
        )
        .group_by(Order.driver_id)
    )
    if membro_ids is not None:
        consulta = consulta.where(Order.driver_id.in_(membro_ids))
    return {driver_id: total for driver_id, total in db.execute(consulta).all()}


def _buscar(db: Session, restaurant_id: uuid.UUID, membro_id: uuid.UUID) -> AdminUser:
    membro = (
        db.query(AdminUser)
        .filter(AdminUser.id == membro_id, AdminUser.restaurant_id == restaurant_id)
        .first()
    )
    if membro is None:
        raise _erro(404, "Pessoa não encontrada.")
    return membro


def atualizar_membro(
    db: Session,
    restaurant_id: uuid.UUID,
    ator_id: uuid.UUID,
    membro_id: uuid.UUID,
    mudancas: dict,
) -> tuple[AdminUser, bool]:
    membro = _buscar(db, restaurant_id, membro_id)
    admins_ativos = {
        linha.id
        for linha in db.query(AdminUser.id)
        .filter(
            AdminUser.restaurant_id == restaurant_id,
            AdminUser.role == "admin",
            AdminUser.is_active.is_(True),
        )
        .with_for_update()
        .all()
    }

    nome = None
    if "name" in mudancas:
        nome = mudancas["name"].strip()
        if not 2 <= len(nome) <= 150:
            raise _erro(422, "O nome deve ter entre 2 e 150 caracteres.")

    novo_papel = mudancas.get("role", membro.role)
    novo_ativo = mudancas.get("is_active", membro.is_active)

    if membro.id == ator_id and not novo_ativo:
        raise _erro(409, "Você não pode desativar o próprio acesso.")

    deixa_de_ser_admin_ativo = membro.id in admins_ativos and (
        novo_papel != "admin" or not novo_ativo
    )
    if deixa_de_ser_admin_ativo and len(admins_ativos) == 1:
        raise _erro(
            409,
            "Esta é a única pessoa administradora ativa. "
            "Torne outra pessoa administradora antes de mudar.",
        )

    mudou_papel = novo_papel != membro.role
    desativando = membro.is_active and not novo_ativo

    if nome is not None:
        membro.name = nome
    if "contact" in mudancas:
        membro.contact = (mudancas["contact"] or "").strip() or None
    membro.role = novo_papel
    membro.is_active = novo_ativo

    sessoes_revogadas = mudou_papel or desativando
    if sessoes_revogadas:
        membro.token_version += 1

    db.commit()
    db.refresh(membro)
    return membro, sessoes_revogadas