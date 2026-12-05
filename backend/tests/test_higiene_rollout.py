import pytest

from app.core import config


def test_titulo_da_api_e_nexusdelivery(client):
    schema = client.get("/openapi.json").json()
    assert schema["info"]["title"] == "NexusDelivery API"


def test_router_de_desenvolvimento_nao_existe_mais(client, admin_headers):
    assert client.get("/teste-admin/", headers=admin_headers).status_code == 404


def test_cors_padrao_libera_o_frontend_local(client):
    resp = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_nao_libera_origem_desconhecida(client):
    resp = client.options(
        "/health",
        headers={
            "Origin": "https://site-malicioso.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in resp.headers


def test_cors_origens_padrao(monkeypatch):
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert config.ler_cors_origins() == ["http://localhost:5173"]


def test_cors_origens_por_ambiente_com_espacos_e_barra_final(monkeypatch):
    monkeypatch.setenv(
        "CORS_ORIGINS", " https://app.nexus.com.br/ , https://admin.nexus.com.br "
    )
    assert config.ler_cors_origins() == [
        "https://app.nexus.com.br",
        "https://admin.nexus.com.br",
    ]


def test_cors_valor_vazio_cai_no_padrao(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "   ")
    assert config.ler_cors_origins() == ["http://localhost:5173"]


@pytest.mark.parametrize("valor", ["*", "http://a.com,*", "app.nexus.com.br"])
def test_cors_recusa_curinga_e_origem_sem_esquema(monkeypatch, valor):
    monkeypatch.setenv("CORS_ORIGINS", valor)
    with pytest.raises(ValueError):
        config.ler_cors_origins()


BASE = {"DATABASE_URL": "postgresql://x", "SECRET_KEY": "s" * 40}


def test_producao_valida_nao_tem_problemas():
    env = {**BASE, "DEVDELIVERY_ENV": "production", "CORS_ORIGINS": "https://app.nexus.com.br"}
    assert config.problemas_de_configuracao(env) == []


def test_producao_exige_segredo_forte_e_cors_explicito():
    env = {"DATABASE_URL": "postgresql://x", "SECRET_KEY": "curta", "DEVDELIVERY_ENV": "production"}
    assert len(config.problemas_de_configuracao(env)) == 2


def test_desenvolvimento_aceita_segredo_curto_e_cors_padrao():
    env = {"DATABASE_URL": "postgresql://x", "SECRET_KEY": "curta"}
    assert config.problemas_de_configuracao(env) == []


def test_sem_segredo_e_sem_banco_e_problema_em_qualquer_ambiente():
    assert len(config.problemas_de_configuracao({})) == 2


def test_validar_configuracao_levanta_listando_os_problemas():
    with pytest.raises(RuntimeError) as erro:
        config.validar_configuracao({})
    assert "SECRET_KEY" in str(erro.value)
    assert "DATABASE_URL" in str(erro.value)


@pytest.mark.parametrize(
    "env,esperado",
    [
        ({}, True),
        ({"DEVDELIVERY_ENV": "development"}, True),
        ({"DEVDELIVERY_ENV": "test"}, True),
        ({"DEVDELIVERY_ENV": "production"}, False),
        ({"DEVDELIVERY_ENV": "production", "ENABLE_DOCS": "true"}, True),
        ({"DEVDELIVERY_ENV": "development", "ENABLE_DOCS": "false"}, False),
    ],
)
def test_docs_ativas(env, esperado):
    assert config.docs_ativas(env) is esperado


def test_enable_docs_invalido_levanta():
    with pytest.raises(ValueError):
        config.docs_ativas({"ENABLE_DOCS": "talvez"})