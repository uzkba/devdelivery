import contextlib
import importlib.util
from pathlib import Path

import pytest

from app.core.seguranca import verify_password
from app.model.models import PasswordReset
from app.services.redefinicao_service import (
    RedefinicaoOperadorError,
    redefinir_senha_do_operador,
)


def _carregar_script():
    caminho = Path(__file__).resolve().parents[1] / "scripts" / "redefinir_senha_admin.py"
    spec = importlib.util.spec_from_file_location("redefinir_senha_admin", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture()
def script(db, monkeypatch):
    modulo = _carregar_script()
    monkeypatch.setattr(modulo, "SessionLocal", lambda: contextlib.nullcontext(db))
    return modulo


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# --- service ---------------------------------------------------------------
def test_troca_a_senha_e_derruba_a_sessao_antiga(client, db, admin_user, token_para):
    antigo = _bearer(token_para(admin_user))
    assert client.get("/auth/me", headers=antigo).status_code == 200
    versao = admin_user.token_version

    redefinir_senha_do_operador(db, admin_user.login, "senhanova1")

    db.refresh(admin_user)
    assert admin_user.token_version == versao + 1
    assert verify_password("senhanova1", admin_user.password_hash)
    assert client.get("/auth/me", headers=antigo).status_code == 401

    r = client.post(
        "/auth/login/admin", json={"login": admin_user.login, "password": "senhanova1"}
    )
    assert r.status_code == 200


def test_login_ignora_maiusculas_e_espacos(db, admin_user):
    usuario = redefinir_senha_do_operador(db, f"  {admin_user.login.upper()} ", "senhanova1")
    assert usuario.id == admin_user.id


def test_revoga_links_pendentes(client, db, admin_headers, atendente_user):
    token = client.post(
        f"/admin/equipe/{atendente_user.id}/redefinir-senha", headers=admin_headers
    ).json()["token"]

    redefinir_senha_do_operador(db, atendente_user.login, "senhanova1")

    assert client.get(f"/auth/redefinir-senha/{token}").status_code == 410
    assert db.query(PasswordReset).filter(PasswordReset.revoked_at.is_(None)).count() == 0


def test_login_inexistente(db):
    with pytest.raises(RedefinicaoOperadorError, match="Nenhuma pessoa"):
        redefinir_senha_do_operador(db, "nao.existe", "senhanova1")


def test_conta_desativada_nao_e_alterada(db, inactive_admin_user):
    hash_antes = inactive_admin_user.password_hash
    with pytest.raises(RedefinicaoOperadorError, match="desativada"):
        redefinir_senha_do_operador(db, inactive_admin_user.login, "senhanova1")
    db.refresh(inactive_admin_user)
    assert inactive_admin_user.password_hash == hash_antes
    assert inactive_admin_user.token_version == 0


def test_senha_fraca_nao_altera_nada(db, admin_user):
    hash_antes = admin_user.password_hash
    versao = admin_user.token_version
    with pytest.raises(RedefinicaoOperadorError, match="ao menos"):
        redefinir_senha_do_operador(db, admin_user.login, "curta")
    db.refresh(admin_user)
    assert admin_user.password_hash == hash_antes
    assert admin_user.token_version == versao


# --- script ----------------------------------------------------------------
def test_script_com_senha_gerada(script, db, admin_user, capsys):
    codigo = script.main(["--login", admin_user.login, "--gerar-senha"])
    saida = capsys.readouterr().out
    assert codigo == 0

    senha = next(
        linha.split("Senha:")[1].split()[0] for linha in saida.splitlines() if "Senha:" in linha
    )
    db.refresh(admin_user)
    assert verify_password(senha, admin_user.password_hash)


def test_script_com_senha_digitada(script, db, admin_user, monkeypatch, capsys):
    monkeypatch.setattr(script.getpass, "getpass", lambda prompt="": "senhanova1")
    assert script.main(["--login", admin_user.login]) == 0

    saida = capsys.readouterr().out
    assert "senhanova1" not in saida
    db.refresh(admin_user)
    assert verify_password("senhanova1", admin_user.password_hash)


def test_script_senhas_diferentes_nao_altera(script, db, admin_user, monkeypatch, capsys):
    respostas = iter(["senhanova1", "outrasenha1"])
    monkeypatch.setattr(script.getpass, "getpass", lambda prompt="": next(respostas))
    assert script.main(["--login", admin_user.login]) == 1

    assert "não conferem" in capsys.readouterr().err
    db.refresh(admin_user)
    assert verify_password("senha123", admin_user.password_hash)


def test_script_login_inexistente(script, capsys):
    assert script.main(["--login", "nao.existe", "--gerar-senha"]) == 1
    assert "Nenhuma pessoa" in capsys.readouterr().err