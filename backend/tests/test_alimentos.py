"""Alimentos = ingredientes das marmitas."""
import uuid

import pytest

from app.model.models import Food


def _criar(client, headers, categoria, nome="Arroz integral", **extra):
    return client.post(
        "/alimentos",
        json={"nome": nome, "categoria_id": str(categoria.id), **extra},
        headers=headers,
    )


def test_criar_ingrediente(client, admin_headers, cat_composicao):
    r = _criar(client, admin_headers, cat_composicao, vegetariano=True)

    assert r.status_code == 201
    dados = r.json()
    assert dados["categoria_id"] == str(cat_composicao.id)
    assert dados["vegetariano"] is True
    assert dados["ativo"] is True and dados["serve_hoje"] is True
    assert "preco" not in dados and "vendavel_avulso" not in dados


def test_categoria_de_venda_da_422(client, admin_headers, cat_venda):
    assert _criar(client, admin_headers, cat_venda).status_code == 422


def test_categoria_de_outro_restaurante_da_404(client, admin_headers, cat_composicao_b):
    assert _criar(client, admin_headers, cat_composicao_b).status_code == 404


def test_sem_categoria_da_422(client, admin_headers):
    assert client.post("/alimentos", json={"nome": "X"}, headers=admin_headers).status_code == 422


def test_listar_so_ingredientes_ativos_por_padrao(
    client, admin_headers, alimento_arroz, alimento_inativo, alimento_so_venda
):
    nomes = [a["nome"] for a in client.get("/alimentos", headers=admin_headers).json()]
    todos = [
        a["nome"]
        for a in client.get("/alimentos?incluir_inativos=true", headers=admin_headers).json()
    ]

    assert nomes == ["Arroz"]
    assert set(todos) == {"Arroz", "Alimento Inativo"}


@pytest.mark.parametrize("fixture", ["alimento_so_venda", "alimento_b"])
def test_produto_ou_item_alheio_nao_e_alimento(client, admin_headers, request, fixture):
    item = request.getfixturevalue(fixture)
    assert client.get(f"/alimentos/{item.id}", headers=admin_headers).status_code == 404
    assert client.delete(f"/alimentos/{item.id}", headers=admin_headers).status_code == 404


def test_atualizar_parcial_e_limpar_descricao(client, admin_headers, cat_composicao):
    criado = _criar(client, admin_headers, cat_composicao, descricao="Soltinho").json()

    r = client.put(
        f"/alimentos/{criado['id']}",
        json={"descricao": None, "nome": None, "vegetariano": True},
        headers=admin_headers,
    )

    assert r.status_code == 200
    assert r.json()["descricao"] is None
    assert r.json()["nome"] == "Arroz integral"
    assert r.json()["vegetariano"] is True


def test_ativar_e_desativar(client, admin_headers, alimento_arroz):
    url = f"/alimentos/{alimento_arroz.id}/ativo"

    assert client.patch(url, json={"ativo": False}, headers=admin_headers).json()["ativo"] is False
    assert client.patch(url, json={"ativo": True}, headers=admin_headers).json()["ativo"] is True


def test_excluir_apaga_de_verdade(client, db, admin_headers, alimento_arroz):
    item_id = alimento_arroz.id

    r = client.delete(f"/alimentos/{item_id}", headers=admin_headers)

    assert r.status_code == 204
    db.expire_all()
    assert db.get(Food, item_id) is None


def test_excluir_item_de_marmita_da_409_com_o_nome(
    client, admin_headers, alimento_arroz, cat_composicao
):
    marmita = client.post(
        "/admin/marmitas",
        json={
            "nome": "Executiva",
            "tipo": "PRONTA",
            "preco": "20",
            "composicao": [{"alimento_id": str(alimento_arroz.id), "quantidade_fixa": 1}],
        },
        headers=admin_headers,
    )
    assert marmita.status_code == 201, marmita.text

    r = client.delete(f"/alimentos/{alimento_arroz.id}", headers=admin_headers)

    assert r.status_code == 409
    assert "Executiva" in r.json()["detail"]


def test_inexistente_da_404(client, admin_headers):
    assert client.get(f"/alimentos/{uuid.uuid4()}", headers=admin_headers).status_code == 404