import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.limite_tentativas import (
    REGRAS,
    LimitadorDeTentativas,
    LimiteDeTentativasMiddleware,
    Regra,
)
from main import app as app_real


class Relogio:
    def __init__(self):
        self.agora = 1000.0

    def __call__(self):
        return self.agora


def test_bloqueia_depois_do_maximo_e_libera_apos_a_janela():
    relogio = Relogio()
    limitador = LimitadorDeTentativas(relogio)
    for _ in range(3):
        assert limitador.tentar("ip", 3, 60) == (True, 0)

    relogio.agora += 10
    assert limitador.tentar("ip", 3, 60) == (False, 50)

    relogio.agora += 51
    assert limitador.tentar("ip", 3, 60) == (True, 0)


def test_chaves_diferentes_nao_se_afetam():
    limitador = LimitadorDeTentativas(Relogio())
    assert limitador.tentar("a", 1, 60) == (True, 0)
    assert limitador.tentar("a", 1, 60)[0] is False
    assert limitador.tentar("b", 1, 60) == (True, 0)


def test_limpeza_remove_chaves_vencidas():
    relogio = Relogio()
    limitador = LimitadorDeTentativas(relogio)
    for i in range(499):
        limitador.tentar(f"ip{i}", 5, 60)
    relogio.agora += 120
    limitador.tentar("novo", 5, 60)
    assert list(limitador._eventos) == ["novo"]


def _app_pequeno(**opcoes):
    app = FastAPI()

    @app.post("/entrar")
    def entrar():
        return {"ok": True}

    @app.get("/livre")
    def livre():
        return {"ok": True}

    regra = Regra("login", frozenset({"POST"}), r"/entrar", 3, 60)
    app.add_middleware(LimiteDeTentativasMiddleware, regras=(regra,), **opcoes)
    return TestClient(app)


def test_quarta_tentativa_recebe_429_com_retry_after():
    client = _app_pequeno()
    codigos = [client.post("/entrar").status_code for _ in range(4)]
    assert codigos == [200, 200, 200, 429]

    bloqueada = client.post("/entrar")
    assert bloqueada.headers["retry-after"].isdigit()
    assert "Muitas tentativas" in bloqueada.json()["detail"]
    assert client.get("/livre").status_code == 200


def test_cada_ip_tem_o_proprio_limite_quando_confia_no_x_real_ip():
    client = _app_pequeno(confiar_x_real_ip=True)
    for _ in range(3):
        assert client.post("/entrar", headers={"X-Real-IP": "1.1.1.1"}).status_code == 200
    assert client.post("/entrar", headers={"X-Real-IP": "1.1.1.1"}).status_code == 429
    assert client.post("/entrar", headers={"X-Real-IP": "2.2.2.2"}).status_code == 200


def test_ignora_x_real_ip_quando_nao_confia():
    client = _app_pequeno(confiar_x_real_ip=False)
    for i in range(3):
        assert client.post("/entrar", headers={"X-Real-IP": f"9.9.9.{i}"}).status_code == 200
    assert client.post("/entrar", headers={"X-Real-IP": "9.9.9.99"}).status_code == 429


def test_desativado_nunca_bloqueia():
    client = _app_pequeno(ativo=False)
    assert all(client.post("/entrar").status_code == 200 for _ in range(10))


SENSIVEIS = [
    ("POST", "/auth/login/admin"),
    ("POST", "/auth/token/admin"),
    ("POST", "/clientes/login"),
    ("POST", "/clientes/registrar"),
    ("GET", "/auth/convite/{token}"),
    ("POST", "/auth/convite/{token}/aceitar"),
    ("GET", "/auth/redefinir-senha/{token}"),
    ("POST", "/auth/redefinir-senha/{token}"),
]


@pytest.mark.parametrize("metodo,caminho", SENSIVEIS)
def test_rota_sensivel_existe_e_tem_regra(metodo, caminho):
    assert metodo.lower() in app_real.openapi()["paths"][caminho]
    exemplo = caminho.replace("{token}", "abc")
    assert any(regra.casa(metodo, exemplo) for regra in REGRAS)