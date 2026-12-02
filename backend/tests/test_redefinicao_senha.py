import hashlib
from datetime import datetime, timedelta, timezone

import pytest

from app.core.seguranca import hash_password, verify_password
from app.core.websockets import manager
from app.model.models import AdminUser, PasswordReset


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _gerar(client, headers, membro_id):
    return client.post(f"/admin/equipe/{membro_id}/redefinir-senha", headers=headers)


def _concluir(client, token, senha="senhanova1"):
    return client.post(f"/auth/redefinir-senha/{token}", json={"password": senha})


@pytest.fixture()
def segundo_admin(db, restaurante):
    user = AdminUser(
        restaurant_id=restaurante.id,
        name="Rita Admin",
        login="rita.admin",
        password_hash=hash_password("senha123"),
        role="admin",
        is_active=True,
    )
    db.add(user)
    db.flush()
    db.refresh(user)
    return user


def test_admin_gera_link_e_so_o_hash_fica_salvo(client, db, admin_headers, atendente_user):
    r = _gerar(client, admin_headers, atendente_user.id)
    assert r.status_code == 201
    dados = r.json()
    assert dados["member_id"] == str(atendente_user.id)
    assert dados["login"] == atendente_user.login
    assert dados["path"] == f"/redefinir-senha/{dados['token']}"

    registro = db.query(PasswordReset).one()
    assert registro.token_hash == hashlib.sha256(dados["token"].encode()).hexdigest()
    assert dados["token"] != registro.token_hash

    expira = datetime.fromisoformat(dados["expires_at"])
    restante = expira - datetime.now(timezone.utc)
    assert timedelta(hours=23) < restante <= timedelta(hours=24)


def test_so_quem_gerencia_equipe_gera_link(client, atendente_user, caixa_user, token_para):
    for user in (atendente_user, caixa_user):
        r = _gerar(client, _bearer(token_para(user)), atendente_user.id)
        assert r.status_code == 403


def test_pessoa_de_outro_restaurante_da_404(
    client, outro_admin_headers, atendente_user
):
    assert _gerar(client, outro_admin_headers, atendente_user.id).status_code == 404


def test_pessoa_inativa_da_409(client, admin_headers, inactive_admin_user):
    r = _gerar(client, admin_headers, inactive_admin_user.id)
    assert r.status_code == 409
    assert "Reative" in r.json()["detail"]


def test_admin_nao_gera_link_para_si_mesmo(client, admin_headers, admin_user):
    r = _gerar(client, admin_headers, admin_user.id)
    assert r.status_code == 409


def test_admin_pode_gerar_link_para_outro_admin(client, admin_headers, segundo_admin):
    assert _gerar(client, admin_headers, segundo_admin.id).status_code == 201


def test_fluxo_completo_sem_login_automatico(
    client, db, restaurante, admin_headers, atendente_user, token_para
):
    antigo = _bearer(token_para(atendente_user))
    assert client.get("/auth/me", headers=antigo).status_code == 200
    versao = atendente_user.token_version

    token = _gerar(client, admin_headers, atendente_user.id).json()["token"]

    consulta = client.get(f"/auth/redefinir-senha/{token}")
    assert consulta.status_code == 200
    assert consulta.json()["login"] == atendente_user.login
    assert consulta.json()["restaurant_name"] == restaurante.trade_name

    r = _concluir(client, token)
    assert r.status_code == 200
    assert "access_token" not in r.json()
    assert r.json()["login"] == atendente_user.login

    assert client.get("/auth/me", headers=antigo).status_code == 401
    db.refresh(atendente_user)
    assert atendente_user.token_version == versao + 1

    velha = client.post(
        "/auth/login/admin",
        json={"login": atendente_user.login, "password": "senha123"},
    )
    assert velha.status_code == 401
    nova = client.post(
        "/auth/login/admin",
        json={"login": atendente_user.login, "password": "senhanova1"},
    )
    assert nova.status_code == 200


def test_link_so_vale_uma_vez(client, admin_headers, atendente_user):
    token = _gerar(client, admin_headers, atendente_user.id).json()["token"]
    assert _concluir(client, token).status_code == 200
    assert _concluir(client, token, "outrasenha1").status_code == 410
    assert client.get(f"/auth/redefinir-senha/{token}").status_code == 410


def test_senha_fraca_nao_consome_o_link(client, db, admin_headers, atendente_user):
    token = _gerar(client, admin_headers, atendente_user.id).json()["token"]
    r = _concluir(client, token, "curta")
    assert r.status_code == 422

    db.refresh(atendente_user)
    assert verify_password("senha123", atendente_user.password_hash)
    assert client.get(f"/auth/redefinir-senha/{token}").status_code == 200
    assert _concluir(client, token).status_code == 200


def test_token_desconhecido_da_404(client):
    assert client.get("/auth/redefinir-senha/nao-existe").status_code == 404
    assert _concluir(client, "nao-existe").status_code == 404


def test_link_expirado_da_410(client, db, admin_headers, atendente_user):
    token = _gerar(client, admin_headers, atendente_user.id).json()["token"]
    registro = db.query(PasswordReset).one()
    registro.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db.flush()

    assert client.get(f"/auth/redefinir-senha/{token}").status_code == 410
    assert _concluir(client, token).status_code == 410


def test_link_novo_invalida_o_anterior(client, db, admin_headers, atendente_user):
    antigo = _gerar(client, admin_headers, atendente_user.id).json()["token"]
    novo = _gerar(client, admin_headers, atendente_user.id).json()["token"]
    assert novo != antigo

    assert client.get(f"/auth/redefinir-senha/{antigo}").status_code == 410
    assert _concluir(client, antigo).status_code == 410
    assert client.get(f"/auth/redefinir-senha/{novo}").status_code == 200

    pendentes = (
        db.query(PasswordReset)
        .filter(PasswordReset.used_at.is_(None), PasswordReset.revoked_at.is_(None))
        .count()
    )
    assert pendentes == 1


def test_pessoa_desativada_depois_de_gerar_o_link_da_409(
    client, db, admin_headers, atendente_user
):
    token = _gerar(client, admin_headers, atendente_user.id).json()["token"]
    atendente_user.is_active = False
    db.flush()

    assert client.get(f"/auth/redefinir-senha/{token}").status_code == 409
    assert _concluir(client, token).status_code == 409
    db.refresh(atendente_user)
    assert verify_password("senha123", atendente_user.password_hash)


def test_trocar_a_propria_senha_revoga_links_pendentes(
    client, admin_headers, atendente_user, token_para
):
    token = _gerar(client, admin_headers, atendente_user.id).json()["token"]

    r = client.post(
        "/auth/me/senha",
        json={"current_password": "senha123", "new_password": "outrasenha1"},
        headers=_bearer(token_para(atendente_user)),
    )
    assert r.status_code == 200
    assert client.get(f"/auth/redefinir-senha/{token}").status_code == 410


def test_concluir_fecha_os_sockets_da_pessoa(
    client, admin_headers, atendente_user, monkeypatch
):
    fechados = []

    async def falso(user_id, code=1008):
        fechados.append(user_id)

    monkeypatch.setattr(manager, "desconectar_usuario", falso)

    token = _gerar(client, admin_headers, atendente_user.id).json()["token"]
    assert _concluir(client, token).status_code == 200
    assert fechados == [atendente_user.id]