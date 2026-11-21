from app.core.seguranca import create_access_token
from app.routers.autenticacao_route import gerar_token_admin

def _gerar_token(user):
    return gerar_token_admin(user).access_token


class TestTesteAdmin:
    def test_sem_token_retorna_401(self, client):
        response = client.get("/teste-admin/")
        assert response.status_code == 401

    def test_token_invalido_retorna_401(self, client):
        response = client.get(
            "/teste-admin/",
            headers={"Authorization": "Bearer token-invalido-qualquer"},
        )
        assert response.status_code == 401

    def test_role_sem_permissao_retorna_403(self, client, inactive_admin_user):
        token = _gerar_token(inactive_admin_user)
        response = client.get(
            "/teste-admin/",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 403

    def test_role_admin_retorna_200(self, client, admin_user):
        token = _gerar_token(admin_user)
        response = client.get(
            "/teste-admin/",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert "Maria Admin" in response.json()["mensagem"]
