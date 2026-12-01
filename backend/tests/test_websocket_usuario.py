import asyncio
import uuid
from types import SimpleNamespace

from app.core.websockets import ConnectionManager, manager


class _SocketFalso:
    def __init__(self):
        self.state = SimpleNamespace()
        self.codigo_de_fechamento = None

    async def accept(self):
        pass

    async def close(self, code: int = 1000):
        self.codigo_de_fechamento = code


def test_manager_fecha_so_os_sockets_da_pessoa():
    gerente = ConnectionManager()
    restaurante, alvo, outro = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    a1, a2, b = _SocketFalso(), _SocketFalso(), _SocketFalso()

    async def cenario():
        await gerente.connect(a1, restaurante, alvo)
        await gerente.connect(a2, restaurante, alvo)
        await gerente.connect(b, restaurante, outro)
        await gerente.desconectar_usuario(alvo)

    asyncio.run(cenario())

    assert a1.codigo_de_fechamento == 1008
    assert a2.codigo_de_fechamento == 1008
    assert b.codigo_de_fechamento is None
    assert gerente.active_connections[restaurante] == [b]


def test_manager_sem_conexoes_nao_quebra():
    asyncio.run(ConnectionManager().desconectar_usuario(uuid.uuid4()))


def _patch(client, headers, membro, **corpo):
    return client.patch(f"/admin/equipe/{membro.id}", json=corpo, headers=headers)


def test_desativar_e_mudar_papel_pedem_para_fechar_os_sockets(
    client, admin_headers, atendente_user, monkeypatch
):
    chamadas = []

    async def falso(user_id, code=1008):
        chamadas.append(user_id)

    monkeypatch.setattr(manager, "desconectar_usuario", falso)

    assert _patch(client, admin_headers, atendente_user, name="Ana Maria").status_code == 200
    assert chamadas == []

    assert _patch(client, admin_headers, atendente_user, role="caixa").status_code == 200
    assert _patch(client, admin_headers, atendente_user, is_active=False).status_code == 200
    assert chamadas == [atendente_user.id, atendente_user.id]