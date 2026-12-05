import os
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext


def _ler_minutos(nome: str, padrao: int) -> int:
    bruto = (os.getenv(nome) or "").strip()
    if not bruto:
        return padrao
    try:
        minutos = int(bruto)
    except ValueError:
        raise ValueError(
            f"{nome} deve ser um número inteiro de minutos (recebido: {bruto!r})."
        ) from None
    if minutos <= 0:
        raise ValueError(f"{nome} deve ser maior que zero (recebido: {minutos}).")
    return minutos


SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM") or "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = _ler_minutos("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN = _ler_minutos(
    "ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN", ACCESS_TOKEN_EXPIRE_MINUTES
)
ACCESS_TOKEN_EXPIRE_MINUTES_CLIENT = _ler_minutos(
    "ACCESS_TOKEN_EXPIRE_MINUTES_CLIENT", ACCESS_TOKEN_EXPIRE_MINUTES
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def expiracao_access_token(tipo: str) -> timedelta:
    minutos = {
        "admin": ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN,
        "client": ACCESS_TOKEN_EXPIRE_MINUTES_CLIENT,
    }.get(tipo, ACCESS_TOKEN_EXPIRE_MINUTES)
    return timedelta(minutes=minutos)


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "decode_access_token",
    "expiracao_access_token",
    "sessao_confere",
    "JWTError",
]


def sessao_confere(payload: dict[str, Any], token_version: int) -> bool:
    return payload.get("tv", 0) == token_version