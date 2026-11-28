def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _patch(client, headers, membro, **corpo):
    return client.patch(f"/admin/equipe/{membro.id}", json=corpo, headers=headers)


def test_lista_ordena_por_papel_e_deixa_inativos_por_ultimo(
    client, admin_headers, admin_user, atendente_user, caixa_user, entregador_user,
    inactive_admin_user,
):
    r = client.get("/admin/equipe", headers=admin_headers)
    assert r.status_code == 200
    dados = r.json()
    assert [m["login"] for m in dados] == [
        admin_user.login,
        atendente_user.login,
        caixa_user.login,
        entregador_user.login,
        inactive_admin_user.login,
    ]
    assert dados[-1]["is_active"] is False
    assert "password_hash" not in dados[0]
    assert "senha_hash" not in dados[0]


def test_so_admin_ve_e_edita_a_equipe(client, atendente_user, caixa_user, token_para):
    for user in (atendente_user, caixa_user):
        h = _bearer(token_para(user))
        assert client.get("/admin/equipe", headers=h).status_code == 403
        assert client.get("/admin/equipe/papeis", headers=h).status_code == 403
        assert _patch(client, h, user, name="Outro Nome").status_code == 403


def test_lista_nao_mistura_restaurantes(client, outro_admin_headers, outro_admin_user, atendente_user):
    dados = client.get("/admin/equipe", headers=outro_admin_headers).json()
    assert [m["login"] for m in dados] == [outro_admin_user.login]


def test_editar_nome_e_contato(client, admin_headers, atendente_user):
    r = _patch(client, admin_headers, atendente_user, name="  Ana Maria  ", contact="(83) 90000-0000")
    assert r.status_code == 200
    assert r.json()["name"] == "Ana Maria"
    assert r.json()["contact"] == "(83) 90000-0000"

    r = _patch(client, admin_headers, atendente_user, contact=None)
    assert r.status_code == 200
    assert r.json()["contact"] is None
    assert r.json()["name"] == "Ana Maria"


def test_nome_curto_demais(client, admin_headers, atendente_user):
    assert _patch(client, admin_headers, atendente_user, name=" a ").status_code == 422


def test_papel_invalido(client, admin_headers, atendente_user):
    assert _patch(client, admin_headers, atendente_user, role="dono").status_code == 422


def test_mudar_papel_derruba_a_sessao_antiga(client, admin_headers, atendente_user, token_para):
    antigo = _bearer(token_para(atendente_user))
    assert client.get("/auth/me", headers=antigo).status_code == 200

    r = _patch(client, admin_headers, atendente_user, role="caixa")
    assert r.status_code == 200
    assert r.json()["role"] == "caixa"
    assert client.get("/auth/me", headers=antigo).status_code == 401

    login = client.post(
        "/auth/login/admin", json={"login": atendente_user.login, "password": "senha123"}
    )
    assert login.status_code == 200
    me = client.get("/auth/me", headers=_bearer(login.json()["access_token"])).json()
    assert me["role"] == "caixa"
    assert "caixa.operar" in me["permissions"]


def test_editar_so_o_nome_nao_derruba_a_sessao(client, admin_headers, atendente_user, token_para):
    antigo = _bearer(token_para(atendente_user))
    assert _patch(client, admin_headers, atendente_user, name="Ana Souza").status_code == 200
    assert client.get("/auth/me", headers=antigo).status_code == 200


def test_desativar_bloqueia_e_reativar_devolve_o_acesso(
    client, admin_headers, entregador_user, token_para
):
    antigo = _bearer(token_para(entregador_user))

    r = _patch(client, admin_headers, entregador_user, is_active=False)
    assert r.status_code == 200
    assert r.json()["is_active"] is False
    assert client.get("/auth/me", headers=antigo).status_code == 401

    bloqueado = client.post(
        "/auth/login/admin", json={"login": entregador_user.login, "password": "senha123"}
    )
    assert bloqueado.status_code == 403

    assert _patch(client, admin_headers, entregador_user, is_active=True).status_code == 200
    liberado = client.post(
        "/auth/login/admin", json={"login": entregador_user.login, "password": "senha123"}
    )
    assert liberado.status_code == 200


def test_unico_admin_nao_pode_ser_rebaixado_nem_desativado(client, admin_headers, admin_user):
    r = _patch(client, admin_headers, admin_user, role="atendente")
    assert r.status_code == 409
    assert "única pessoa administradora" in r.json()["detail"]
    assert _patch(client, admin_headers, admin_user, is_active=False).status_code == 409


def test_admin_inativo_nao_conta_como_administrador(
    client, admin_headers, admin_user, inactive_admin_with_admin_role
):
    assert _patch(client, admin_headers, admin_user, role="caixa").status_code == 409


def test_com_dois_admins_um_pode_ser_rebaixado(client, admin_headers, admin_user, atendente_user):
    assert _patch(client, admin_headers, atendente_user, role="admin").status_code == 200
    assert _patch(client, admin_headers, admin_user, role="atendente").status_code == 200


def test_admin_nao_desativa_a_si_mesmo(client, admin_headers, admin_user, atendente_user):
    assert _patch(client, admin_headers, atendente_user, role="admin").status_code == 200
    r = _patch(client, admin_headers, admin_user, is_active=False)
    assert r.status_code == 409
    assert "próprio acesso" in r.json()["detail"]


def test_nao_edita_pessoa_de_outro_restaurante(client, outro_admin_headers, atendente_user):
    r = _patch(client, outro_admin_headers, atendente_user, name="Invasor")
    assert r.status_code == 404


def test_papeis_vem_do_backend(client, admin_headers):
    r = client.get("/admin/equipe/papeis", headers=admin_headers)
    assert r.status_code == 200
    por_papel = {p["role"]: p for p in r.json()}
    assert list(por_papel) == ["admin", "atendente", "caixa", "entregador"]
    assert por_papel["entregador"]["permissions"] == ["entrega.propria"]
    assert "equipe.gerenciar" in por_papel["admin"]["permissions"]
    assert "equipe.gerenciar" not in por_papel["atendente"]["permissions"]


def test_convite_sem_login_gera_um_a_partir_do_nome(client, admin_headers):
    corpo = {"name": "José da Silva", "role": "entregador", "contact": "(83) 98888-1111"}
    r = client.post("/admin/equipe/convites", json=corpo, headers=admin_headers)
    assert r.status_code == 201
    assert r.json()["login"] == "jose.silva"
    assert r.json()["contact"] == "(83) 98888-1111"
    token = r.json()["token"]

    r2 = client.post("/admin/equipe/convites", json=corpo, headers=admin_headers)
    assert r2.status_code == 201
    assert r2.json()["login"] == "jose.silva2"

    aceite = client.post(f"/auth/convite/{token}/aceitar", json={"password": "senhaforte1"})
    assert aceite.status_code == 201

    membros = client.get("/admin/equipe", headers=admin_headers).json()
    novo = next(m for m in membros if m["login"] == "jose.silva")
    assert novo["role"] == "entregador"
    assert novo["contact"] == "(83) 98888-1111"
    assert novo["is_active"] is True