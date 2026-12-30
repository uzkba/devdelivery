"""Produtos = pratos e bebidas."""
from decimal import Decimal

import pytest

from app.model.models import Food


def _payload(categoria, nome="Lasanha", **extra):
    return {"nome": nome, "categoria_id": str(categoria.id), "preco": "25.00", **extra}


def _criar(client, headers, categoria, **extra):
    return client.post("/produtos", json=_payload(categoria, **extra), headers=headers)


def test_criar_prato_completo(client, admin_headers, cat_venda):
    r = _criar(
        client, admin_headers, cat_venda,
        vegetariano=True, destaque=True, serve_pessoas=2,
        porcao_quantidade="500", porcao_unidade="g",
        componentes=[{"nome": "Molho"}, {"nome": "Massa"}],
    )

    assert r.status_code == 201, r.text
    dados = r.json()
    assert dados["grupo"] == "prato"
    assert Decimal(dados["preco"]) == Decimal("25")
    assert dados["vegetariano"] is True and dados["destaque"] is True
    assert [c["nome"] for c in dados["componentes"]] == ["Molho", "Massa"]
    assert dados["pedidos_30d"] == 0


@pytest.mark.parametrize(
    "extra", [{"preco": None}, {"preco": "-1"}, {"porcao_quantidade": "100"}]
)
def test_dados_invalidos_dao_422(client, admin_headers, cat_venda, extra):
    assert _criar(client, admin_headers, cat_venda, **extra).status_code == 422


def test_categoria_de_composicao_da_422(client, admin_headers, cat_composicao):
    assert _criar(client, admin_headers, cat_composicao).status_code == 422


@pytest.mark.parametrize(
    "extra", [{"serve_pessoas": 2}, {"calorias_kcal": 10}, {"componentes": [{"nome": "Gelo"}]}]
)
def test_bebida_nao_aceita_campo_de_prato(client, admin_headers, cat_venda_bebida, extra):
    assert _criar(client, admin_headers, cat_venda_bebida, **extra).status_code == 422


def test_listar_filtra_por_grupo_e_ignora_ingredientes(
    client, admin_headers, alimento_so_venda, alimento_bebida, alimento_arroz
):
    def nomes(query=""):
        return {p["nome"] for p in client.get(f"/produtos{query}", headers=admin_headers).json()}

    assert nomes() == {"Feijoada", "Suco de laranja"}
    assert nomes("?grupo=bebida") == {"Suco de laranja"}
    assert client.get(f"/produtos/{alimento_arroz.id}", headers=admin_headers).status_code == 404


def test_atualizar_preco_e_componentes(client, admin_headers, cat_venda):
    criado = _criar(client, admin_headers, cat_venda, componentes=[{"nome": "Molho"}]).json()

    r = client.put(
        f"/produtos/{criado['id']}",
        json={"preco": "30", "componentes": [], "nome": None},
        headers=admin_headers,
    )

    assert r.status_code == 200
    assert Decimal(r.json()["preco"]) == Decimal("30")
    assert r.json()["componentes"] == []
    assert r.json()["nome"] == "Lasanha"


def test_mover_prato_para_bebida_exige_limpar(
    client, admin_headers, cat_venda, cat_venda_bebida
):
    criado = _criar(client, admin_headers, cat_venda, serve_pessoas=2).json()
    url = f"/produtos/{criado['id']}"
    mudar = {"categoria_id": str(cat_venda_bebida.id)}

    assert client.put(url, json=mudar, headers=admin_headers).status_code == 422
    r = client.put(url, json={**mudar, "serve_pessoas": None}, headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["grupo"] == "bebida"


def test_desativar_e_excluir(client, db, admin_headers, alimento_so_venda):
    url = f"/produtos/{alimento_so_venda.id}"
    item_id = alimento_so_venda.id

    r = client.patch(f"{url}/ativo", json={"ativo": False}, headers=admin_headers)
    assert r.json()["ativo"] is False

    assert client.delete(url, headers=admin_headers).status_code == 204
    db.expire_all()
    assert db.get(Food, item_id) is None


def test_excluir_produto_de_combo_da_409(client, admin_headers, alimento_so_venda):
    combo = client.post(
        "/admin/combos",
        json={
            "nome": "Combo Família",
            "preco": "30",
            "itens_alimento": [{"alimento_id": str(alimento_so_venda.id), "quantidade": 2}],
        },
        headers=admin_headers,
    )
    assert combo.status_code == 201, combo.text

    r = client.delete(f"/produtos/{alimento_so_venda.id}", headers=admin_headers)

    assert r.status_code == 409
    assert "Combo Família" in r.json()["detail"]


def test_marcar_esgotado(client, admin_headers, alimento_so_venda, alimento_arroz):
    r = client.patch(
        f"/produtos/{alimento_so_venda.id}/esgotado",
        json={"esgotado": True},
        headers=admin_headers,
    )
    assert r.status_code == 200
    assert r.json()["esgotado_hoje"] is True

    errado = client.patch(
        f"/produtos/{alimento_arroz.id}/esgotado", json={"esgotado": True}, headers=admin_headers
    )
    assert errado.status_code == 404


def test_bebida_aceita_porcao(client, admin_headers, cat_venda_bebida):
    r = _criar(
        client, admin_headers, cat_venda_bebida, porcao_quantidade="300", porcao_unidade="ml"
    )
    assert r.status_code == 201
    assert r.json()["porcao_unidade"] == "ml"


def test_grupo_invalido_da_422(client, admin_headers):
    assert client.get("/produtos?grupo=sobremesa", headers=admin_headers).status_code == 422