"""Categoria opcional na marmita personalizavel e combo so com produtos."""
import uuid

import pytest

from app.model.models import MealBox
from app.schemas.pedido_schemas import ItemMarmitaIn
from app.services.detalhe_publico_service import detalhar_marmita
from app.services.pedido_snapshot_service import montar_item_pedido


def _categoria(categoria, quantidade=1, opcional=False):
    return {
        "categoria_alimento_id": str(categoria.id),
        "quantidade_exigida": quantidade,
        "opcional": opcional,
    }


def _criar(client, headers, categorias):
    return client.post(
        "/admin/marmitas",
        json={"nome": "Monte a sua", "tipo": "PERSONALIZAVEL", "preco": "20",
                "categorias": categorias},
        headers=headers,
    )


@pytest.fixture
def molhos(client, admin_headers):
    r = client.post("/categorias", json={"nome": "Molhos", "tipo": "composicao"},
                    headers=admin_headers)
    return type("Categoria", (), {"id": uuid.UUID(r.json()["id"])})


@pytest.fixture
def marmita(client, db, admin_headers, alimento_arroz, cat_composicao, molhos):
    r = _criar(client, admin_headers,
               [_categoria(cat_composicao), _categoria(molhos, 2, opcional=True)])
    assert r.status_code == 201, r.text
    assert [c["opcional"] for c in r.json()["categorias"]] == [False, True]
    return db.get(MealBox, uuid.UUID(r.json()["id"]))


@pytest.fixture
def alho(client, admin_headers, molhos):
    r = client.post("/alimentos", json={"nome": "Alho", "categoria_id": str(molhos.id)},
                    headers=admin_headers)
    return r.json()["id"]


@pytest.mark.parametrize("opcional, quantidade", [(True, 0), (True, 1)])
def test_exige_categoria_obrigatoria_e_quantidade(
    client, admin_headers, cat_composicao, opcional, quantidade
):
    r = _criar(client, admin_headers, [_categoria(cat_composicao, quantidade, opcional)])

    assert r.status_code == 422


def _pedido(marmita, arroz, molhos, alho=None, quantidade=0):
    selecoes = [{"categoria_id": arroz.composition_category_id,
                 "alimentos": [{"alimento_id": arroz.id, "quantidade": 1}]}]
    if quantidade:
        selecoes.append({"categoria_id": molhos.id,
                         "alimentos": [{"alimento_id": alho, "quantidade": quantidade}]})
    return ItemMarmitaIn(tipo="MARMITA", marmita_id=marmita.id, selecoes=selecoes)


@pytest.mark.parametrize("quantidade", [0, 1, 2])
def test_opcional_aceita_de_zero_ao_limite(
    db, restaurante, marmita, alimento_arroz, molhos, alho, quantidade
):
    item = _pedido(marmita, alimento_arroz, molhos, alho, quantidade)

    montado = montar_item_pedido(db, restaurante.id, item)

    opcionais = [e["opcional"] for e in montado.snapshot["escolhas"]]
    assert opcionais == ([False, True] if quantidade else [False])


def test_opcional_acima_do_limite_da_422(
    db, restaurante, marmita, alimento_arroz, molhos, alho
):
    with pytest.raises(Exception, match="no máximo 2"):
        montar_item_pedido(db, restaurante.id, _pedido(marmita, alimento_arroz, molhos, alho, 3))


def test_opcional_sem_opcoes_nao_indisponibiliza(db, restaurante, marmita):
    detalhe = detalhar_marmita(db, restaurante.id, marmita.id)

    assert [c["opcional"] for c in detalhe["categorias"]] == [False, True]
    assert detalhe["categorias"][1]["opcoes"] == []
    assert detalhe["disponivel"] is True


def test_combo_recusa_alimento_de_composicao(client, admin_headers, alimento_arroz):
    r = client.post(
        "/admin/combos",
        json={"nome": "Combo", "preco": "30",
              "itens_alimento": [{"alimento_id": str(alimento_arroz.id), "quantidade": 1}]},
        headers=admin_headers,
    )

    assert r.status_code == 422
    assert "Só pratos e bebidas" in r.json()["detail"]