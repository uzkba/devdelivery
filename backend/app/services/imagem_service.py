import logging
import uuid
from typing import Protocol

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.armazenamento import ErroArmazenamento

log = logging.getLogger(__name__)

TAMANHO_MAXIMO_BYTES = 5 * 1024 * 1024
EXTENSAO_POR_TIPO = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
TIPOS_DE_ITEM = ("marmitas", "combos", "alimentos")


class ItemComImagem(Protocol):
    id: uuid.UUID
    restaurant_id: uuid.UUID
    image_url: str | None


def detectar_tipo(conteudo: bytes) -> str | None:
    if conteudo.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if conteudo.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if conteudo[:4] == b"RIFF" and conteudo[8:12] == b"WEBP":
        return "image/webp"
    return None


def ler_imagem(arquivo: UploadFile) -> tuple[bytes, str]:
    conteudo = arquivo.file.read(TAMANHO_MAXIMO_BYTES + 1)
    if not conteudo:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")
    if len(conteudo) > TAMANHO_MAXIMO_BYTES:
        raise HTTPException(status_code=413, detail="A imagem deve ter no máximo 5 MB.")
    tipo = detectar_tipo(conteudo)
    if tipo is None:
        raise HTTPException(status_code=415, detail="Formato inválido. Envie uma imagem JPEG, PNG ou WebP.")
    return conteudo, tipo


def _apagar_pela_url(armazenamento, url: str | None) -> None:
    chave = armazenamento.chave_da_url(url)
    if chave is None:
        return
    try:
        armazenamento.remover(chave)
    except ErroArmazenamento:
        log.warning("Não foi possível remover o objeto %s do storage (arquivo órfão).", chave)


def apagar_arquivo_do_item(armazenamento, url: str | None) -> None:
    if armazenamento is None:
        if url:
            log.warning("Armazenamento sem configuração: arquivo %s ficou órfão no bucket.", url)
        return
    _apagar_pela_url(armazenamento, url)


def salvar_imagem(
    db: Session,
    item: ItemComImagem,
    tipo_item: str,
    arquivo: UploadFile,
    armazenamento,
) -> None:
    conteudo, content_type = ler_imagem(arquivo)
    chave = (
        f"{item.restaurant_id}/{tipo_item}/{item.id}/"
        f"{uuid.uuid4().hex}.{EXTENSAO_POR_TIPO[content_type]}"
    )
    try:
        url = armazenamento.enviar(chave, conteudo, content_type)
    except ErroArmazenamento:
        raise HTTPException(status_code=502, detail="Não foi possível salvar a imagem. Tente novamente.")

    anterior = item.image_url
    item.image_url = url
    try:
        db.commit()
    except Exception:
        db.rollback()
        _apagar_pela_url(armazenamento, url)
        raise
    db.refresh(item)
    _apagar_pela_url(armazenamento, anterior)


def remover_imagem(db: Session, item: ItemComImagem, armazenamento) -> None:
    anterior = item.image_url
    if anterior is None:
        return
    item.image_url = None
    db.commit()
    db.refresh(item)
    _apagar_pela_url(armazenamento, anterior)