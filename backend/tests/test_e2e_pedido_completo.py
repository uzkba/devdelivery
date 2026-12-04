from decimal import Decimal

from app.core.tempo import hoje_local
from app.model.models import DeliveryChargeMode
from tests.helpers_pedido import (
    config_entrega,
    corpo_pedido,
    criar_avulso,
    item_avulso,
)


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def _ok(resp, esperado=200):
    assert resp.status_code == esperado, (
        f"{resp.request.method} {resp.request.url.path} -> {resp.status_code}: {resp.text}"
    )
    return resp.json() if resp.content else None


def _status(client, headers, pedido_id):
    return _ok(client.get(f"/pedidos/{pedido_id}", headers=headers))["status"]["codigo"]


def test_pedido_de_entrega_do_cadastro_ao_fechamento_do_caixa(
    client, restaurante, admin_headers, atendente_user, caixa_user, entregador_user, token_para
):
    atendente = _bearer(token_para(atendente_user))
    caixa = _bearer(token_para(caixa_user))
    entregador = _bearer(token_para(entregador_user))
    slug = restaurante.slug

    # 1. o admin configura o restaurante
    _ok(
        client.put(
            "/admin/restaurante/entrega",
            json={
                "entrega_ativa": True,
                "retirada_ativa": True,
                "modo": DeliveryChargeMode.FIXO.value,
                "valor_fixo": "5.00",
            },
            headers=admin_headers,
        )
    )
    _ok(
        client.put(
            "/admin/restaurante/pagamentos",
            json={"aceitas": ["DINHEIRO", "PIX"]},
            headers=admin_headers,
        )
    )

    # 2. o admin monta o cardápio: categorias, alimentos, marmita e combo
    carnes = _ok(
        client.post("/categorias", json={"nome": "Carnes", "tipo": "composicao"}, headers=admin_headers),
        201,
    )
    pratos = _ok(
        client.post("/categorias", json={"nome": "Pratos do dia", "tipo": "venda"}, headers=admin_headers),
        201,
    )
    frango = _ok(
        client.post(
            "/alimentos",
            json={"nome": "Frango grelhado", "categoria_id": carnes["id"]},
            headers=admin_headers,
        ),
        201,
    )
    feijoada = _ok(
        client.post(
            "/alimentos",
            json={
                "nome": "Feijoada",
                "categoria_venda_id": pratos["id"],
                "vendavel_avulso": True,
                "preco_avulso": "32.90",
            },
            headers=admin_headers,
        ),
        201,
    )
    marmita = _ok(
        client.post(
            "/admin/marmitas",
            json={
                "nome": "Marmita Fit",
                "tipo": "PRONTA",
                "preco": "24.90",
                "composicao": [{"alimento_id": frango["id"], "quantidade_fixa": 1}],
            },
            headers=admin_headers,
        ),
        201,
    )
    combo = _ok(
        client.post(
            "/admin/combos",
            json={
                "nome": "Combo Almoço",
                "preco": "45.00",
                "itens_marmita": [{"marmita_id": marmita["id"], "quantidade": 1}],
                "itens_alimento": [{"alimento_id": feijoada["id"], "quantidade": 1}],
            },
            headers=admin_headers,
        ),
        201,
    )

    # 3. o cardápio público mostra tudo, e cada item tem página de detalhe
    cardapio = client.get(f"/restaurantes/{slug}/cardapio")
    assert cardapio.status_code == 200, cardapio.text
    for item in (marmita, combo, feijoada):
        assert item["id"] in cardapio.text
    _ok(client.get(f"/restaurantes/{slug}/marmitas/{marmita['id']}"))
    _ok(client.get(f"/restaurantes/{slug}/combos/{combo['id']}"))
    _ok(client.get(f"/restaurantes/{slug}/produtos/{feijoada['id']}"))

    # 4. o cliente se registra, entra e cadastra o endereço
    telefone, senha = "11977770000", "Cliente#2026Forte"
    _ok(
        client.post(
            "/clientes/registrar",
            json={"name": "Joana Cliente", "phone": telefone, "password": senha},
        ),
        201,
    )
    token = _ok(client.post("/clientes/login", json={"phone": telefone, "password": senha}))
    cliente = _bearer(token["access_token"])
    endereco = _ok(
        client.post(
            "/clientes/me/enderecos/",
            json={
                "street": "Rua das Flores",
                "number": "123",
                "neighborhood": "Centro",
                "primary_address": True,
            },
            headers=cliente,
        ),
        201,
    )

    # 5. o cliente faz um pedido com um item de cada tipo, pagando em dinheiro
    pedido = _ok(
        client.post(
            "/pedidos",
            json={
                "restaurante_slug": slug,
                "tipo_atendimento": "ENTREGA",
                "endereco_id": endereco["id"],
                "forma_pagamento": "DINHEIRO",
                "valor_pago_dinheiro": "150.00",
                "itens": [
                    {"tipo": "MARMITA", "marmita_id": marmita["id"], "quantidade": 2},
                    {"tipo": "COMBO", "combo_id": combo["id"], "quantidade": 1},
                    {"tipo": "AVULSO", "alimento_id": feijoada["id"], "quantidade": 1},
                ],
            },
            headers=cliente,
        ),
        201,
    )
    pid = pedido["id"]
    assert pedido["status"]["codigo"] == "CRIADO"
    assert len(pedido["itens"]) == 3
    # 2 x 24,90 + 45,00 + 32,90 = 127,70; mais 5,00 de entrega = 132,70; troco de 150,00
    assert Decimal(pedido["valor_itens"]) == Decimal("127.70")
    assert Decimal(pedido["valor_entrega"]) == Decimal("5.00")
    assert Decimal(pedido["valor_total"]) == Decimal("132.70")
    assert Decimal(pedido["valor_troco"]) == Decimal("17.30")

    # 6. o atendente conduz o pedido até sair para a entrega
    assert str(entregador_user.id) in str(_ok(client.get("/pedidos/entregadores", headers=atendente)))
    for acao, esperado in [("aceitar", "CONFIRMADO"), ("preparo", "EM_PREPARO"), ("pronto", "PRONTO")]:
        _ok(client.post(f"/pedidos/{pid}/{acao}", headers=atendente))
        assert _status(client, atendente, pid) == esperado
    _ok(
        client.post(
            f"/pedidos/{pid}/enviar",
            json={"entregador_id": str(entregador_user.id)},
            headers=atendente,
        )
    )
    assert _status(client, atendente, pid) == "SAIU_PARA_ENTREGA"

    # 7. o entregador vê a entrega e a conclui
    assert pid in str(_ok(client.get("/entregador/entregas", headers=entregador)))
    _ok(client.post(f"/entregador/entregas/{pid}/entregue", headers=entregador))
    assert _status(client, atendente, pid) == "ENTREGUE"

    # 8. o cliente enxerga o pedido concluído
    assert pid in _ok(client.get("/pedidos/me", headers=cliente)).__str__()
    assert _ok(client.get(f"/pedidos/cliente/{pid}", headers=cliente))["status"]["codigo"] == "ENTREGUE"

    # 9. o caixa abre o dia e fecha conferindo exatamente o que o sistema espera
    _ok(client.post("/caixa/abrir", json={}, headers=caixa), 201)
    dia = _ok(client.get("/caixa/dia", headers=caixa))
    assert dia["quantidade_pedidos"] == 1
    assert dia["pedidos_em_aberto"] == 0
    assert dia["pode_fechar"] is True
    assert Decimal(dia["total_vendas"]) == Decimal(pedido["valor_total"])

    _ok(
        client.post(
            "/caixa/fechar",
            json={
                "contagem": {f["forma"]: f["valor_esperado"] for f in dia["formas"]},
                "acertos": [
                    {"entregador_id": e["entregador_id"], "valor_repassado": e["valor_esperado"]}
                    for e in dia["entregadores"]
                ],
            },
            headers=caixa,
        )
    )
    historico = _ok(client.get("/caixa/historico", headers=caixa))
    assert historico["total"] == 1
    resumo = historico["items"][0]
    assert resumo["quantidade_pedidos"] == 1
    assert resumo["tem_diferenca"] is False
    detalhe = _ok(client.get(f"/caixa/historico/{resumo['id']}", headers=caixa))
    assert Decimal(detalhe["diferenca"]) == Decimal("0")

    # 10. os relatórios refletem a venda
    periodo = {"data_inicio": hoje_local().isoformat(), "data_fim": hoje_local().isoformat()}
    vendas = _ok(client.get("/relatorios/vendas", params=periodo, headers=caixa))
    assert vendas["quantidade_pedidos"] == 1
    assert Decimal(vendas["total_vendas"]) == Decimal(pedido["valor_total"])
    assert [f["forma"] for f in vendas["por_forma_pagamento"]] == ["DINHEIRO"]
    campeoes = _ok(client.get("/relatorios/itens-campeoes", params=periodo, headers=caixa))
    assert len(campeoes["items"]) == 3


