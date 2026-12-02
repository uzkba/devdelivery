import pytest
from app.model.models import ComboMealBoxItem

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
HTML = b"<html><script>alert(1)</script></html>"
GRANDE = JPEG + b"\x00" * (5 * 1024 * 1024)

BASE_URL = "https://img.teste"

VARIAVEIS_R2 = (
    "R2_ACCOUNT_ID",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET",
    "R2_PUBLIC_URL",
)

TIPOS = [
    pytest.param("/admin/marmitas", "marmita_pronta", "marmitas", id="marmita"),
    pytest.param("/admin/combos", "combo_teste", "combos", id="combo"),
    pytest.param("/alimentos", "alimento_arroz", "alimentos", id="alimento"),
]


def _enviar(client, url, headers, conteudo=JPEG, nome="foto.jpg", tipo="image/jpeg"):
    return client.post(url, headers=headers, files={"arquivo": (nome, conteudo, tipo)})


@pytest.fixture()
def item_de(request):
    def _item(nome_fixture):
        return request.getfixturevalue(nome_fixture)

    return _item


# ------------------------------ POST ------------------------------
@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_envia_imagem_e_devolve_o_item(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)
    url = f"{prefixo}/{item.id}/imagem"

    resp = _enviar(client, url, admin_headers)

    assert resp.status_code == 200
    imagem_url = resp.json()["imagem_url"]
    assert imagem_url.startswith(BASE_URL)
    chave = storage_falso.chave_da_url(imagem_url)
    assert chave.startswith(f"{item.restaurant_id}/{pasta}/{item.id}/")
    assert chave in storage_falso.objetos

    detalhe = client.get(f"{prefixo}/{item.id}", headers=admin_headers)
    assert detalhe.json()["imagem_url"] == imagem_url


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_substitui_a_imagem_e_apaga_a_anterior(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)
    url = f"{prefixo}/{item.id}/imagem"

    primeira = _enviar(client, url, admin_headers).json()["imagem_url"]
    segunda = _enviar(client, url, admin_headers, conteudo=PNG, nome="foto.png", tipo="image/png").json()["imagem_url"]

    assert segunda != primeira
    assert storage_falso.chave_da_url(primeira) not in storage_falso.objetos
    assert storage_falso.chave_da_url(segunda) in storage_falso.objetos


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_rejeita_tipo_invalido_mesmo_com_content_type_de_imagem(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)

    resp = _enviar(client, f"{prefixo}/{item.id}/imagem", admin_headers, conteudo=HTML, nome="foto.png", tipo="image/png")

    assert resp.status_code == 415
    assert storage_falso.objetos == {}


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_rejeita_arquivo_acima_de_5mb(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)

    resp = _enviar(client, f"{prefixo}/{item.id}/imagem", admin_headers, conteudo=GRANDE)

    assert resp.status_code == 413
    assert storage_falso.objetos == {}


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_envio_sem_arquivo_da_422(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)

    resp = client.post(f"{prefixo}/{item.id}/imagem", headers=admin_headers)

    assert resp.status_code == 422


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_falha_no_storage_da_502_e_nao_altera_o_item(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)
    storage_falso.falhar_envio = True

    resp = _enviar(client, f"{prefixo}/{item.id}/imagem", admin_headers)

    assert resp.status_code == 502
    detalhe = client.get(f"{prefixo}/{item.id}", headers=admin_headers)
    assert detalhe.json()["imagem_url"] is None


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_sem_configuracao_do_r2_da_503(client, admin_headers, monkeypatch, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)
    for variavel in VARIAVEIS_R2:
        monkeypatch.delenv(variavel, raising=False)

    resp = _enviar(client, f"{prefixo}/{item.id}/imagem", admin_headers)

    assert resp.status_code == 503


