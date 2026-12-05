import uuid
from datetime import datetime

import pytest

MOMENTO = datetime(2026, 11, 10, 12, 0)

ACESSO = {
    "atendente": {
        "/pedidos": 200,
        "/pedidos/entregadores": 200,
        "/admin/equipe": 403,
        "/entregador/entregas": 403,
    },
    "caixa": {
        "/pedidos": 200,
        "/pedidos/entregadores": 403,
        "/admin/equipe": 403,
        "/entregador/entregas": 403,
    },
    "entregador": {
        "/pedidos": 403,
        "/pedidos/entregadores": 403,
        "/admin/equipe": 403,
        "/entregador/entregas": 200,
    },
}


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _convidar(client, admin_headers, nome: str, login: str, papel: str) -> str:
    r = client.post(
        "/admin/equipe/convites",
        json={"name": nome, "login": login, "role": papel},
        headers=admin_headers,
    )
    assert r.status_code == 201
    return r.json()["token"]


def _aceitar(client, token: str, senha: str = "senhaforte1") -> dict:
    r = client.post(f"/auth/convite/{token}/aceitar", json={"password": senha})
    assert r.status_code == 201
    return _bearer(r.json()["access_token"])


def _id_do_login(client, admin_headers, login: str) -> str:
    membros = client.get("/admin/equipe", headers=admin_headers).json()
    return next(m["id"] for m in membros if m["login"] == login)


@pytest.mark.parametrize("papel", list(ACESSO))
def test_admin_convida_a_pessoa_define_a_senha_e_entra_so_com_o_que_o_papel_permite(
    client, admin_headers, papel
):
    login = f"nova.{papel}"
    token = _convidar(client, admin_headers, f"Nova {papel.title()}", login, papel)

    consulta = client.get(f"/auth/convite/{token}")
    assert consulta.status_code == 200
    assert consulta.json()["role"] == papel

    h = _aceitar(client, token)

    me = client.get("/auth/me", headers=h).json()
    assert me["role"] == papel
    assert me["login"] == login

    for rota, esperado in ACESSO[papel].items():
        assert client.get(rota, headers=h).status_code == esperado, f"{papel} em {rota}"

    # o link não vale duas vezes
    assert client.get(f"/auth/convite/{token}").status_code == 410
    assert client.post(
        f"/auth/convite/{token}/aceitar", json={"password": "outrasenha1"}
    ).status_code == 410

    # e a pessoa entra pelo login normal, sem diferenciar maiúsculas
    entrada = client.post(
        "/auth/login/admin", json={"login": login.upper(), "password": "senhaforte1"}
    )
    assert entrada.status_code == 200


def test_desativar_corta_o_acesso_na_hora_e_reativar_devolve(client, admin_headers):
    token = _convidar(client, admin_headers, "Nova Caixa", "nova.caixa", "caixa")
    h = _aceitar(client, token)
    pessoa = _id_do_login(client, admin_headers, "nova.caixa")
    credenciais = {"login": "nova.caixa", "password": "senhaforte1"}

    assert client.get("/pedidos", headers=h).status_code == 200

    r = client.patch(f"/admin/equipe/{pessoa}", json={"is_active": False}, headers=admin_headers)
    assert r.status_code == 200
    assert client.get("/pedidos", headers=h).status_code == 401
    assert client.post("/auth/login/admin", json=credenciais).status_code == 403

    r = client.patch(f"/admin/equipe/{pessoa}", json={"is_active": True}, headers=admin_headers)
    assert r.status_code == 200
    novo = client.post("/auth/login/admin", json=credenciais)
    assert novo.status_code == 200
    assert client.get("/pedidos", headers=_bearer(novo.json()["access_token"])).status_code == 200


def test_trocar_o_papel_muda_o_que_a_pessoa_enxerga(client, admin_headers):
    token = _convidar(client, admin_headers, "Nova Pessoa", "nova.pessoa", "atendente")
    antigo = _aceitar(client, token)
    pessoa = _id_do_login(client, admin_headers, "nova.pessoa")
    assert client.get("/pedidos/entregadores", headers=antigo).status_code == 200

    r = client.patch(f"/admin/equipe/{pessoa}", json={"role": "caixa"}, headers=admin_headers)
    assert r.status_code == 200
    assert client.get("/pedidos/entregadores", headers=antigo).status_code == 401

    entrada = client.post(
        "/auth/login/admin", json={"login": "nova.pessoa", "password": "senhaforte1"}
    )
    novo = _bearer(entrada.json()["access_token"])
    assert client.get("/pedidos", headers=novo).status_code == 200
    assert client.get("/pedidos/entregadores", headers=novo).status_code == 403


def test_entregador_convidado_recebe_e_conclui_a_propria_entrega(
    client, admin_headers, pedido_em, status_entregue
):
    token = _convidar(client, admin_headers, "Novo Entregador", "novo.entregador", "entregador")
    h = _aceitar(client, token)
    pessoa = _id_do_login(client, admin_headers, "novo.entregador")

    pedido = pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=uuid.UUID(pessoa))

    lista = client.get("/entregador/entregas", headers=h).json()
    assert [e["id"] for e in lista] == [str(pedido.id)]

    r = client.post(f"/entregador/entregas/{pedido.id}/entregue", headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "ENTREGUE"
    assert client.get("/entregador/entregas", headers=h).json() == []