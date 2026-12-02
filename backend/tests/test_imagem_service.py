import io

import pytest
from fastapi import HTTPException, UploadFile

from app.core.armazenamento import ErroArmazenamento
from app.services import imagem_service as svc

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 64
GIF = b"GIF89a" + b"\x00" * 64
HTML = b"<html><script>alert(1)</script></html>"

BASE = "https://img.teste"


class ArmazenamentoFalso:
    def __init__(self):
        self.objetos: dict[str, tuple[bytes, str]] = {}
        self.removidos: list[str] = []
        self.falhar_envio = False
        self.falhar_remocao = False

    def url_de(self, chave):
        return f"{BASE}/{chave}"

    def chave_da_url(self, url):
        prefixo = BASE + "/"
        return url[len(prefixo):] if url and url.startswith(prefixo) else None

    def enviar(self, chave, conteudo, content_type):
        if self.falhar_envio:
            raise ErroArmazenamento("falha")
        self.objetos[chave] = (conteudo, content_type)
        return self.url_de(chave)

    def remover(self, chave):
        if self.falhar_remocao:
            raise ErroArmazenamento("falha")
        self.removidos.append(chave)
        self.objetos.pop(chave, None)


@pytest.fixture()
def storage():
    return ArmazenamentoFalso()


def arquivo(conteudo: bytes, nome: str = "foto.bin") -> UploadFile:
    return UploadFile(file=io.BytesIO(conteudo), filename=nome)


# ------------------------------ detecção e validação ------------------------------
@pytest.mark.parametrize(
    "conteudo,esperado",
    [(JPEG, "image/jpeg"), (PNG, "image/png"), (WEBP, "image/webp"), (GIF, None), (HTML, None), (b"", None)],
)
def test_detectar_tipo(conteudo, esperado):
    assert svc.detectar_tipo(conteudo) == esperado


def test_ler_imagem_aceita_tipos_validos():
    assert svc.ler_imagem(arquivo(PNG)) == (PNG, "image/png")


def test_ler_imagem_vazia_da_400():
    with pytest.raises(HTTPException) as erro:
        svc.ler_imagem(arquivo(b""))
    assert erro.value.status_code == 400


def test_ler_imagem_tipo_invalido_da_415_mesmo_com_extensao_de_imagem():
    with pytest.raises(HTTPException) as erro:
        svc.ler_imagem(arquivo(HTML, nome="foto.png"))
    assert erro.value.status_code == 415


def test_ler_imagem_no_limite_passa_e_acima_do_limite_da_413():
    no_limite = JPEG + b"\x00" * (svc.TAMANHO_MAXIMO_BYTES - len(JPEG))
    assert svc.ler_imagem(arquivo(no_limite))[1] == "image/jpeg"

    with pytest.raises(HTTPException) as erro:
        svc.ler_imagem(arquivo(no_limite + b"\x00"))
    assert erro.value.status_code == 413


# ------------------------------ salvar / substituir / remover ------------------------------
def test_salvar_grava_url_e_objeto_com_chave_do_restaurante(db, marmita_pronta, storage):
    svc.salvar_imagem(db, marmita_pronta, "marmitas", arquivo(JPEG), storage)

    chave = storage.chave_da_url(marmita_pronta.image_url)
    assert chave.startswith(f"{marmita_pronta.restaurant_id}/marmitas/{marmita_pronta.id}/")
    assert chave.endswith(".jpg")
    assert storage.objetos[chave] == (JPEG, "image/jpeg")


def test_substituir_apaga_a_imagem_anterior(db, combo_teste, storage):
    svc.salvar_imagem(db, combo_teste, "combos", arquivo(JPEG), storage)
    chave_antiga = storage.chave_da_url(combo_teste.image_url)

    svc.salvar_imagem(db, combo_teste, "combos", arquivo(PNG), storage)
    chave_nova = storage.chave_da_url(combo_teste.image_url)

    assert chave_nova != chave_antiga
    assert chave_nova.endswith(".png")
    assert chave_antiga not in storage.objetos
    assert chave_nova in storage.objetos


def test_falha_no_envio_da_502_e_preserva_a_imagem_atual(db, alimento_arroz, storage):
    svc.salvar_imagem(db, alimento_arroz, "alimentos", arquivo(JPEG), storage)
    url_atual = alimento_arroz.image_url

    storage.falhar_envio = True
    with pytest.raises(HTTPException) as erro:
        svc.salvar_imagem(db, alimento_arroz, "alimentos", arquivo(PNG), storage)

    assert erro.value.status_code == 502
    assert alimento_arroz.image_url == url_atual
    assert storage.chave_da_url(url_atual) in storage.objetos


def test_falha_ao_remover_a_antiga_nao_quebra_a_troca(db, marmita_pronta, storage):
    svc.salvar_imagem(db, marmita_pronta, "marmitas", arquivo(JPEG), storage)

    storage.falhar_remocao = True
    svc.salvar_imagem(db, marmita_pronta, "marmitas", arquivo(PNG), storage)

    assert marmita_pronta.image_url.endswith(".png")


def test_url_de_outra_origem_nao_e_apagada_do_bucket(db, marmita_pronta, storage):
    marmita_pronta.image_url = "https://outro-site.com/foto-antiga.jpg"
    db.flush()

    svc.salvar_imagem(db, marmita_pronta, "marmitas", arquivo(JPEG), storage)

    assert storage.removidos == []
    assert marmita_pronta.image_url.startswith(BASE)


def test_remover_zera_a_coluna_e_apaga_o_objeto(db, combo_teste, storage):
    svc.salvar_imagem(db, combo_teste, "combos", arquivo(WEBP), storage)
    chave = storage.chave_da_url(combo_teste.image_url)

    svc.remover_imagem(db, combo_teste, storage)

    assert combo_teste.image_url is None
    assert chave not in storage.objetos


def test_remover_sem_imagem_e_idempotente(db, marmita_pronta, storage):
    svc.remover_imagem(db, marmita_pronta, storage)

    assert marmita_pronta.image_url is None
    assert storage.removidos == []