def test_retirada_recusa_e_cancelamento_nao_entram_no_faturamento(
    db, client, restaurante, cat_venda, cliente, token_para_cliente,
    atendente_user, caixa_user, token_para,
):
    config_entrega(db, restaurante)
    avulso = criar_avulso(db, restaurante, cat_venda, "Feijoada", "32.90")
    cli = _bearer(token_para_cliente(cliente))
    atendente = _bearer(token_para(atendente_user))
    caixa = _bearer(token_para(caixa_user))

    def novo_pedido():
        corpo = corpo_pedido(restaurante, [item_avulso(avulso)], tipo_atendimento="RETIRADA")
        return _ok(client.post("/pedidos", json=corpo, headers=cli), 201)["id"]

    # retirada concluída: a única que fatura
    concluido = novo_pedido()
    for acao in ("aceitar", "preparo", "pronto", "retirado"):
        _ok(client.post(f"/pedidos/{concluido}/{acao}", headers=atendente))
    assert _status(client, atendente, concluido) == "RETIRADO"

    # recusado antes de aceitar
    recusado = novo_pedido()
    _ok(client.post(f"/pedidos/{recusado}/recusar", json={"motivo": "Sem estoque hoje"}, headers=atendente))
    assert _status(client, atendente, recusado) == "RECUSADO"

    # cancelado depois de aceito
    cancelado = novo_pedido()
    _ok(client.post(f"/pedidos/{cancelado}/aceitar", headers=atendente))
    _ok(client.post(f"/pedidos/{cancelado}/cancelar", json={"motivo": "Cliente desistiu"}, headers=atendente))
    assert _status(client, atendente, cancelado) == "CANCELADO"

    # o cliente é avisado do motivo da recusa
    assert "Sem estoque hoje" in client.get("/pedidos/me/avisos", headers=cli).text

    # só o pedido retirado entra nas vendas
    periodo = {"data_inicio": hoje_local().isoformat(), "data_fim": hoje_local().isoformat()}
    vendas = _ok(client.get("/relatorios/vendas", params=periodo, headers=caixa))
    assert vendas["quantidade_pedidos"] == 1
    assert Decimal(vendas["total_vendas"]) == Decimal("32.90")