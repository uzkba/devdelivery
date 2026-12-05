import logging
import os
from functools import lru_cache

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException

log = logging.getLogger(__name__)

CACHE_CONTROL = "public, max-age=31536000, immutable"

_VARIAVEIS = {
    "account_id": "R2_ACCOUNT_ID",
    "access_key_id": "R2_ACCESS_KEY_ID",
    "secret_access_key": "R2_SECRET_ACCESS_KEY",
    "bucket": "R2_BUCKET",
    "public_url": "R2_PUBLIC_URL",
}


class ErroArmazenamento(Exception):
    """Falha ao falar com o storage de objetos."""


class ArmazenamentoR2:
    def __init__(
        self,
        *,
        account_id: str,
        access_key_id: str,
        secret_access_key: str,
        bucket: str,
        public_url: str,
    ):
        self._bucket = bucket
        self._public_url = public_url.rstrip("/")
        self._client = boto3.client(
            "s3",
            endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name="auto",
            config=Config(
                signature_version="s3v4",
                retries={"max_attempts": 2},
                connect_timeout=5,
                read_timeout=15,
            ),
        )

    def url_de(self, chave: str) -> str:
        return f"{self._public_url}/{chave}"

    def chave_da_url(self, url: str | None) -> str | None:
        prefixo = self._public_url + "/"
        if url and url.startswith(prefixo):
            return url[len(prefixo):]
        return None

    def enviar(self, chave: str, conteudo: bytes, content_type: str) -> str:
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=chave,
                Body=conteudo,
                ContentType=content_type,
                CacheControl=CACHE_CONTROL,
            )
        except (BotoCoreError, ClientError) as exc:
            raise ErroArmazenamento("falha ao enviar o objeto") from exc
        return self.url_de(chave)

    def remover(self, chave: str) -> None:
        try:
            self._client.delete_object(Bucket=self._bucket, Key=chave)
        except (BotoCoreError, ClientError) as exc:
            raise ErroArmazenamento("falha ao remover o objeto") from exc


@lru_cache(maxsize=1)
def _criar(account_id, access_key_id, secret_access_key, bucket, public_url) -> ArmazenamentoR2:
    return ArmazenamentoR2(
        account_id=account_id,
        access_key_id=access_key_id,
        secret_access_key=secret_access_key,
        bucket=bucket,
        public_url=public_url,
    )


def _montar_armazenamento() -> tuple["ArmazenamentoR2 | None", list[str]]:
    valores = {campo: os.getenv(var) for campo, var in _VARIAVEIS.items()}
    faltando = [_VARIAVEIS[campo] for campo, valor in valores.items() if not valor]
    if faltando:
        return None, faltando
    return _criar(**valores), []


def get_armazenamento() -> ArmazenamentoR2:
    armazenamento, faltando = _montar_armazenamento()
    if armazenamento is None:
        log.error("Armazenamento de imagens sem configuração: %s", ", ".join(faltando))
        raise HTTPException(status_code=503, detail="Armazenamento de imagens não configurado.")
    return armazenamento


def get_armazenamento_opcional() -> "ArmazenamentoR2 | None":
    armazenamento, _ = _montar_armazenamento()
    return armazenamento