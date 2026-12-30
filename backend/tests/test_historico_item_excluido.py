"""Excluir um produto ou ingrediente nao pode quebrar o historico de pedidos."""
from datetime import date, timedelta

import pytest

from tests.helpers_pedido import (
    config_entrega,
    corpo_pedido,
    criar_personalizavel,
    item_avulso,
    item_marmita,
    selecao,
)


@pytest.fixture()
def pedido(
    client, db, restaurante, cliente, token_para_cliente, cat_composicao,
    alimento_arroz, alimento_so_venda,
):
    config_entrega(db, restaurante)
    personalizavel = criar_personalizavel(db, restaurante, [(cat_composicao, 1)])
    headers = {"Authorization": f"Bearer {token_para_cliente(cliente)}"}
    itens = [
        item_avulso(alimento_so_venda, 1),
        item_marmita(personalizavel, selecoes=[selecao(cat_composicao, (alimento_arroz, 1))]),
    ]
    r = client.post(
        "/pedidos",
        json=corpo_pedido(restaurante, itens, tipo_atendimento="RETIRADA"),
        headers=headers,
    )
    assert r.status_code == 201, r.text
    return r.json(), headers


def test_repetir_painel_e_relatorios_apos_excluir_itens(
    client, pedido, admin_headers, alimento_arroz, alimento_so_venda
):
    criado, headers = pedido

    for url in (f"/produtos/{alimento_so_venda.id}", f"/alimentos/{alimento_arroz.id}"):
        assert client.delete(url, headers=admin_headers).status_code == 204

    repetir = client.get(f"/pedidos/cliente/{criado['id']}/repetir", headers=headers)
    assert repetir.status_code == 200, repetir.text
    assert repetir.json()["itens"] == []
    assert len(repetir.json()["indisponiveis"]) == 2

    periodo = {
        "data_inicio": str(date.today() - timedelta(days=1)),
        "data_fim": str(date.today() + timedelta(days=1)),
    }
    for url in (
        "/painel/hoje",
        "/relatorios/pedidos",
        "/relatorios/vendas",
        "/relatorios/itens-campeoes",
        "/relatorios/horarios-de-pico",
    ):
        r = client.get(url, params=periodo, headers=admin_headers)
        assert r.status_code == 200, f"{url}: {r.text}"