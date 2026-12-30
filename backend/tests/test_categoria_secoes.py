"""Categorias do catalogo v3: secoes, contagens, exclusao real e mover_para."""
from decimal import Decimal

import pytest

from app.model.models import Food, FoodCategory, MealBox, MealBoxCategory, MealBoxKind
from app.services.categoria_alimento_service import criar_categorias_iniciais


def _categoria(db, restaurante, nome, grupo=None):
    categoria = FoodCategory(
        restaurant_id=restaurante.id, name=nome, type="venda" if grupo else "composicao", group=grupo
    )
    db.add(categoria)
    db.flush()
    return categoria


def _item(db, categoria, nome, ativo=True):
    venda = categoria.type == "venda"
    item = Food(
        restaurant_id=categoria.restaurant_id,
        name=nome,
        is_active=ativo,
        sale_category_id=categoria.id if venda else None,
        composition_category_id=None if venda else categoria.id,
        is_sellable_alone=venda,
        standalone_price=Decimal("10.00") if venda else None,
    )
    db.add(item)
    db.flush()
    return item


def _marmita_usando(db, restaurante, categoria, nome="Monte a sua"):
    marmita = MealBox(
        restaurant_id=restaurante.id, name=nome, kind=MealBoxKind.CUSTOMIZABLE, price=Decimal("20")
    )
    marmita.categories.append(MealBoxCategory(food_category_id=categoria.id, required_quantity=1))
    db.add(marmita)
    db.flush()


def _excluir(client, headers, categoria, mover_para=None):
    parametros = {"mover_para": str(mover_para)} if mover_para else None
    return client.delete(f"/categorias/{categoria.id}", params=parametros, headers=headers)


def test_listagem_traz_secao_e_quantidades(client, db, restaurante, admin_headers):
    arroz = _categoria(db, restaurante, "Arroz")
    sucos = _categoria(db, restaurante, "Sucos", "bebida")
    _item(db, arroz, "Branco")
    _item(db, arroz, "Integral", ativo=False)
    _marmita_usando(db, restaurante, arroz)

    dados = {c["nome"]: c for c in client.get("/categorias", headers=admin_headers).json()}

    assert dados["Arroz"]["secao"] == "composicao"
    assert dados["Arroz"]["quantidade_itens"] == 2
    assert dados["Arroz"]["quantidade_marmitas"] == 1
    assert dados["Sucos"]["secao"] == "bebida"
    assert dados["Sucos"]["quantidade_itens"] == 0

    bebidas = client.get("/categorias?grupo=bebida", headers=admin_headers).json()
    assert [c["id"] for c in bebidas] == [str(sucos.id)]


def test_mesmo_nome_em_secoes_diferentes_e_permitido(client, db, restaurante, admin_headers):
    _categoria(db, restaurante, "Especiais")

    prato = client.post(
        "/categorias", json={"nome": "Especiais", "tipo": "venda"}, headers=admin_headers
    )
    repetido = client.post(
        "/categorias", json={"nome": "ESPECIAIS", "tipo": "venda"}, headers=admin_headers
    )

    assert prato.status_code == 201
    assert repetido.status_code == 400


def test_trocar_grupo_para_secao_com_mesmo_nome_e_recusado(client, db, restaurante, admin_headers):
    prato = _categoria(db, restaurante, "Especiais", "prato")
    _categoria(db, restaurante, "especiais", "bebida")

    r = client.put(f"/categorias/{prato.id}", json={"grupo": "bebida"}, headers=admin_headers)

    assert r.status_code == 400


def test_excluir_categoria_vazia_apaga_de_verdade(client, db, restaurante, admin_headers):
    vazia = _categoria(db, restaurante, "Vazia")

    assert _excluir(client, admin_headers, vazia).status_code == 204
    assert client.get(f"/categorias/{vazia.id}", headers=admin_headers).status_code == 404


@pytest.mark.parametrize("ativo", [True, False])
def test_excluir_com_itens_da_409(client, db, restaurante, admin_headers, ativo):
    pratos = _categoria(db, restaurante, "Pratos", "prato")
    _item(db, pratos, "Lasanha", ativo=ativo)

    r = _excluir(client, admin_headers, pratos)

    assert r.status_code == 409
    assert "possui 1 itens" in r.json()["detail"]


@pytest.mark.parametrize("grupo", [None, "prato"])
def test_mover_para_leva_os_itens_e_exclui(client, db, restaurante, admin_headers, grupo):
    origem = _categoria(db, restaurante, "Origem", grupo)
    destino = _categoria(db, restaurante, "Destino", grupo)
    ativo = _item(db, origem, "A")
    inativo = _item(db, origem, "B", ativo=False)

    assert _excluir(client, admin_headers, origem, destino.id).status_code == 204

    for item in (ativo, inativo):
        db.refresh(item)
        assert (item.sale_category_id or item.composition_category_id) == destino.id


@pytest.mark.parametrize("alvo", ["outra_secao", "propria"])
def test_mover_para_invalido_da_422(client, db, restaurante, admin_headers, alvo):
    origem = _categoria(db, restaurante, "Origem", "prato")
    outra = _categoria(db, restaurante, "Sucos", "bebida")
    destino = origem.id if alvo == "propria" else outra.id

    assert _excluir(client, admin_headers, origem, destino).status_code == 422


def test_mover_para_de_outro_restaurante_da_404(
    client, db, restaurante, outro_restaurante, admin_headers
):
    origem = _categoria(db, restaurante, "Origem")
    alheia = _categoria(db, outro_restaurante, "Alheia")

    assert _excluir(client, admin_headers, origem, alheia.id).status_code == 404


def test_marmita_bloqueia_mesmo_com_mover_para(client, db, restaurante, admin_headers):
    origem = _categoria(db, restaurante, "Origem")
    destino = _categoria(db, restaurante, "Destino")
    item = _item(db, origem, "Frango")
    _marmita_usando(db, restaurante, origem, "Fitness")

    r = _excluir(client, admin_headers, origem, destino.id)

    assert r.status_code == 409
    assert "Fitness" in r.json()["detail"]
    db.refresh(item)
    assert item.composition_category_id == origem.id


def test_categorias_iniciais_sao_criadas_uma_unica_vez(db, restaurante, outro_restaurante):
    criadas = criar_categorias_iniciais(db, restaurante.id)

    assert {(c.name, c.group) for c in criadas} == {
        ("Arroz", None),
        ("Feijão", None),
        ("Misturas", None),
        ("Molhos", None),
        ("Pratos principais", "prato"),
        ("Sobremesas", "prato"),
        ("Bebidas", "bebida"),
    }
    assert criar_categorias_iniciais(db, restaurante.id) == []
    assert db.query(FoodCategory).filter_by(restaurant_id=outro_restaurante.id).count() == 0