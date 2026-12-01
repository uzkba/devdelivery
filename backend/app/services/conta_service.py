import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.credenciais import SENHA_MAX_BYTES, motivo_senha_invalida
from app.core.seguranca import hash_password, verify_password
from app.model.models import AdminUser


def _erro(codigo: int, detalhe: str) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def _buscar(db: Session, usuario_id: uuid.UUID) -> AdminUser:
    usuario = db.get(AdminUser, usuario_id)
    if usuario is None:
        raise _erro(404, "Usuário não encontrado.")
    return usuario


def atualizar_perfil(db: Session, usuario_id: uuid.UUID, mudancas: dict) -> AdminUser:
    usuario = _buscar(db, usuario_id)

    if "name" in mudancas:
        nome = mudancas["name"].strip()
        if not 2 <= len(nome) <= 150:
            raise _erro(422, "O nome deve ter entre 2 e 150 caracteres.")
        usuario.name = nome
    if "contact" in mudancas:
        usuario.contact = (mudancas["contact"] or "").strip() or None

    db.commit()
    db.refresh(usuario)
    return usuario


def trocar_senha(
    db: Session, usuario_id: uuid.UUID, senha_atual: str, nova_senha: str
) -> AdminUser:
    usuario = _buscar(db, usuario_id)

    if len(senha_atual.encode("utf-8")) > SENHA_MAX_BYTES or not verify_password(
        senha_atual, usuario.password_hash
    ):
        raise _erro(400, "Senha atual incorreta.")

    motivo = motivo_senha_invalida(nova_senha)
    if motivo is not None:
        raise _erro(422, motivo)
    if verify_password(nova_senha, usuario.password_hash):
        raise _erro(422, "A nova senha deve ser diferente da atual.")

    usuario.password_hash = hash_password(nova_senha)
    usuario.token_version += 1  # derruba as sessões dos outros aparelhos
    db.commit()
    db.refresh(usuario)
    return usuario