from types import SimpleNamespace

import pytest

from app.model.models import CustomerAddress, FoodCategory, Order
from tests.helpers_pedido import (
    config_entrega,
    corpo_pedido,
    criar_avulso,
    criar_combo,
    criar_personalizavel,
    item_avulso,
    item_combo,
    item_marmita,
    selecao,
)


@pytest.fixture()
def postar(client, cliente, token_para_cliente):
    def _postar(corpo):
        return client.post(
            "/pedidos",
            json=corpo,
            headers={"Authorization": f"Bearer {token_para_cliente(cliente)}"},
        )

    return _postar


@pytest.fixture()
def cardapio_b(db, outro_restaurante, marmita_b):
    venda_b = FoodCategory(
        restaurant_id=outro_restaurante.id, name="Pratos do B", display_order=0, type="venda"
    )
    db.add(venda_b)
    db.flush()
    return SimpleNamespace(
        prato=criar_avulso(db, outro_restaurante, venda_b, "Prato do B", "10.00"),
        marmita=marmita_b,
        combo=criar_combo(db, outro_restaurante, [(marmita_b, 1)], []),
    )


@pytest.mark.parametrize(
    "montar",
    [
        lambda b: item_avulso(b.prato),
        lambda b: item_marmita(b.marmita),
        lambda b: item_combo(b.combo),
    ],
    ids=["avulso", "marmita", "combo"],
)
def test_item_de_outro_restaurante_e_rejeitado(
    db, restaurante, endereco, cardapio_b, postar, montar
):
    config_entrega(db, restaurante)
    antes = db.query(Order).count()

    resp = postar(corpo_pedido(restaurante, [montar(cardapio_b)], endereco_id=str(endereco.id)))

    assert resp.status_code in (404, 422), resp.text
    assert db.query(Order).count() == antes


def test_selecao_com_alimento_de_outro_restaurante_e_rejeitada(
    db, restaurante, endereco, cat_composicao, alimento_arroz, alimento_b, postar
):
    config_entrega(db, restaurante)
    monte = criar_personalizavel(db, restaurante, [(cat_composicao, 1)])
    combo = criar_combo(db, restaurante, [(monte, 1)], [])

    def corpo(alimento):
        return corpo_pedido(
            restaurante,
            [item_combo(combo, marmitas=[(monte, [selecao(cat_composicao, (alimento, 1))])])],
            endereco_id=str(endereco.id),
        )

    assert postar(corpo(alimento_arroz)).status_code == 201

    antes = db.query(Order).count()
    resp = postar(corpo(alimento_b))
    assert resp.status_code in (404, 422), resp.text
    assert db.query(Order).count() == antes


def test_endereco_de_outro_cliente_e_rejeitado(
    db, restaurante, endereco, outro_cliente, cat_venda, postar
):
    config_entrega(db, restaurante)
    avulso = criar_avulso(db, restaurante, cat_venda, "Feijoada", "32.90")
    alheio = CustomerAddress(
        client_id=outro_cliente.id,
        street="Rua Alheia",
        number="1",
        neighborhood="Centro",
        primary_address=True,
    )
    db.add(alheio)
    db.flush()
    antes = db.query(Order).count()

    resp = postar(corpo_pedido(restaurante, [item_avulso(avulso)], endereco_id=str(alheio.id)))

    assert resp.status_code in (404, 422), resp.text
    assert db.query(Order).count() == antes

    ok = postar(corpo_pedido(restaurante, [item_avulso(avulso)], endereco_id=str(endereco.id)))
    assert ok.status_code == 201, ok.json()


@pytest.mark.parametrize("acao", ["aceitar", "preparo", "pronto", "entregue", "retirado"])
def test_admin_de_outro_restaurante_nao_opera_pedido_alheio(
    db, client, outro_admin_headers, pedido_teste, acao
):
    status_antes = pedido_teste.status_id

    resp = client.post(f"/pedidos/{pedido_teste.id}/{acao}", headers=outro_admin_headers)

    assert resp.status_code == 404, resp.text
    db.refresh(pedido_teste)
    assert pedido_teste.status_id == status_antes


def test_admin_de_outro_restaurante_nao_envia_pedido_alheio(
    db, client, outro_admin_headers, pedido_teste, entregador_user
):
    status_antes = pedido_teste.status_id

    resp = client.post(
        f"/pedidos/{pedido_teste.id}/enviar",
        json={"entregador_id": str(entregador_user.id)},
        headers=outro_admin_headers,
    )

    assert resp.status_code == 404, resp.text
    db.refresh(pedido_teste)
    assert pedido_teste.status_id == status_antes