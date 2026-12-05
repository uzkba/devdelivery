import hashlib
import secrets
import uuid
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.credenciais import motivo_login_invalido, motivo_senha_invalida
from app.core.seguranca import hash_password
from app.model.models import AdminUser, UserInvite

CONVITE_VALIDADE_HORAS = 72
PAPEIS_CONVIDAVEIS = ("atendente", "caixa", "entregador")


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _erro(codigo: int, detalhe: str) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def status_do_convite(convite: UserInvite) -> str:
    return "expirado" if convite.expires_at <= _agora() else "pendente"


def _login_em_uso(db: Session, login: str) -> bool:
    return (
        db.query(AdminUser.id).filter(func.lower(AdminUser.login) == login.lower()).first()
        is not None
    )


def _convite_pendente_do_login(db: Session, login: str) -> UserInvite | None:
    return (
        db.query(UserInvite)
        .filter(
            func.lower(UserInvite.login) == login.lower(),
            UserInvite.used_at.is_(None),
            UserInvite.revoked_at.is_(None),
            UserInvite.expires_at > _agora(),
        )
        .first()
    )


def _login_sugerido(db: Session, name: str) -> str:
    texto = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    palavras = re.findall(r"[a-z0-9]+", texto.lower())
    if len(palavras) >= 2:
        base = f"{palavras[0]}.{palavras[-1]}"
    elif palavras:
        base = palavras[0]
    else:
        base = "usuario"
    base = base[:50]
    if len(base) < 3:
        base = "usuario"

    candidato = base
    n = 1
    while _login_em_uso(db, candidato) or _convite_pendente_do_login(db, candidato) is not None:
        n += 1
        candidato = f"{base}{n}"
    return candidato


def _do_restaurante(db: Session, convite_id: uuid.UUID, restaurant_id: uuid.UUID) -> UserInvite:
    convite = (
        db.query(UserInvite)
        .filter(UserInvite.id == convite_id, UserInvite.restaurant_id == restaurant_id)
        .first()
    )
    if convite is None:
        raise _erro(404, "Convite não encontrado.")
    return convite


def _exigir_em_aberto(convite: UserInvite) -> None:
    if convite.used_at is not None:
        raise _erro(409, "Este convite já foi aceito.")
    if convite.revoked_at is not None:
        raise _erro(409, "Este convite foi revogado.")


def criar_convite(
    db: Session,
    restaurant_id: uuid.UUID,
    criador_id: uuid.UUID,
    name: str,
    login: str | None,
    role: str,
    contact: str | None = None,
) -> tuple[UserInvite, str]:
    name = name.strip()
    contact = (contact or "").strip() or None
    login = (login or "").strip()
    if not 2 <= len(name) <= 150:
        raise _erro(422, "O nome deve ter entre 2 e 150 caracteres.")
    if role not in PAPEIS_CONVIDAVEIS:
        raise _erro(422, "Papel inválido para convite.")

    if login:
        motivo = motivo_login_invalido(login)
        if motivo is not None:
            raise _erro(422, motivo)
        if _login_em_uso(db, login):
            raise _erro(409, f"O login '{login}' já está em uso.")
        if _convite_pendente_do_login(db, login) is not None:
            raise _erro(
                409,
                "Já existe um convite pendente para este login. Reenvie ou revogue o anterior.",
            )
    else:
        login = _login_sugerido(db, name)

    token = secrets.token_urlsafe(32)
    convite = UserInvite(
        restaurant_id=restaurant_id,
        name=name,
        login=login,
        contact=contact,
        role=role,
        token_hash=_hash_token(token),
        expires_at=_agora() + timedelta(hours=CONVITE_VALIDADE_HORAS),
        created_by=criador_id,
    )
    db.add(convite)
    db.commit()
    db.refresh(convite)
    return convite, token


def listar_convites(db: Session, restaurant_id: uuid.UUID) -> list[UserInvite]:
    return (
        db.query(UserInvite)
        .filter(
            UserInvite.restaurant_id == restaurant_id,
            UserInvite.used_at.is_(None),
            UserInvite.revoked_at.is_(None),
        )
        .order_by(UserInvite.created_at.desc())
        .all()
    )


def reenviar_convite(
    db: Session, restaurant_id: uuid.UUID, convite_id: uuid.UUID
) -> tuple[UserInvite, str]:
    convite = _do_restaurante(db, convite_id, restaurant_id)
    _exigir_em_aberto(convite)
    if _login_em_uso(db, convite.login):
        raise _erro(409, f"O login '{convite.login}' já está em uso.")

    token = secrets.token_urlsafe(32)
    convite.token_hash = _hash_token(token)
    convite.expires_at = _agora() + timedelta(hours=CONVITE_VALIDADE_HORAS)
    db.commit()
    db.refresh(convite)
    return convite, token


def revogar_convite(db: Session, restaurant_id: uuid.UUID, convite_id: uuid.UUID) -> None:
    convite = _do_restaurante(db, convite_id, restaurant_id)
    _exigir_em_aberto(convite)
    convite.revoked_at = _agora()
    db.commit()


def obter_convite_valido(db: Session, token: str, bloquear: bool = False) -> UserInvite:
    consulta = select(UserInvite).where(UserInvite.token_hash == _hash_token(token))
    if bloquear:
        consulta = consulta.with_for_update()
    convite = db.scalar(consulta)

    if convite is None:
        raise _erro(404, "Convite não encontrado.")
    if convite.used_at is not None:
        raise _erro(410, "Este convite já foi utilizado.")
    if convite.revoked_at is not None:
        raise _erro(410, "Este convite foi cancelado. Peça um novo ao administrador.")
    if convite.expires_at <= _agora():
        raise _erro(410, "Este convite expirou. Peça um novo ao administrador.")
    return convite


def aceitar_convite(db: Session, token: str, senha: str) -> AdminUser:
    motivo = motivo_senha_invalida(senha)
    if motivo is not None:
        raise _erro(422, motivo)

    convite = obter_convite_valido(db, token, bloquear=True)
    if _login_em_uso(db, convite.login):
        raise _erro(409, "Este login já está em uso. Peça um novo convite ao administrador.")

    usuario = AdminUser(
        restaurant_id=convite.restaurant_id,
        name=convite.name,
        login=convite.login,
        contact=convite.contact,
        password_hash=hash_password(senha),
        role=convite.role,
        is_active=True,
    )
    db.add(usuario)
    convite.used_at = _agora()
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _erro(409, "Este login já está em uso. Peça um novo convite ao administrador.")
    db.refresh(usuario)
    return usuario