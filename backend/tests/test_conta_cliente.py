import asyncio
import uuid
from types import SimpleNamespace

from app.core.seguranca import hash_password
from app.core.websockets import ConnectionManager, manager
from app.model.models import Client


def _headers(token_para_cliente, cliente) -> dict:
    return {"Authorization": f"Bearer {token_para_cliente(cliente)}"}


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _login(client, telefone: str, senha: str):
    return client.post("/clientes/login", json={"phone": telefone, "password": senha})


def test_meu_cadastro(client, cliente, token_para_cliente):
    r = client.get("/clientes/me", headers=_headers(token_para_cliente, cliente))
    assert r.status_code == 200
    assert r.json()["phone"] == cliente.phone
    assert r.json()["name"] == cliente.name
    assert "senha_hash" not in r.json()
    assert "hashed_password" not in r.json()


def test_so_cliente_acessa(client, admin_headers):
    assert client.get("/clientes/me", headers=admin_headers).status_code == 401
    assert client.patch("/clientes/me", json={"name": "X"}, headers=admin_headers).status_code == 401
    assert client.get("/clientes/me").status_code == 401


def test_trocar_so_o_nome_nao_pede_senha_nem_derruba_a_sessao(
    client, cliente, token_para_cliente
):
    h = _headers(token_para_cliente, cliente)
    r = client.patch("/clientes/me", json={"name": "  José Silva  "}, headers=h)
    assert r.status_code == 200
    assert r.json()["name"] == "José Silva"
    assert r.json()["phone"] == cliente.phone
    assert client.get("/clientes/me", headers=h).status_code == 200


def test_nome_em_branco(client, cliente, token_para_cliente):
    r = client.patch(
        "/clientes/me", json={"name": "   "}, headers=_headers(token_para_cliente, cliente)
    )
    assert r.status_code == 422


def test_telefone_curto_demais(client, cliente, token_para_cliente):
    r = client.patch(
        "/clientes/me", json={"phone": "123"}, headers=_headers(token_para_cliente, cliente)
    )
    assert r.status_code == 422


def test_trocar_telefone_exige_a_senha_atual(client, cliente, token_para_cliente):
    h = _headers(token_para_cliente, cliente)
    antigo = cliente.phone

    sem_senha = client.patch(
        "/clientes/me", json={"name": "Novo Nome", "phone": "11977770000"}, headers=h
    )
    assert sem_senha.status_code == 400

    errada = client.patch(
        "/clientes/me",
        json={"name": "Novo Nome", "phone": "11977770000", "current_password": "errada123"},
        headers=h,
    )
    assert errada.status_code == 400

    atual = client.get("/clientes/me", headers=h).json()
    assert atual["phone"] == antigo
    assert atual["name"] != "Novo Nome"


