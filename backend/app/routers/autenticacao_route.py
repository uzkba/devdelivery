from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.seguranca import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    verify_password,
)
from app.core.websockets import manager
from app.model.models import AdminUser, Restaurant
from app.schemas.autenticacao_schemas import (
    AuthenticatedUser,
    LoginRequest,
    PerfilUpdateIn,
    TokenResponse,
    TrocarSenhaIn,
)
from app.schemas.redefinicao_schemas import (
    RedefinicaoConcluidaOut,
    RedefinicaoConsultaOut,
    RedefinirSenhaIn,
)
from app.schemas.equipe_schemas import AceitarConviteIn, ConviteConsultaOut
from app.api.depedencias import get_current_user, montar_usuario_autenticado
from app.services import convite_service, conta_service, redefinicao_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login/admin", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = autenticar_admin(
        payload.login,
        payload.password,
        db,
    )

    return gerar_token_admin(user)


@router.post("/token/admin", response_model=TokenResponse)
def login_admin_oauth(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = autenticar_admin(
        form_data.username,
        form_data.password,
        db,
    )

    return gerar_token_admin(user)


@router.get("/convite/{token}", response_model=ConviteConsultaOut)
def consultar_convite(token: str, db: Session = Depends(get_db)) -> ConviteConsultaOut:
    convite = convite_service.obter_convite_valido(db, token)
    restaurante = db.get(Restaurant, convite.restaurant_id)
    return ConviteConsultaOut(
        name=convite.name,
        login=convite.login,
        role=convite.role,
        restaurant_name=restaurante.trade_name,
        expires_at=convite.expires_at,
    )


@router.post(
    "/convite/{token}/aceitar",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def aceitar_convite(
    token: str,
    payload: AceitarConviteIn,
    db: Session = Depends(get_db),
) -> TokenResponse:
    usuario = convite_service.aceitar_convite(db, token, payload.password)
    return gerar_token_admin(usuario)


@router.get("/redefinir-senha/{token}", response_model=RedefinicaoConsultaOut)
def consultar_redefinicao(
    token: str, db: Session = Depends(get_db)
) -> RedefinicaoConsultaOut:
    redefinicao, usuario = redefinicao_service.consultar(db, token)
    restaurante = db.get(Restaurant, usuario.restaurant_id)
    return RedefinicaoConsultaOut(
        name=usuario.name,
        login=usuario.login,
        restaurant_name=restaurante.trade_name,
        expires_at=redefinicao.expires_at,
    )


@router.post("/redefinir-senha/{token}", response_model=RedefinicaoConcluidaOut)
def concluir_redefinicao(
    token: str,
    payload: RedefinirSenhaIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> RedefinicaoConcluidaOut:
    usuario = redefinicao_service.concluir(db, token, payload.password)
    background_tasks.add_task(manager.desconectar_usuario, usuario.id)
    return RedefinicaoConcluidaOut(
        message="Senha redefinida. Entre com a nova senha.",
        login=usuario.login,
    )


@router.get("/me", response_model=AuthenticatedUser)
def me(current_user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    return current_user


@router.patch("/me", response_model=AuthenticatedUser)
def atualizar_me(
    payload: PerfilUpdateIn,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> AuthenticatedUser:
    mudancas = {
        campo: valor
        for campo, valor in payload.model_dump(exclude_unset=True).items()
        if campo == "contact" or valor is not None
    }
    usuario = conta_service.atualizar_perfil(db, current_user.id, mudancas)
    return montar_usuario_autenticado(usuario)


@router.post("/me/senha", response_model=TokenResponse)
def trocar_senha(
    payload: TrocarSenhaIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> TokenResponse:
    usuario = conta_service.trocar_senha(
        db, current_user.id, payload.current_password, payload.new_password
    )
    background_tasks.add_task(manager.desconectar_usuario, usuario.id)
    return gerar_token_admin(usuario)


def autenticar_admin(login: str, password: str, db: Session) -> AdminUser:
    user = db.scalar(
        select(AdminUser).where(func.lower(AdminUser.login) == login.strip().lower())
    )

    credenciais_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Login ou senha inválidos.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if user is None or not verify_password(password, user.password_hash):
        raise credenciais_invalidas

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário inativo.",
        )

    return user


def gerar_token_admin(user: AdminUser) -> TokenResponse:
    expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    token = create_access_token(
        data={
            "sub": str(user.id),
            "login": user.login,
            "name": user.name,
            "role": user.role,
            "restaurant_id": str(user.restaurant_id),
            "type": "admin",
            "tv": user.token_version,
        },
        expires_delta=expires,
    )

    return TokenResponse(
        access_token=token,
        expires_in=int(expires.total_seconds()),
    )