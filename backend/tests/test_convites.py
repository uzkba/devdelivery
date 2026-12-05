import hashlib
from datetime import datetime, timedelta, timezone

from app.model.models import UserInvite


def _criar(client, headers, **extra):
    corpo = {"name": "Nova Pessoa", "login": "nova.pessoa", "role": "atendente", **extra}
    return client.post("/admin/equipe/convites", json=corpo, headers=headers)


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_admin_cria_convite_e_so_o_hash_fica_salvo(client, db, admin_headers):
    r = _criar(client, admin_headers)
    assert r.status_code == 201
    dados = r.json()
    assert dados["status"] == "pendente"
    assert dados["path"] == f"/convite/{dados['token']}"

    convite = db.query(UserInvite).one()
    assert convite.token_hash == hashlib.sha256(dados["token"].encode()).hexdigest()
    assert dados["token"] != convite.token_hash


def test_lista_de_convites_nao_expoe_o_token(client, admin_headers):
    _criar(client, admin_headers)
    r = client.get("/admin/equipe/convites", headers=admin_headers)
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert "token" not in r.json()[0]


def test_so_quem_gerencia_equipe_convida(client, atendente_user, caixa_user, token_para):
    for user in (atendente_user, caixa_user):
        r = _criar(client, _bearer(token_para(user)))
        assert r.status_code == 403


def test_nao_convida_admin(client, admin_headers):
    r = _criar(client, admin_headers, role="admin")
    assert r.status_code == 422


def test_login_em_uso_ignora_maiusculas(client, admin_headers, admin_user):
    r = _criar(client, admin_headers, login=admin_user.login.upper())
    assert r.status_code == 409


def test_login_invalido(client, admin_headers):
    r = _criar(client, admin_headers, login="a b")
    assert r.status_code == 422


def test_convite_pendente_duplicado(client, admin_headers):
    assert _criar(client, admin_headers).status_code == 201
    assert _criar(client, admin_headers, login="NOVA.PESSOA").status_code == 409


def test_fluxo_completo_o_caixa_entra_so_com_o_que_o_papel_permite(client, admin_headers):
    token = _criar(client, admin_headers, name="Caio Caixa", login="caio.caixa", role="caixa").json()["token"]

    consulta = client.get(f"/auth/convite/{token}")
    assert consulta.status_code == 200
    assert consulta.json()["login"] == "caio.caixa"
    assert consulta.json()["role"] == "caixa"

    aceite = client.post(f"/auth/convite/{token}/aceitar", json={"password": "senhaforte1"})
    assert aceite.status_code == 201
    h = _bearer(aceite.json()["access_token"])

    me = client.get("/auth/me", headers=h).json()
    assert me["role"] == "caixa"
    assert "caixa.operar" in me["permissions"]
    assert "equipe.gerenciar" not in me["permissions"]

    assert client.get("/pedidos", headers=h).status_code == 200
    assert client.get("/pedidos/entregadores", headers=h).status_code == 403
    assert client.get("/admin/equipe/convites", headers=h).status_code == 403

    login = client.post(
        "/auth/login/admin", json={"login": "Caio.Caixa", "password": "senhaforte1"}
    )
    assert login.status_code == 200


def test_convite_so_vale_uma_vez(client, admin_headers):
    token = _criar(client, admin_headers).json()["token"]
    assert client.post(f"/auth/convite/{token}/aceitar", json={"password": "senhaforte1"}).status_code == 201
    r = client.post(f"/auth/convite/{token}/aceitar", json={"password": "outrasenha1"})
    assert r.status_code == 410
    assert client.get(f"/auth/convite/{token}").status_code == 410


def test_senha_fraca_nao_consome_o_convite(client, admin_headers):
    token = _criar(client, admin_headers).json()["token"]
    r = client.post(f"/auth/convite/{token}/aceitar", json={"password": "curta"})
    assert r.status_code == 422
    assert client.get(f"/auth/convite/{token}").status_code == 200


def test_token_desconhecido(client):
    assert client.get("/auth/convite/nao-existe").status_code == 404
    r = client.post("/auth/convite/nao-existe/aceitar", json={"password": "senhaforte1"})
    assert r.status_code == 404


def test_convite_expirado(client, db, admin_headers):
    token = _criar(client, admin_headers).json()["token"]
    convite = db.query(UserInvite).one()
    convite.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db.flush()

    assert client.get(f"/auth/convite/{token}").status_code == 410
    r = client.post(f"/auth/convite/{token}/aceitar", json={"password": "senhaforte1"})
    assert r.status_code == 410

    listados = client.get("/admin/equipe/convites", headers=admin_headers).json()
    assert listados[0]["status"] == "expirado"


def test_revogar_convite(client, admin_headers):
    criado = _criar(client, admin_headers).json()
    assert client.delete(f"/admin/equipe/convites/{criado['id']}", headers=admin_headers).status_code == 204
    assert client.get(f"/auth/convite/{criado['token']}").status_code == 410
    assert client.get("/admin/equipe/convites", headers=admin_headers).json() == []


def test_reenviar_invalida_o_link_antigo(client, admin_headers):
    criado = _criar(client, admin_headers).json()
    r = client.post(f"/admin/equipe/convites/{criado['id']}/reenviar", headers=admin_headers)
    assert r.status_code == 200
    novo = r.json()["token"]

    assert novo != criado["token"]
    assert client.get(f"/auth/convite/{criado['token']}").status_code == 404
    assert client.get(f"/auth/convite/{novo}").status_code == 200


def test_nao_mexe_em_convite_de_outro_restaurante(client, admin_headers, outro_admin_headers):
    criado = _criar(client, admin_headers).json()
    assert client.post(
        f"/admin/equipe/convites/{criado['id']}/reenviar", headers=outro_admin_headers
    ).status_code == 404
    assert client.delete(
        f"/admin/equipe/convites/{criado['id']}", headers=outro_admin_headers
    ).status_code == 404
    assert client.get("/admin/equipe/convites", headers=outro_admin_headers).json() == []