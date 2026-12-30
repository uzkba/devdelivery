from decimal import Decimal

from app.model.models import Food, FoodCategory, FoodComponent


def _item_avulso(db, categoria, nome, **extra):
    f = Food(
        restaurant_id=categoria.restaurant_id,
        name=nome,
        sale_category_id=categoria.id,
        is_sellable_alone=True,
        standalone_price=Decimal("10.00"),
        **extra,
    )
    db.add(f)
    db.flush()
    db.refresh(f)
    return f


# ── criar categoria ─────────────────────────────────────────────

def test_venda_sem_grupo_vira_prato(client, admin_headers):
    r = client.post("/categorias", json={"nome": "Doces", "tipo": "venda"}, headers=admin_headers)
    assert r.status_code == 201
    assert r.json()["grupo"] == "prato"


def test_venda_com_grupo_bebida(client, admin_headers):
    r = client.post("/categorias", json={"nome": "Refris", "tipo": "venda", "grupo": "bebida"}, headers=admin_headers)
    assert r.status_code == 201
    assert r.json()["grupo"] == "bebida"


def test_composicao_nasce_sem_grupo(client, admin_headers):
    r = client.post("/categorias", json={"nome": "Massas", "tipo": "composicao"}, headers=admin_headers)
    assert r.status_code == 201
    assert r.json()["grupo"] is None


def test_grupo_invalido_da_422(client, admin_headers):
    r = client.post("/categorias", json={"nome": "X", "tipo": "venda", "grupo": "sobremesa"}, headers=admin_headers)
    assert r.status_code == 422


def test_grupo_em_categoria_de_composicao_da_422(client, admin_headers):
    r = client.post("/categorias", json={"nome": "X", "tipo": "composicao", "grupo": "prato"}, headers=admin_headers)
    assert r.status_code == 422


# ── trocar grupo ────────────────────────────────────────────────

def test_trocar_grupo_move_itens_e_informa_quantidade(client, db, admin_headers, cat_venda):
    _item_avulso(db, cat_venda, "Feijoada")
    _item_avulso(db, cat_venda, "Strogonoff")

    r = client.put(f"/categorias/{cat_venda.id}", json={"grupo": "bebida"}, headers=admin_headers)

    assert r.status_code == 200
    assert r.json()["grupo"] == "bebida"
    assert r.json()["itens_movidos"] == 2


def test_trocar_para_bebida_limpa_campos_de_prato(client, db, admin_headers, cat_venda):
    item = _item_avulso(
        db, cat_venda, "Feijoada",
        serves_people=4, calories_kcal=500, components=[FoodComponent(name="Arroz", position=0)],
    )

    client.put(f"/categorias/{cat_venda.id}", json={"grupo": "bebida"}, headers=admin_headers)

    db.refresh(item)
    assert item.serves_people is None
    assert item.calories_kcal is None
    assert item.components == []


def test_trocar_para_o_mesmo_grupo_nao_move_nada(client, db, admin_headers, cat_venda):
    _item_avulso(db, cat_venda, "Feijoada")

    r = client.put(f"/categorias/{cat_venda.id}", json={"grupo": "prato"}, headers=admin_headers)

    assert r.status_code == 200
    assert r.json()["itens_movidos"] == 0


def test_grupo_em_categoria_de_composicao_no_put_da_422(client, admin_headers, cat_composicao):
    r = client.put(f"/categorias/{cat_composicao.id}", json={"grupo": "bebida"}, headers=admin_headers)
    assert r.status_code == 422


def test_grupo_null_no_put_da_422(client, admin_headers, cat_venda):
    r = client.put(f"/categorias/{cat_venda.id}", json={"grupo": None}, headers=admin_headers)
    assert r.status_code == 422