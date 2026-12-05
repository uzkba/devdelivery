import pytest

from app.core import seguranca
from app.core.seguranca import decode_access_token, expiracao_access_token
from app.routers.autenticacao_route import gerar_token_admin
from app.routers.cliente_route import gerar_token_cliente

MINUTOS_ADMIN = 720
MINUTOS_CLIENTE = 10080


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def prazos(monkeypatch):
    monkeypatch.setattr(seguranca, "ACCESS_TOKEN_EXPIRE_MINUTES", 60)
    monkeypatch.setattr(seguranca, "ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN", MINUTOS_ADMIN)
    monkeypatch.setattr(seguranca, "ACCESS_TOKEN_EXPIRE_MINUTES_CLIENT", MINUTOS_CLIENTE)


# --- leitura da variável ---------------------------------------------------
def test_variavel_ausente_usa_o_padrao(monkeypatch):
    monkeypatch.delenv("TESTE_MINUTOS", raising=False)
    assert seguranca._ler_minutos("TESTE_MINUTOS", 45) == 45


@pytest.mark.parametrize("valor", ["", "   "])
def test_variavel_vazia_usa_o_padrao(monkeypatch, valor):
    monkeypatch.setenv("TESTE_MINUTOS", valor)
    assert seguranca._ler_minutos("TESTE_MINUTOS", 45) == 45


def test_variavel_definida_vale(monkeypatch):
    monkeypatch.setenv("TESTE_MINUTOS", " 720 ")
    assert seguranca._ler_minutos("TESTE_MINUTOS", 45) == 720


@pytest.mark.parametrize("valor", ["abc", "1.5", "0", "-10"])
def test_variavel_invalida_falha_na_subida(monkeypatch, valor):
    monkeypatch.setenv("TESTE_MINUTOS", valor)
    with pytest.raises(ValueError, match="TESTE_MINUTOS"):
        seguranca._ler_minutos("TESTE_MINUTOS", 45)


# --- prazo por tipo --------------------------------------------------------
def test_prazo_por_tipo(prazos):
    assert expiracao_access_token("admin").total_seconds() == MINUTOS_ADMIN * 60
    assert expiracao_access_token("client").total_seconds() == MINUTOS_CLIENTE * 60


def test_tipo_desconhecido_usa_o_prazo_geral(prazos):
    assert expiracao_access_token("outro").total_seconds() == 60 * 60


def test_token_de_admin_dura_o_prazo_do_admin(prazos, admin_user):
    resposta = gerar_token_admin(admin_user)
    assert resposta.expires_in == MINUTOS_ADMIN * 60

    payload = decode_access_token(resposta.access_token)
    assert abs((payload["exp"] - payload["iat"]) - MINUTOS_ADMIN * 60) <= 1


def test_token_de_cliente_dura_o_prazo_do_cliente(prazos, cliente):
    resposta = gerar_token_cliente(cliente)
    assert resposta.expires_in == MINUTOS_CLIENTE * 60

    payload = decode_access_token(resposta.access_token)
    assert abs((payload["exp"] - payload["iat"]) - MINUTOS_CLIENTE * 60) <= 1


def test_login_do_admin_informa_expires_in(client, prazos, admin_user):
    r = client.post(
        "/auth/login/admin", json={"login": admin_user.login, "password": "senha123"}
    )
    assert r.status_code == 200
    assert r.json()["expires_in"] == MINUTOS_ADMIN * 60


def test_login_do_cliente_informa_expires_in(client, prazos, cliente):
    r = client.post("/clientes/login", json={"phone": cliente.phone, "password": "senha123"})
    assert r.status_code == 200
    assert r.json()["expires_in"] == MINUTOS_CLIENTE * 60


# --- prazo longo não enfraquece a revogação --------------------------------
def test_token_longo_do_admin_morre_ao_subir_a_versao(client, db, prazos, admin_user):
    headers = _bearer(gerar_token_admin(admin_user).access_token)
    assert client.get("/auth/me", headers=headers).status_code == 200

    admin_user.token_version += 1
    db.flush()
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_token_longo_do_cliente_morre_ao_subir_a_versao(client, db, prazos, cliente):
    headers = _bearer(gerar_token_cliente(cliente).access_token)
    assert client.get("/clientes/me", headers=headers).status_code == 200

    cliente.token_version += 1
    db.flush()
    assert client.get("/clientes/me", headers=headers).status_code == 401


def test_token_longo_de_admin_desativado_perde_o_acesso(
    client, db, prazos, atendente_user
):
    headers = _bearer(gerar_token_admin(atendente_user).access_token)
    assert client.get("/auth/me", headers=headers).status_code == 200

    atendente_user.is_active = False
    db.flush()
    assert client.get("/auth/me", headers=headers).status_code == 403