import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.credenciais import motivo_senha_invalida
from app.core.seguranca import hash_password
from app.model.models import AdminUser, PasswordReset

REDEFINICAO_VALIDADE_HORAS = 24


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _erro(codigo: int, detalhe: str) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def _exigir_ativo(usuario: AdminUser | None) -> None:
    if usuario is None or not usuario.is_active:
        raise _erro(
            409,
            "Esta conta está desativada. Procure o administrador do restaurante.",
        )


def revogar_pendentes(db: Session, usuario_id: uuid.UUID) -> None:
    db.execute(
        update(PasswordReset)
        .where(
            PasswordReset.user_id == usuario_id,
            PasswordReset.used_at.is_(None),
            PasswordReset.revoked_at.is_(None),
        )
        .values(revoked_at=_agora())
    )


def gerar_link(
    db: Session,
    restaurant_id: uuid.UUID,
    ator_id: uuid.UUID,
    membro_id: uuid.UUID,
) -> tuple[PasswordReset, AdminUser, str]:
    membro = (
        db.query(AdminUser)
        .filter(AdminUser.id == membro_id, AdminUser.restaurant_id == restaurant_id)
        .first()
    )
    if membro is None:
        raise _erro(404, "Pessoa não encontrada.")
    if membro.id == ator_id:
        raise _erro(
            409,
            "Para trocar a sua própria senha, use a opção de trocar senha da sua conta.",
        )
    if not membro.is_active:
        raise _erro(
            409, "Esta pessoa está desativada. Reative o acesso antes de gerar o link."
        )

    revogar_pendentes(db, membro.id)

    token = secrets.token_urlsafe(32)
    redefinicao = PasswordReset(
        user_id=membro.id,
        token_hash=_hash_token(token),
        expires_at=_agora() + timedelta(hours=REDEFINICAO_VALIDADE_HORAS),
        created_by=ator_id,
    )
    db.add(redefinicao)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _erro(409, "Outro link acabou de ser gerado para esta pessoa. Tente de novo.")
    db.refresh(redefinicao)
    db.refresh(membro)
    return redefinicao, membro, token


def obter_redefinicao_valida(
    db: Session, token: str, bloquear: bool = False
) -> PasswordReset:
    consulta = select(PasswordReset).where(PasswordReset.token_hash == _hash_token(token))
    if bloquear:
        consulta = consulta.with_for_update()
    redefinicao = db.scalar(consulta)

    if redefinicao is None:
        raise _erro(404, "Link de redefinição não encontrado.")
    if redefinicao.used_at is not None:
        raise _erro(410, "Este link já foi utilizado.")
    if redefinicao.revoked_at is not None:
        raise _erro(410, "Este link foi cancelado. Peça um novo ao administrador.")
    if redefinicao.expires_at <= _agora():
        raise _erro(410, "Este link expirou. Peça um novo ao administrador.")
    return redefinicao


def consultar(db: Session, token: str) -> tuple[PasswordReset, AdminUser]:
    redefinicao = obter_redefinicao_valida(db, token)
    usuario = db.get(AdminUser, redefinicao.user_id)
    _exigir_ativo(usuario)
    return redefinicao, usuario


def concluir(db: Session, token: str, nova_senha: str) -> AdminUser:
    redefinicao = obter_redefinicao_valida(db, token, bloquear=True)

    usuario = db.scalar(
        select(AdminUser).where(AdminUser.id == redefinicao.user_id).with_for_update()
    )
    _exigir_ativo(usuario)

    motivo = motivo_senha_invalida(nova_senha)
    if motivo is not None:
        raise _erro(422, motivo)

    usuario.password_hash = hash_password(nova_senha)
    usuario.token_version += 1
    redefinicao.used_at = _agora()
    db.commit()
    db.refresh(usuario)
    return usuario


class RedefinicaoOperadorError(Exception):
    """Erro de regra do script de operador (não é HTTP)."""


def redefinir_senha_do_operador(db: Session, login: str, nova_senha: str) -> AdminUser:
    login = login.strip()
    usuario = db.scalar(
        select(AdminUser)
        .where(func.lower(AdminUser.login) == login.lower())
        .with_for_update()
    )
    if usuario is None:
        raise RedefinicaoOperadorError(f"Nenhuma pessoa encontrada com o login '{login}'.")
    if not usuario.is_active:
        raise RedefinicaoOperadorError(
            f"A conta '{usuario.login}' está desativada. Reative o acesso antes de redefinir a senha."
        )

    motivo = motivo_senha_invalida(nova_senha)
    if motivo is not None:
        raise RedefinicaoOperadorError(motivo)

    usuario.password_hash = hash_password(nova_senha)
    usuario.token_version += 1
    revogar_pendentes(db, usuario.id)
    db.commit()
    db.refresh(usuario)
    return usuario