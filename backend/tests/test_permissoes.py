import pytest

from app.core.permissoes import Permissao, papel_tem, permissoes_do_papel


def _h(token_para, user) -> dict:
    return {"Authorization": f"Bearer {token_para(user)}"}


def test_admin_tem_todas_as_permissoes():
    assert permissoes_do_papel("admin") == frozenset(Permissao)


def test_papel_desconhecido_nao_tem_nada():
    assert permissoes_do_papel("invasor") == frozenset()
    assert not papel_tem("invasor", Permissao.PEDIDO_VER)


@pytest.mark.parametrize(
    "papel,permissao,esperado",
    [
        ("atendente", Permissao.PEDIDO_OPERAR, True),
        ("atendente", Permissao.ITEM_ESGOTAR, True),
        ("atendente", Permissao.CAIXA_OPERAR, False),
        ("atendente", Permissao.EQUIPE_GERENCIAR, False),
        ("caixa", Permissao.CAIXA_OPERAR, True),
        ("caixa", Permissao.RELATORIO_VER, True),
        ("caixa", Permissao.CAIXA_REABRIR, False),
        ("caixa", Permissao.PEDIDO_OPERAR, False),
        ("caixa", Permissao.ITEM_ESGOTAR, False),
        ("entregador", Permissao.PEDIDO_VER, False),
        ("entregador", Permissao.CATALOGO_LER, False),
        ("entregador", Permissao.ENTREGA_PROPRIA, True),
        ("atendente", Permissao.ENTREGA_PROPRIA, False),
        ("caixa", Permissao.ENTREGA_PROPRIA, False),
        ("atendente", Permissao.CLIENTE_ATENDER, True),
        ("caixa", Permissao.CLIENTE_ATENDER, False),
        ("entregador", Permissao.CLIENTE_ATENDER, False),
        ("atendente", Permissao.CLIENTE_GERENCIAR, False),
        ("atendente", Permissao.CATALOGO_LER, True),
        ("caixa", Permissao.CATALOGO_LER, True),
        ("atendente", Permissao.CATALOGO_GERENCIAR, False),
        ("caixa", Permissao.CATALOGO_GERENCIAR, False),
        ("caixa", Permissao.PEDIDO_VER, True),
        ("atendente", Permissao.RELATORIO_VER, False),
    ],
)
def test_matriz(papel, permissao, esperado):
    assert papel_tem(papel, permissao) is esperado


def test_atendente_lista_entregadores(client, atendente_user, token_para):
    r = client.get("/pedidos/entregadores", headers=_h(token_para, atendente_user))
    assert r.status_code == 200


def test_caixa_ve_pedidos_mas_nao_opera(client, caixa_user, token_para):
    h = _h(token_para, caixa_user)
    assert client.get("/pedidos", headers=h).status_code == 200
    assert client.get("/pedidos/entregadores", headers=h).status_code == 403


def test_entregador_nao_ve_a_fila(client, entregador_user, token_para):
    h = _h(token_para, entregador_user)
    assert client.get("/pedidos", headers=h).status_code == 403
    assert client.get("/pedidos/entregadores", headers=h).status_code == 403


def test_auth_me_devolve_as_permissoes_do_papel(client, atendente_user, token_para):
    r = client.get("/auth/me", headers=_h(token_para, atendente_user))
    assert r.status_code == 200
    permissoes = r.json()["permissions"]
    assert "pedido.operar" in permissoes
    assert "caixa.operar" not in permissoes


def test_endereco_de_cliente_e_atendimento_do_atendente_nao_do_caixa(
    client, cliente, endereco, atendente_user, caixa_user, token_para
):
    url = f"/clientes/{cliente.id}/enderecos/"
    assert client.get(url, headers=_h(token_para, atendente_user)).status_code == 200
    assert client.get(url, headers=_h(token_para, caixa_user)).status_code == 403