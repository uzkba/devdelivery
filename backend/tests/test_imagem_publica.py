import pytest

from app.model.models import MealBoxCategory
from app.schemas.pedido_schemas import (
    OrderItemOut,
    OrderListItemOut,
    OrderOut,
    ReorderItemOut,
)

URL = "https://img.teste/restaurante/item/foto.jpg"


def _achar(itens, item_id):
    encontrados = [i for i in itens if i["id"] == str(item_id)]
    assert len(encontrados) == 1, f"item {item_id} não apareceu na resposta"
    return encontrados[0]


def _produtos(home):
    return [i for s in home["secoes"] for c in s["categorias"] for i in c["itens"]]


# ------------------------------ home ------------------------------
def test_home_expoe_imagem_de_marmita_combo_e_produto(db, client, restaurante, marmita_pronta, combo_teste, alimento_bebida):
    marmita_pronta.image_url = f"{URL}?m"
    combo_teste.image_url = f"{URL}?c"
    alimento_bebida.image_url = f"{URL}?p"
    db.flush()

    resp = client.get(f"/restaurantes/{restaurante.slug}/cardapio")

    assert resp.status_code == 200
    home = resp.json()
    assert _achar(home["marmitas"], marmita_pronta.id)["imagem_url"] == f"{URL}?m"
    assert _achar(home["combos"], combo_teste.id)["imagem_url"] == f"{URL}?c"
    assert _achar(_produtos(home), alimento_bebida.id)["imagem_url"] == f"{URL}?p"


def test_home_sem_imagem_devolve_nulo(client, restaurante, marmita_pronta):
    home = client.get(f"/restaurantes/{restaurante.slug}/cardapio").json()

    assert _achar(home["marmitas"], marmita_pronta.id)["imagem_url"] is None


def test_destaques_expoem_imagem(db, client, restaurante, marmita_pronta):
    marmita_pronta.image_url = URL
    marmita_pronta.is_featured = True
    db.flush()

    home = client.get(f"/restaurantes/{restaurante.slug}/cardapio").json()

    card = next(d for d in home["destaques"] if d["id"] == str(marmita_pronta.id))
    assert card["tipo"] == "marmita"
    assert card["imagem_url"] == URL


# ------------------------------ detalhes ------------------------------
def test_detalhe_da_marmita_expoe_imagem(db, client, restaurante, marmita_pronta):
    marmita_pronta.image_url = URL
    db.flush()

    resp = client.get(f"/restaurantes/{restaurante.slug}/marmitas/{marmita_pronta.id}")

    assert resp.status_code == 200
    assert resp.json()["imagem_url"] == URL


def test_detalhe_do_combo_expoe_imagem(db, client, restaurante, combo_teste):
    combo_teste.image_url = URL
    db.flush()

    resp = client.get(f"/restaurantes/{restaurante.slug}/combos/{combo_teste.id}")

    assert resp.status_code == 200
    assert resp.json()["imagem_url"] == URL


def test_detalhe_do_produto_expoe_imagem(db, client, restaurante, alimento_bebida):
    alimento_bebida.image_url = URL
    db.flush()

    resp = client.get(f"/restaurantes/{restaurante.slug}/produtos/{alimento_bebida.id}")

    assert resp.status_code == 200
    assert resp.json()["imagem_url"] == URL


def test_opcoes_da_marmita_personalizavel_expoem_imagem(
    db, client, restaurante, marmita_personalizavel, alimento_arroz, cat_composicao
):
    alimento_arroz.image_url = URL
    db.add(
        MealBoxCategory(
            meal_box_id=marmita_personalizavel.id,
            food_category_id=cat_composicao.id,
            required_quantity=1,
            position=0,
        )
    )
    db.flush()
    db.refresh(marmita_personalizavel)

    resp = client.get(f"/restaurantes/{restaurante.slug}/marmitas/{marmita_personalizavel.id}")

    assert resp.status_code == 200
    opcoes = resp.json()["categorias"][0]["opcoes"]
    opcao = next(o for o in opcoes if o["alimento_id"] == str(alimento_arroz.id))
    assert opcao["imagem_url"] == URL


# ------------------------------ pedido: imagem fora do contrato ------------------------------
@pytest.mark.parametrize("schema", [OrderItemOut, OrderOut, OrderListItemOut, ReorderItemOut])
def test_schemas_de_pedido_nao_expoem_imagem(schema):
    nomes = set(schema.model_fields)
    nomes |= {str(c.validation_alias) for c in schema.model_fields.values() if c.validation_alias}

    assert [n for n in nomes if "imagem" in n.lower() or "image" in n.lower()] == []