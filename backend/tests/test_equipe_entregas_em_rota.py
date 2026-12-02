from datetime import datetime

from sqlalchemy import event

from app.core.seguranca import hash_password
from app.model.models import AdminUser

MOMENTO = datetime(2026, 11, 10, 12, 0)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _patch(client, headers, membro, **corpo):
    return client.patch(f"/admin/equipe/{membro.id}", json=corpo, headers=headers)


def _lista(client, headers) -> dict:
    return {m["login"]: m for m in client.get("/admin/equipe", headers=headers).json()}


def _em_rota(pedido_em, entregador, quantidade=1):
    return [
        pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=entregador.id)
        for _ in range(quantidade)
    ]


def test_conta_so_saiu_para_entrega_do_proprio_entregador(
    client, admin_headers, atendente_user, entregador_user, pedido_em
):
    _em_rota(pedido_em, entregador_user, 2)
    pedido_em("PRONTO", MOMENTO, driver_id=entregador_user.id)
    pedido_em("ENTREGUE", MOMENTO, driver_id=entregador_user.id)
    pedido_em("SAIU_PARA_ENTREGA", MOMENTO)

    membros = _lista(client, admin_headers)
    assert membros[entregador_user.login]["entregas_em_rota"] == 2
    assert membros[atendente_user.login]["entregas_em_rota"] == 0


def test_sem_entregas_o_campo_e_zero(client, admin_headers, admin_user, entregador_user):
    membros = _lista(client, admin_headers)
    assert membros[entregador_user.login]["entregas_em_rota"] == 0
    assert membros[admin_user.login]["entregas_em_rota"] == 0


def test_pedido_de_outro_restaurante_nao_conta(
    client, admin_headers, entregador_user, outro_restaurante, pedido_em
):
    pedido_em(
        "SAIU_PARA_ENTREGA",
        MOMENTO,
        restaurant_id=outro_restaurante.id,
        driver_id=entregador_user.id,
    )
    assert _lista(client, admin_headers)[entregador_user.login]["entregas_em_rota"] == 0


def test_patch_devolve_entregas_em_rota(client, admin_headers, entregador_user, pedido_em):
    _em_rota(pedido_em, entregador_user, 2)
    r = _patch(client, admin_headers, entregador_user, name="Pedro Souza")
    assert r.status_code == 200
    assert r.json()["entregas_em_rota"] == 2


def test_desativar_entregador_com_entrega_em_rota_nao_bloqueia(
    client, db, admin_headers, entregador_user, pedido_em, token_para
):
    pedidos = _em_rota(pedido_em, entregador_user, 2)
    antigo = _bearer(token_para(entregador_user))

    r = _patch(client, admin_headers, entregador_user, is_active=False)
    assert r.status_code == 200
    assert r.json()["is_active"] is False
    assert r.json()["entregas_em_rota"] == 2
    assert client.get("/auth/me", headers=antigo).status_code == 401

    for pedido in pedidos:
        db.refresh(pedido)
        assert pedido.driver_id == entregador_user.id
        assert pedido.status.code == "SAIU_PARA_ENTREGA"


def test_trocar_papel_de_entregador_com_entrega_em_rota_nao_bloqueia(
    client, admin_headers, entregador_user, pedido_em
):
    _em_rota(pedido_em, entregador_user, 1)
    r = _patch(client, admin_headers, entregador_user, role="atendente")
    assert r.status_code == 200
    assert r.json()["role"] == "atendente"
    assert r.json()["entregas_em_rota"] == 1


def test_lista_faz_uma_unica_consulta_de_pedidos(
    client, db, admin_headers, restaurante, entregador_user, pedido_em
):
    outro = AdminUser(
        restaurant_id=restaurante.id,
        name="Paulo Entregador",
        login="paulo.entregador",
        password_hash=hash_password("senha123"),
        role="entregador",
        is_active=True,
    )
    db.add(outro)
    db.flush()
    _em_rota(pedido_em, entregador_user, 2)
    _em_rota(pedido_em, outro, 1)

    consultas = []

    def registrar(conn, cursor, statement, parameters, context, executemany):
        consultas.append(" ".join(statement.split()).lower())

    conexao = db.get_bind()
    event.listen(conexao, "before_cursor_execute", registrar)
    try:
        r = client.get("/admin/equipe", headers=admin_headers)
    finally:
        event.remove(conexao, "before_cursor_execute", registrar)

    assert r.status_code == 200
    por_login = {m["login"]: m["entregas_em_rota"] for m in r.json()}
    assert por_login[entregador_user.login] == 2
    assert por_login["paulo.entregador"] == 1
    assert len([c for c in consultas if "from pedido " in c]) == 1