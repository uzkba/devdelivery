"""vegetariano no publico e pedidos_30d no admin."""
from app.services.cardapio_publico_service import montar_home
from app.services.detalhe_publico_service import detalhar_marmita, detalhar_produto


def test_cardapio_e_detalhe_trazem_vegetariano(db, restaurante, alimento_so_venda):
    alimento_so_venda.is_vegetarian = True
    alimento_so_venda.is_featured = True
    db.flush()

    home = montar_home(db, restaurante.id)

    assert home["secoes"][0]["categorias"][0]["itens"][0]["vegetariano"] is True
    assert home["destaques"][0]["vegetariano"] is True
    assert detalhar_produto(db, restaurante.id, alimento_so_venda.id)["vegetariano"] is True


def test_composicao_da_marmita_pronta_traz_vegetariano(
    client, db, restaurante, admin_headers, alimento_arroz
):
    alimento_arroz.is_vegetarian = True
    db.flush()
    marmita = client.post(
        "/admin/marmitas",
        json={"nome": "Executiva", "tipo": "PRONTA", "preco": "20",
                "composicao": [{"alimento_id": str(alimento_arroz.id), "quantidade_fixa": 1}]},
        headers=admin_headers,
    ).json()

    assert marmita["pedidos_30d"] == 0
    detalhe = detalhar_marmita(db, restaurante.id, marmita["id"])
    assert detalhe["composicao"][0]["vegetariano"] is True
    lista = client.get("/admin/marmitas", headers=admin_headers).json()
    assert lista["itens"][0]["pedidos_30d"] == 0


def test_combo_traz_pedidos_30d(client, admin_headers, alimento_so_venda):
    combo = client.post(
        "/admin/combos",
        json={"nome": "Combo", "preco": "30",
                "itens_alimento": [{"alimento_id": str(alimento_so_venda.id), "quantidade": 1}]},
        headers=admin_headers,
    ).json()

    assert combo["pedidos_30d"] == 0
    lista = client.get("/admin/combos", headers=admin_headers).json()
    assert lista["itens"][0]["pedidos_30d"] == 0