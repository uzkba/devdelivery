from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.seguranca import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    verify_password,
)
from app.model.models import AdminUser
from app.schemas.autenticacao_schemas import AuthenticatedUser, LoginRequest, TokenResponse
from app.api.depedencias import get_current_user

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

@router.get("/me", response_model=AuthenticatedUser)
def me(current_user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
    return current_user


def autenticar_admin(login: str, password: str, db: Session) -> AdminUser:
    user = db.scalar(
        select(AdminUser).where(AdminUser.login == login)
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