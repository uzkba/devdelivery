import difflib
import os
import re
import uuid
from pathlib import Path

import pytest

from main import app

METODOS = ("get", "post", "put", "patch", "delete")
SEM_ACESSO = (401, 403)

PUBLICAS = {
    ("GET", "/health"),
    ("POST", "/auth/login/admin"),
    ("POST", "/auth/token/admin"),
    ("GET", "/auth/convite/{token}"),
    ("POST", "/auth/convite/{token}/aceitar"),
    ("GET", "/auth/redefinir-senha/{token}"),
    ("POST", "/auth/redefinir-senha/{token}"),
    ("POST", "/clientes/login"),
    ("POST", "/clientes/registrar"),
    ("GET", "/restaurantes/{slug}"),
    ("GET", "/restaurantes/{slug}/cardapio"),
    ("GET", "/restaurantes/{slug}/combos/{combo_id}"),
    ("GET", "/restaurantes/{slug}/marmitas/{marmita_id}"),
    ("GET", "/restaurantes/{slug}/produtos/{produto_id}"),
}


def _inventario():
    rotas = []
    for caminho, operacoes in app.openapi()["paths"].items():
        for metodo in operacoes:
            if metodo in METODOS:
                rotas.append((metodo.upper(), caminho))
    return sorted(rotas, key=lambda r: (r[1], r[0]))


ROTAS = _inventario()
PRIVADAS = [r for r in ROTAS if r not in PUBLICAS]


def _preencher(caminho):
    def trocar(m):
        nome = m.group(1)
        if nome == "data":
            return "2026-01-01"
        if nome in ("token", "slug"):
            return "valor-inexistente"
        return str(uuid.uuid4())

    return re.sub(r"\{(\w+)\}", trocar, caminho)


def _chamar(client, db, metodo, caminho, headers=None):
    try:
        return client.request(metodo, _preencher(caminho), headers=headers or {}).status_code
    except Exception:
        db.rollback()
        return 500


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def _sem_rede(storage_falso):
    yield


@pytest.fixture()
def tokens(
    admin_user, atendente_user, caixa_user, entregador_user, cliente,
    token_para, token_para_cliente,
):
    return {
        "admin": _bearer(token_para(admin_user)),
        "atendente": _bearer(token_para(atendente_user)),
        "caixa": _bearer(token_para(caixa_user)),
        "entregador": _bearer(token_para(entregador_user)),
        "cliente": _bearer(token_para_cliente(cliente)),
    }


# ---------------------------------------------------------------------------
# O inventário precisa enxergar as rotas (evita auditoria "vazia" e verde)
# ---------------------------------------------------------------------------
def test_inventario_enxerga_as_rotas():
    assert len(ROTAS) >= 100
    for sentinela in [("POST", "/pedidos"), ("GET", "/admin/equipe"), ("POST", "/clientes/login")]:
        assert sentinela in ROTAS


def test_allowlist_de_publicas_aponta_para_rotas_que_existem():
    assert sorted(PUBLICAS - set(ROTAS)) == []


# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------
def test_rotas_publicas_nao_exigem_token(client, db):
    exigem = [
        f"{m} {p}"
        for m, p in sorted(PUBLICAS)
        if _chamar(client, db, m, p) in SEM_ACESSO
    ]
    assert exigem == [], "Declaradas públicas, mas exigem token: " + "; ".join(exigem)


def test_rotas_privadas_rejeitam_requisicao_sem_token(client, db):
    vazaram = []
    for m, p in PRIVADAS:
        status = _chamar(client, db, m, p)
        if status != 401:
            vazaram.append(f"{m} {p} -> {status}")
    assert vazaram == [], "Rotas fora da allowlist que não retornam 401: " + "; ".join(vazaram)


def test_rotas_privadas_rejeitam_token_invalido(client, db):
    vazaram = []
    for m, p in PRIVADAS:
        status = _chamar(client, db, m, p, _bearer("token-invalido"))
        if status != 401:
            vazaram.append(f"{m} {p} -> {status}")
    assert vazaram == [], "Aceitaram token inválido: " + "; ".join(vazaram)


