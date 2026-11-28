from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.depedencias import (
    AuthenticatedClient,
    get_current_client,
    require_permission,
)
from app.core.database import get_db
from app.core.permissoes import Permissao
from app.core.seguranca import (
    hash_password,
    verify_password,
    create_access_token as create_access_token_cliente,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
from app.core.websockets import manager
from app.core.credenciais import motivo_senha_invalida
from app.schemas.autenticacao_schemas import AuthenticatedUser, TokenResponse
from app.schemas.cliente_schemas import (
    ClienteCreate,
    ClienteOut,
    ClienteRegistrarIn,
    ClienteLoginIn,
    ClienteTrocarSenhaIn,
    ClienteUpdateIn,
)
from app.model.models import Client
from app.services import cliente_service, conta_cliente_service


router = APIRouter(prefix="/clientes", tags=["Clientes"])


def gerar_token_cliente(cliente: Client) -> TokenResponse:
    expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token_cliente(
        data={"sub": str(cliente.id), "type": "client", "tv": cliente.token_version},
        expires_delta=expires,
    )
    return TokenResponse(
        access_token=token,
        expires_in=int(expires.total_seconds()),
    )


@router.post("/", response_model=ClienteOut, status_code=status.HTTP_201_CREATED)
def criar_cliente(
    cliente: ClienteCreate,
    db: Session = Depends(get_db),
    admin: AuthenticatedUser = Depends(require_permission(Permissao.CLIENTE_GERENCIAR)),
):
    return cliente_service.criar_cliente(db, cliente.name, cliente.phone)


@router.post("/registrar", response_model=ClienteOut, status_code=status.HTTP_201_CREATED)
def registrar_cliente(
    payload: ClienteRegistrarIn,
    db: Session = Depends(get_db),
):
    motivo = motivo_senha_invalida(payload.password)
    if motivo is not None:
        raise HTTPException(status_code=422, detail=motivo)
    
    return cliente_service.criar_cliente(
        db, payload.name, payload.phone, hashed_password=hash_password(payload.password)
    )


@router.post("/login", response_model=TokenResponse)
def login_cliente(payload: ClienteLoginIn, db: Session = Depends(get_db)) -> TokenResponse:
    cliente = db.scalar(
        select(Client).where(Client.phone == cliente_service.normalizar_telefone(payload.phone))
    )

    if cliente is None or not verify_password(payload.password, cliente.hashed_password):
        raise HTTPException(status_code=401, detail="Telefone ou senha inválidos.")

    if not cliente.is_active:
        raise HTTPException(status_code=403, detail="Cliente inativo.")

    return gerar_token_cliente(cliente)


@router.get("/me", response_model=ClienteOut)
def meu_cadastro(
    db: Session = Depends(get_db),
    current_client: AuthenticatedClient = Depends(get_current_client),
):
    return conta_cliente_service.buscar(db, current_client.id)


@router.patch("/me", response_model=ClienteOut)
def atualizar_meu_cadastro(
    payload: ClienteUpdateIn,
    db: Session = Depends(get_db),
    current_client: AuthenticatedClient = Depends(get_current_client),
):
    mudancas = {
        campo: valor
        for campo, valor in payload.model_dump(exclude_unset=True).items()
        if valor is not None
    }
    return conta_cliente_service.atualizar_perfil(db, current_client.id, mudancas)


@router.post("/me/senha", response_model=TokenResponse)
def trocar_minha_senha(
    payload: ClienteTrocarSenhaIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_client: AuthenticatedClient = Depends(get_current_client),
) -> TokenResponse:
    cliente = conta_cliente_service.trocar_senha(
        db, current_client.id, payload.current_password, payload.new_password
    )
    background_tasks.add_task(manager.desconectar_cliente, cliente.id)
    return gerar_token_cliente(cliente)