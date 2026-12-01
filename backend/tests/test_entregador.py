from datetime import datetime

from app.core.seguranca import hash_password
from app.model.models import AdminUser, Order

MOMENTO = datetime(2026, 11, 10, 12, 0)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _novo_entregador(db, restaurante, login="joana.entregadora") -> AdminUser:
    user = AdminUser(
        restaurant_id=restaurante.id,
        name="Joana Entregadora",
        login=login,
        password_hash=hash_password("senha123"),
        role="entregador",
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.refresh(user)
    return user


def test_lista_so_as_entregas_em_rota_do_proprio_entregador(
    client, db, restaurante, entregador_user, pedido_em, token_para
):
    outro = _novo_entregador(db, restaurante)
    minha = pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=entregador_user.id)
    pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=outro.id)
    pedido_em("PRONTO", MOMENTO, driver_id=None)
    pedido_em("ENTREGUE", MOMENTO, driver_id=entregador_user.id)

    r = client.get("/entregador/entregas", headers=_bearer(token_para(entregador_user)))
    assert r.status_code == 200
    dados = r.json()
    assert [e["id"] for e in dados] == [str(minha.id)]
    assert dados[0]["status"] == "SAIU_PARA_ENTREGA"
    assert dados[0]["forma_pagamento"] == "DINHEIRO"


def test_aba_concluidas(client, db, restaurante, entregador_user, pedido_em, token_para):
    outro = _novo_entregador(db, restaurante)
    feita = pedido_em("ENTREGUE", MOMENTO, driver_id=entregador_user.id)
    pedido_em("ENTREGUE", MOMENTO, driver_id=outro.id)
    pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=entregador_user.id)

    r = client.get(
        "/entregador/entregas?aba=concluidas", headers=_bearer(token_para(entregador_user))
    )
    assert r.status_code == 200
    assert [e["id"] for e in r.json()] == [str(feita.id)]


def test_aba_invalida(client, entregador_user, token_para):
    r = client.get(
        "/entregador/entregas?aba=todas", headers=_bearer(token_para(entregador_user))
    )
    assert r.status_code == 422


def test_outros_papeis_nao_acessam(client, atendente_user, caixa_user, token_para):
    for user in (atendente_user, caixa_user):
        h = _bearer(token_para(user))
        assert client.get("/entregador/entregas", headers=h).status_code == 403


def test_concluir_a_propria_entrega(
    client, entregador_user, pedido_em, status_entregue, token_para
):
    pedido = pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=entregador_user.id)
    h = _bearer(token_para(entregador_user))

    r = client.post(f"/entregador/entregas/{pedido.id}/entregue", headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "ENTREGUE"

    assert client.get("/entregador/entregas", headers=h).json() == []
    concluidas = client.get("/entregador/entregas?aba=concluidas", headers=h).json()
    assert [e["id"] for e in concluidas] == [str(pedido.id)]


def test_nao_conclui_entrega_de_outro_entregador(
    client, db, restaurante, entregador_user, pedido_em, status_entregue, token_para
):
    outro = _novo_entregador(db, restaurante)
    alheio = pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=outro.id)
    sem_dono = pedido_em("SAIU_PARA_ENTREGA", MOMENTO, driver_id=None)
    h = _bearer(token_para(entregador_user))

    for pedido in (alheio, sem_dono):
        r = client.post(f"/entregador/entregas/{pedido.id}/entregue", headers=h)
        assert r.status_code == 404

    db.refresh(alheio)
    assert alheio.status.code == "SAIU_PARA_ENTREGA"


def test_nao_conclui_pedido_que_ainda_nao_saiu(
    client, entregador_user, pedido_em, status_entregue, token_para
):
    pedido = pedido_em("PRONTO", MOMENTO, driver_id=entregador_user.id)
    r = client.post(
        f"/entregador/entregas/{pedido.id}/entregue",
        headers=_bearer(token_para(entregador_user)),
    )
    assert r.status_code in (400, 409, 422)


def test_entregador_sem_sessao(client):
    assert client.get("/entregador/entregas").status_code == 401