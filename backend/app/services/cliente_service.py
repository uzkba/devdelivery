import uuid

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.seguranca import hash_password
from app.model.models import Client

TELEFONE_EM_USO = "Já existe cliente com esse telefone"


def normalizar_telefone(phone: str) -> str:
    """Única regra de telefone: sem espaços nas pontas.

    O telefone é o login do cliente, então cadastro, login e troca precisam
    comparar exatamente a mesma string.
    """
    return phone.strip()


def criar_cliente(db: Session, name: str, phone: str, hashed_password: str | None = None) -> Client:
    name = name.strip()
    phone = normalizar_telefone(phone)
    if not name:
        raise HTTPException(status_code=422, detail="Informe o nome.")
    if not 8 <= len(phone) <= 20:
        raise HTTPException(
            status_code=422, detail="O telefone deve ter entre 8 e 20 caracteres."
        )

    existente = db.query(Client).filter(Client.phone == phone).first()
    if existente:
        raise HTTPException(status_code=409, detail=TELEFONE_EM_USO)

    novo_cliente = Client(name=name, phone=phone)
    novo_cliente.hashed_password = hashed_password or hash_password(uuid.uuid4().hex)

    db.add(novo_cliente)
    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        constraint = getattr(getattr(e.orig, "diag", None), "constraint_name", "") or ""
        if "telefone" in constraint or "phone" in constraint:
            raise HTTPException(status_code=409, detail=TELEFONE_EM_USO)
        raise

    db.refresh(novo_cliente)
    return novo_cliente