# ---------------------------------------------------------------------------
# Os dois contextos JWT nunca se misturam
# ---------------------------------------------------------------------------
def test_toda_rota_privada_pertence_a_um_unico_contexto(client, db, tokens):
    ambas, nenhuma = [], []
    for m, p in PRIVADAS:
        admin = _chamar(client, db, m, p, tokens["admin"]) not in SEM_ACESSO
        cliente = _chamar(client, db, m, p, tokens["cliente"]) not in SEM_ACESSO
        if admin and cliente:
            ambas.append(f"{m} {p}")
        if not admin and not cliente:
            nenhuma.append(f"{m} {p}")
    assert ambas == [], "Aceitam token admin E token de cliente: " + "; ".join(ambas)
    assert nenhuma == [], "Não aceitam nenhum dos dois contextos: " + "; ".join(nenhuma)


# ---------------------------------------------------------------------------
# Rotas de endereço
# ---------------------------------------------------------------------------
def test_rota_me_nao_e_capturada_pela_rota_de_staff(client, tokens):
    resp = client.get("/clientes/me/enderecos/", headers=tokens["cliente"])
    assert resp.status_code == 200


def test_clientes_sao_globais_staff_de_outro_restaurante_atende(
    client, cliente, endereco, outro_admin_headers
):
    # Decisão de produto: o cliente não pertence a um restaurante; qualquer
    # restaurante pode atendê-lo.
    resp = client.get(f"/clientes/{cliente.id}/enderecos/", headers=outro_admin_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


MATRIZ_ESPERADA = Path(__file__).with_name("matriz_acesso_esperada.txt")


def _montar_matriz(client, db, tokens):
    linhas = []
    for m, p in PRIVADAS:
        if _chamar(client, db, m, p, tokens["cliente"]) not in SEM_ACESSO:
            contexto, papeis = "cliente", "-"
        else:
            contexto = "admin"
            aceitos = [
                papel
                for papel in ("atendente", "caixa", "entregador")
                if _chamar(client, db, m, p, tokens[papel]) not in SEM_ACESSO
            ]
            papeis = ",".join(["admin", *aceitos]) if aceitos else "so admin"
        linhas.append(f"{m:<7} {p:<62} {contexto:<8} {papeis}")
    return "\n".join(linhas) + "\n"


def test_matriz_de_acesso_congelada(client, db, tokens):
    atual = _montar_matriz(client, db, tokens)
    if os.getenv("ATUALIZAR_MATRIZ") == "1":
        MATRIZ_ESPERADA.write_text(atual, encoding="utf-8")
    esperada = MATRIZ_ESPERADA.read_text(encoding="utf-8")
    diff = "\n".join(
        difflib.unified_diff(
            esperada.splitlines(), atual.splitlines(), "esperada", "atual", lineterm=""
        )
    )
    assert atual == esperada, (
        "A matriz de acesso mudou. Se a mudança foi intencional, rode com "
        "ATUALIZAR_MATRIZ=1 e revise o diff no git.\n" + diff
    )


@pytest.mark.parametrize("papel", ["atendente", "entregador"])
def test_relatorio_de_pedidos_nao_e_acessivel_a_quem_nao_ve_faturamento(client, tokens, papel):
    resp = client.get(
        "/relatorios/pedidos",
        params={"data_inicio": "2026-11-01", "data_fim": "2026-11-30"},
        headers=tokens[papel],
    )
    assert resp.status_code == 403


def test_atendente_lista_catalogo_mas_nao_altera(client, tokens):
    for rota in ["/alimentos", "/admin/marmitas", "/admin/combos"]:
        assert client.get(rota, headers=tokens["atendente"]).status_code == 200, rota

    assert client.post("/alimentos", json={}, headers=tokens["atendente"]).status_code == 403
    assert client.delete(f"/alimentos/{uuid.uuid4()}", headers=tokens["atendente"]).status_code == 403