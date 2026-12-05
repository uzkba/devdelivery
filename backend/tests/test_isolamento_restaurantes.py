from app.model.models import Combo, CustomerAddress, Food, FoodCategory, MealBox


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_admin_de_outro_restaurante_nao_enxerga_nem_apaga_recursos(
    client, db, outro_admin_headers,
    alimento_arroz, cat_composicao, marmita_pronta, combo_teste, pedido_teste,
):
    alvos = [
        ("GET", f"/alimentos/{alimento_arroz.id}"),
        ("DELETE", f"/alimentos/{alimento_arroz.id}"),
        ("GET", f"/categorias/{cat_composicao.id}"),
        ("DELETE", f"/categorias/{cat_composicao.id}"),
        ("GET", f"/admin/marmitas/{marmita_pronta.id}"),
        ("DELETE", f"/admin/marmitas/{marmita_pronta.id}"),
        ("GET", f"/admin/combos/{combo_teste.id}"),
        ("DELETE", f"/admin/combos/{combo_teste.id}"),
        ("GET", f"/pedidos/{pedido_teste.id}"),
    ]
    falhas = []
    for metodo, caminho in alvos:
        status = client.request(metodo, caminho, headers=outro_admin_headers).status_code
        if status != 404:
            falhas.append(f"{metodo} {caminho} -> {status}")
    assert falhas == [], "Deveriam retornar 404: " + "; ".join(falhas)

    db.expire_all()
    assert db.get(Food, alimento_arroz.id) is not None
    assert db.get(FoodCategory, cat_composicao.id) is not None
    assert db.get(MealBox, marmita_pronta.id) is not None
    assert db.get(Combo, combo_teste.id) is not None


def test_listagens_do_admin_b_nao_trazem_dados_do_restaurante_a(
    client, outro_admin_headers,
    alimento_arroz, cat_composicao, marmita_pronta, combo_teste, pedido_teste, atendente_user,
):
    ids_a = {
        "alimento": alimento_arroz.id,
        "categoria": cat_composicao.id,
        "marmita": marmita_pronta.id,
        "combo": combo_teste.id,
        "pedido": pedido_teste.id,
        "membro da equipe": atendente_user.id,
    }
    for rota in ["/alimentos", "/categorias", "/admin/marmitas", "/admin/combos", "/pedidos", "/admin/equipe"]:
        resp = client.get(rota, headers=outro_admin_headers)
        assert resp.status_code == 200, f"{rota} -> {resp.status_code}"
        for nome, id_ in ids_a.items():
            assert str(id_) not in resp.text, f"{rota} vazou {nome} do restaurante A"


def test_cliente_nao_acessa_pedido_nem_endereco_de_outro_cliente(
    client, db, outro_cliente, token_para_cliente, pedido_teste, endereco,
):
    headers = _bearer(token_para_cliente(outro_cliente))
    alvos = [
        ("GET", f"/pedidos/cliente/{pedido_teste.id}"),
        ("GET", f"/pedidos/cliente/{pedido_teste.id}/repetir"),
        ("DELETE", f"/clientes/me/enderecos/{endereco.id}"),
        ("PATCH", f"/clientes/me/enderecos/{endereco.id}/padrao"),
    ]
    falhas = []
    for metodo, caminho in alvos:
        status = client.request(metodo, caminho, headers=headers).status_code
        if status != 404:
            falhas.append(f"{metodo} {caminho} -> {status}")
    assert falhas == [], "Deveriam retornar 404: " + "; ".join(falhas)

    db.expire_all()
    assert db.get(CustomerAddress, endereco.id) is not None

    meus_pedidos = client.get("/pedidos/me", headers=headers)
    assert str(pedido_teste.id) not in meus_pedidos.text
    meus_enderecos = client.get("/clientes/me/enderecos/", headers=headers)
    assert str(endereco.id) not in meus_enderecos.text


def test_detalhe_publico_nao_serve_marmita_de_outro_restaurante(client, restaurante, marmita_b):
    resp = client.get(f"/restaurantes/{restaurante.slug}/marmitas/{marmita_b.id}")
    assert resp.status_code == 404