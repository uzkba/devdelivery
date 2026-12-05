from app.routers.autenticacao_route import gerar_token_admin

ROTA_PROTEGIDA = "/admin/equipe"


def _headers(user):
    return {"Authorization": f"Bearer {gerar_token_admin(user).access_token}"}


class TestAutenticacaoAdminEmRotaProtegida:
    def test_sem_token_retorna_401(self, client):
        assert client.get(ROTA_PROTEGIDA).status_code == 401

    def test_token_invalido_retorna_401(self, client):
        response = client.get(
            ROTA_PROTEGIDA,
            headers={"Authorization": "Bearer token-invalido-qualquer"},
        )
        assert response.status_code == 401

    def test_usuario_inativo_retorna_403(self, client, inactive_admin_with_admin_role):
        response = client.get(ROTA_PROTEGIDA, headers=_headers(inactive_admin_with_admin_role))
        assert response.status_code == 403

    def test_papel_sem_permissao_retorna_403(self, client, atendente_user):
        response = client.get(ROTA_PROTEGIDA, headers=_headers(atendente_user))
        assert response.status_code == 403

    def test_admin_retorna_200(self, client, admin_user):
        response = client.get(ROTA_PROTEGIDA, headers=_headers(admin_user))
        assert response.status_code == 200