# ------------------------------ permissões e isolamento ------------------------------
@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_sem_token_nao_envia(client, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)

    resp = _enviar(client, f"{prefixo}/{item.id}/imagem", headers={})

    assert resp.status_code in (401, 403)
    assert storage_falso.objetos == {}


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_atendente_nao_envia_nem_remove(client, storage_falso, token_para, atendente_user, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)
    headers = {"Authorization": f"Bearer {token_para(atendente_user)}"}
    url = f"{prefixo}/{item.id}/imagem"

    assert _enviar(client, url, headers).status_code == 403
    assert client.delete(url, headers=headers).status_code == 403
    assert storage_falso.objetos == {}


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_admin_de_outro_restaurante_recebe_404(client, outro_admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)
    url = f"{prefixo}/{item.id}/imagem"

    assert _enviar(client, url, outro_admin_headers).status_code == 404
    assert client.delete(url, headers=outro_admin_headers).status_code == 404
    assert storage_falso.objetos == {}


# ------------------------------ DELETE ------------------------------
@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_remove_a_imagem_e_apaga_o_objeto(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)
    url = f"{prefixo}/{item.id}/imagem"
    imagem_url = _enviar(client, url, admin_headers).json()["imagem_url"]

    resp = client.delete(url, headers=admin_headers)

    assert resp.status_code == 200
    assert resp.json()["imagem_url"] is None
    assert storage_falso.chave_da_url(imagem_url) not in storage_falso.objetos
    detalhe = client.get(f"{prefixo}/{item.id}", headers=admin_headers)
    assert detalhe.json()["imagem_url"] is None


@pytest.mark.parametrize("prefixo,fixture,pasta", TIPOS)
def test_remover_sem_imagem_e_idempotente(client, admin_headers, storage_falso, item_de, prefixo, fixture, pasta):
    item = item_de(fixture)

    resp = client.delete(f"{prefixo}/{item.id}/imagem", headers=admin_headers)

    assert resp.status_code == 200
    assert resp.json()["imagem_url"] is None
    assert storage_falso.removidos == []


# ------------------------------ exclusão de item ------------------------------
def test_excluir_marmita_apaga_o_arquivo_do_bucket(client, admin_headers, storage_falso, marmita_pronta):
    url = f"/admin/marmitas/{marmita_pronta.id}"
    imagem_url = _enviar(client, f"{url}/imagem", admin_headers).json()["imagem_url"]
    chave = storage_falso.chave_da_url(imagem_url)

    resp = client.delete(url, headers=admin_headers)

    assert resp.status_code == 204
    assert chave not in storage_falso.objetos


def test_excluir_combo_apaga_o_arquivo_do_bucket(client, admin_headers, storage_falso, combo_teste):
    url = f"/admin/combos/{combo_teste.id}"
    imagem_url = _enviar(client, f"{url}/imagem", admin_headers).json()["imagem_url"]
    chave = storage_falso.chave_da_url(imagem_url)

    resp = client.delete(url, headers=admin_headers)

    assert resp.status_code == 204
    assert chave not in storage_falso.objetos


def test_exclusao_recusada_mantem_a_imagem(db, client, admin_headers, storage_falso, marmita_pronta, combo_teste):
    url = f"/admin/marmitas/{marmita_pronta.id}"
    imagem_url = _enviar(client, f"{url}/imagem", admin_headers).json()["imagem_url"]
    chave = storage_falso.chave_da_url(imagem_url)
    db.add(ComboMealBoxItem(combo_id=combo_teste.id, meal_box_id=marmita_pronta.id, quantity=1, position=0))
    db.flush()

    resp = client.delete(url, headers=admin_headers)

    assert resp.status_code == 409
    assert chave in storage_falso.objetos
    assert client.get(url, headers=admin_headers).json()["imagem_url"] == imagem_url


def test_excluir_nao_exige_configuracao_do_r2(client, admin_headers, monkeypatch, marmita_pronta):
    for variavel in VARIAVEIS_R2:
        monkeypatch.delenv(variavel, raising=False)

    resp = client.delete(f"/admin/marmitas/{marmita_pronta.id}", headers=admin_headers)

    assert resp.status_code == 204