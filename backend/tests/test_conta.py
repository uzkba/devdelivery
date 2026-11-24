from app.core.websockets import manager


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _login(client, login: str, senha: str):
    return client.post("/auth/login/admin", json={"login": login, "password": senha})


def test_me_devolve_o_contato(client, admin_headers):
    assert "contact" in client.get("/auth/me", headers=admin_headers).json()


def test_editar_nome_e_contato(client, admin_headers):
    r = client.patch(
        "/auth/me",
        json={"name": "  Maria Souza  ", "contact": "maria@exemplo.com"},
        headers=admin_headers,
    )
    assert r.status_code == 200
    assert r.json()["name"] == "Maria Souza"
    assert r.json()["contact"] == "maria@exemplo.com"
    assert "equipe.gerenciar" in r.json()["permissions"]

    r = client.patch("/auth/me", json={"contact": None}, headers=admin_headers)
    assert r.json()["contact"] is None
    assert r.json()["name"] == "Maria Souza"


def test_nome_curto_demais(client, admin_headers):
    r = client.patch("/auth/me", json={"name": " a "}, headers=admin_headers)
    assert r.status_code == 422


def test_editar_perfil_nao_derruba_a_sessao(client, admin_user, token_para):
    h = _bearer(token_para(admin_user))
    assert client.patch("/auth/me", json={"name": "Maria Nova"}, headers=h).status_code == 200
    assert client.get("/auth/me", headers=h).status_code == 200


def test_perfil_exige_login(client):
    assert client.patch("/auth/me", json={"name": "Fulano"}).status_code == 401
    r = client.post(
        "/auth/me/senha", json={"current_password": "a", "new_password": "bbbbbbbb"}
    )
    assert r.status_code == 401


def test_trocar_senha_derruba_as_outras_sessoes_e_mantem_esta(client, admin_user, token_para):
    antigo = _bearer(token_para(admin_user))

    r = client.post(
        "/auth/me/senha",
        json={"current_password": "senha123", "new_password": "outrasenha9"},
        headers=antigo,
    )
    assert r.status_code == 200
    novo = _bearer(r.json()["access_token"])

    assert client.get("/auth/me", headers=novo).status_code == 200
    assert client.get("/auth/me", headers=antigo).status_code == 401
    assert _login(client, admin_user.login, "senha123").status_code == 401
    assert _login(client, admin_user.login, "outrasenha9").status_code == 200


def test_qualquer_papel_troca_a_propria_senha(client, caixa_user, token_para):
    h = _bearer(token_para(caixa_user))
    r = client.post(
        "/auth/me/senha",
        json={"current_password": "senha123", "new_password": "outrasenha9"},
        headers=h,
    )
    assert r.status_code == 200
    assert _login(client, caixa_user.login, "outrasenha9").status_code == 200


def test_senha_atual_errada_nao_muda_nada(client, admin_user, token_para):
    h = _bearer(token_para(admin_user))
    r = client.post(
        "/auth/me/senha",
        json={"current_password": "errada123", "new_password": "outrasenha9"},
        headers=h,
    )
    assert r.status_code == 400
    assert client.get("/auth/me", headers=h).status_code == 200
    assert _login(client, admin_user.login, "senha123").status_code == 200


def test_nova_senha_invalida(client, admin_user, token_para):
    h = _bearer(token_para(admin_user))
    curta = client.post(
        "/auth/me/senha",
        json={"current_password": "senha123", "new_password": "curta"},
        headers=h,
    )
    assert curta.status_code == 422
    igual = client.post(
        "/auth/me/senha",
        json={"current_password": "senha123", "new_password": "senha123"},
        headers=h,
    )
    assert igual.status_code == 422
    assert client.get("/auth/me", headers=h).status_code == 200


def test_trocar_senha_pede_para_fechar_os_sockets(client, admin_user, token_para, monkeypatch):
    chamadas = []

    async def falso(user_id, code=1008):
        chamadas.append(user_id)

    monkeypatch.setattr(manager, "desconectar_usuario", falso)

    h = _bearer(token_para(admin_user))
    r = client.post(
        "/auth/me/senha",
        json={"current_password": "senha123", "new_password": "outrasenha9"},
        headers=h,
    )
    assert r.status_code == 200
    assert chamadas == [admin_user.id]