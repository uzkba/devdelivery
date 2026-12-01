import uuid

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.credenciais import SENHA_MAX_BYTES, motivo_senha_invalida
from app.core.seguranca import hash_password, verify_password
from app.model.models import Client
from app.services.cliente_service import TELEFONE_EM_USO, normalizar_telefone


def _erro(codigo: int, detalhe: str) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


def buscar(db: Session, client_id: uuid.UUID) -> Client:
    cliente = db.get(Client, client_id)
    if cliente is None:
        raise _erro(404, "Cliente não encontrado.")
    return cliente


def _senha_confere(cliente: Client, senha: str) -> bool:
    if len(senha.encode("utf-8")) > SENHA_MAX_BYTES:
        return False
    return verify_password(senha, cliente.hashed_password)


def atualizar_perfil(db: Session, client_id: uuid.UUID, mudancas: dict) -> Client:
    cliente = buscar(db, client_id)

    nome = None
    if "name" in mudancas:
        nome = mudancas["name"].strip()
        if not 1 <= len(nome) <= 150:
            raise _erro(422, "O nome deve ter entre 1 e 150 caracteres.")

    telefone = None
    if "phone" in mudancas:
        candidato = normalizar_telefone(mudancas["phone"])
        if not 8 <= len(candidato) <= 20:
            raise _erro(422, "O telefone deve ter entre 8 e 20 caracteres.")
        if candidato != cliente.phone:
            senha = mudancas.get("current_password")
            if not senha:
                raise _erro(400, "Informe a senha atual para trocar o telefone.")
            if not _senha_confere(cliente, senha):
                raise _erro(400, "Senha atual incorreta.")
            em_uso = (
                db.query(Client.id)
                .filter(Client.phone == candidato, Client.id != cliente.id)
                .first()
            )
            if em_uso is not None:
                raise _erro(409, TELEFONE_EM_USO)
            telefone = candidato

    if nome is not None:
        cliente.name = nome
    if telefone is not None:
        cliente.phone = telefone

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _erro(409, TELEFONE_EM_USO)
    db.refresh(cliente)
    return cliente


def trocar_senha(
    db: Session, client_id: uuid.UUID, senha_atual: str, nova_senha: str
) -> Client:
    cliente = buscar(db, client_id)

    if not _senha_confere(cliente, senha_atual):
        raise _erro(400, "Senha atual incorreta.")

    motivo = motivo_senha_invalida(nova_senha)
    if motivo is not None:
        raise _erro(422, motivo)
    if verify_password(nova_senha, cliente.hashed_password):
        raise _erro(422, "A nova senha deve ser diferente da atual.")

    cliente.hashed_password = hash_password(nova_senha)
    cliente.token_version += 1
    db.commit()
    db.refresh(cliente)
    return cliente