def test_trocar_telefone_com_a_senha_certa(client, cliente, token_para_cliente):
    h = _headers(token_para_cliente, cliente)
    antigo = cliente.phone

    r = client.patch(
        "/clientes/me",
        json={"phone": " 11977770000 ", "current_password": "senha123"},
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["phone"] == "11977770000"

    assert _login(client, "11977770000", "senha123").status_code == 200
    assert _login(client, antigo, "senha123").status_code == 401
    assert client.get("/clientes/me", headers=h).status_code == 200


def test_telefone_de_outro_cliente(client, cliente, outro_cliente, token_para_cliente):
    r = client.patch(
        "/clientes/me",
        json={"phone": outro_cliente.phone, "current_password": "senha123"},
        headers=_headers(token_para_cliente, cliente),
    )
    assert r.status_code == 409


def test_mandar_o_mesmo_telefone_nao_pede_senha(client, cliente, token_para_cliente):
    r = client.patch(
        "/clientes/me",
        json={"phone": cliente.phone},
        headers=_headers(token_para_cliente, cliente),
    )
    assert r.status_code == 200


def test_trocar_senha_derruba_as_outras_sessoes_e_mantem_esta(
    client, cliente, token_para_cliente
):
    antigo = _headers(token_para_cliente, cliente)

    r = client.post(
        "/clientes/me/senha",
        json={"current_password": "senha123", "new_password": "outrasenha9"},
        headers=antigo,
    )
    assert r.status_code == 200
    novo = _bearer(r.json()["access_token"])

    assert client.get("/clientes/me", headers=novo).status_code == 200
    assert client.get("/clientes/me", headers=antigo).status_code == 401
    assert _login(client, cliente.phone, "senha123").status_code == 401

    login = _login(client, cliente.phone, "outrasenha9")
    assert login.status_code == 200
    assert client.get("/clientes/me", headers=_bearer(login.json()["access_token"])).status_code == 200


def test_senha_atual_errada_nao_muda_nada(client, cliente, token_para_cliente):
    h = _headers(token_para_cliente, cliente)
    r = client.post(
        "/clientes/me/senha",
        json={"current_password": "errada123", "new_password": "outrasenha9"},
        headers=h,
    )
    assert r.status_code == 400
    assert client.get("/clientes/me", headers=h).status_code == 200
    assert _login(client, cliente.phone, "senha123").status_code == 200


def test_nova_senha_invalida(client, cliente, token_para_cliente):
    h = _headers(token_para_cliente, cliente)
    curta = client.post(
        "/clientes/me/senha",
        json={"current_password": "senha123", "new_password": "curta"},
        headers=h,
    )
    assert curta.status_code == 422
    igual = client.post(
        "/clientes/me/senha",
        json={"current_password": "senha123", "new_password": "senha123"},
        headers=h,
    )
    assert igual.status_code == 422
    assert client.get("/clientes/me", headers=h).status_code == 200


def test_trocar_senha_pede_para_fechar_os_sockets(
    client, cliente, token_para_cliente, monkeypatch
):
    chamadas = []

    async def falso(client_id, code=1008):
        chamadas.append(client_id)

    monkeypatch.setattr(manager, "desconectar_cliente", falso)

    r = client.post(
        "/clientes/me/senha",
        json={"current_password": "senha123", "new_password": "outrasenha9"},
        headers=_headers(token_para_cliente, cliente),
    )
    assert r.status_code == 200
    assert chamadas == [cliente.id]


class _SocketFalso:
    def __init__(self):
        self.state = SimpleNamespace()
        self.codigo_de_fechamento = None

    async def accept(self):
        pass

    async def close(self, code: int = 1000):
        self.codigo_de_fechamento = code


def test_manager_fecha_so_os_sockets_do_cliente():
    gerente = ConnectionManager()
    alvo, outro = uuid.uuid4(), uuid.uuid4()
    a1, a2, b = _SocketFalso(), _SocketFalso(), _SocketFalso()

    async def cenario():
        await gerente.connect_client(a1, alvo)
        await gerente.connect_client(a2, alvo)
        await gerente.connect_client(b, outro)
        await gerente.desconectar_cliente(alvo)

    asyncio.run(cenario())

    assert a1.codigo_de_fechamento == 1008
    assert a2.codigo_de_fechamento == 1008
    assert b.codigo_de_fechamento is None
    assert alvo not in gerente.client_connections
    assert gerente.client_connections[outro] == [b]


def test_manager_sem_conexoes_do_cliente_nao_quebra():
    asyncio.run(ConnectionManager().desconectar_cliente(uuid.uuid4()))


def test_cadastro_ignora_espacos_nas_pontas_do_telefone(client):
    corpo = {"name": "Bia", "phone": " 11955550000 ", "password": "senha1234"}
    r = client.post("/clientes/registrar", json=corpo)
    assert r.status_code == 201
    assert r.json()["phone"] == "11955550000"

    login = client.post(
        "/clientes/login", json={"phone": " 11955550000", "password": "senha1234"}
    )
    assert login.status_code == 200


def test_cadastro_nao_duplica_telefone_com_espacos(client, cliente):
    corpo = {"name": "Outro", "phone": f" {cliente.phone} ", "password": "senha1234"}
    assert client.post("/clientes/registrar", json=corpo).status_code == 409


def test_cadastro_com_nome_em_branco(client):
    corpo = {"name": "   ", "phone": "11955551111", "password": "senha1234"}
    assert client.post("/clientes/registrar", json=corpo).status_code == 422


def test_senha_longa_antiga_ainda_permite_trocar_a_senha(client, db, token_para_cliente):
    longa = "a" * 80
    antigo = Client(name="Cliente Antigo", phone="11900001111", hashed_password=hash_password(longa))
    db.add(antigo)
    db.flush()
    db.refresh(antigo)

    r = client.post(
        "/clientes/me/senha",
        json={"current_password": longa, "new_password": "outrasenha9"},
        headers={"Authorization": f"Bearer {token_para_cliente(antigo)}"},
    )
    assert r.status_code == 200


def test_registro_recusa_senha_acima_de_72_bytes(client):
    corpo = {"name": "Bia", "phone": "11955552222", "password": "a" * 73}
    assert client.post("/clientes/registrar", json=corpo).status_code == 422