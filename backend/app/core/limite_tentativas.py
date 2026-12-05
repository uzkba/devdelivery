import math
import re
import time
from collections import deque
from dataclasses import dataclass

from starlette.responses import JSONResponse


@dataclass(frozen=True)
class Regra:
    balde: str
    metodos: frozenset
    padrao: str
    maximo: int
    janela: int

    def casa(self, metodo: str, caminho: str) -> bool:
        return metodo in self.metodos and re.fullmatch(self.padrao, caminho) is not None


REGRAS = (
    Regra(
        "login",
        frozenset({"POST"}),
        r"/(auth/login/admin|auth/token/admin|clientes/login)",
        10,
        300,
    ),
    Regra(
        "conta",
        frozenset({"GET", "POST"}),
        r"/(clientes/registrar|auth/convite/[^/]+(/aceitar)?|auth/redefinir-senha/[^/]+)",
        10,
        900,
    ),
)


class LimitadorDeTentativas:
    def __init__(self, relogio=time.monotonic):
        self._relogio = relogio
        self._eventos: dict[str, deque] = {}
        self._maior_janela = 0
        self._chamadas = 0

    def tentar(self, chave: str, maximo: int, janela: int) -> tuple[bool, int]:
        agora = self._relogio()
        self._maior_janela = max(self._maior_janela, janela)
        eventos = self._eventos.setdefault(chave, deque())
        while eventos and agora - eventos[0] >= janela:
            eventos.popleft()

        if len(eventos) >= maximo:
            return False, max(1, math.ceil(janela - (agora - eventos[0])))

        eventos.append(agora)
        self._chamadas += 1
        if self._chamadas % 500 == 0:
            self._limpar(agora)
        return True, 0

    def _limpar(self, agora: float) -> None:
        for chave in [
            c for c, ev in self._eventos.items()
            if not ev or agora - ev[-1] >= self._maior_janela
        ]:
            del self._eventos[chave]


class LimiteDeTentativasMiddleware:
    def __init__(self, app, *, regras=REGRAS, limitador=None, confiar_x_real_ip=False, ativo=True):
        self.app = app
        self.regras = regras
        self.limitador = limitador or LimitadorDeTentativas()
        self.confiar_x_real_ip = confiar_x_real_ip
        self.ativo = ativo

    def _ip(self, scope) -> str:
        if self.confiar_x_real_ip:
            for nome, valor in scope["headers"]:
                if nome == b"x-real-ip":
                    ip = valor.decode("latin-1").strip()
                    if ip:
                        return ip
        cliente = scope.get("client")
        return cliente[0] if cliente else "desconhecido"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not self.ativo:
            await self.app(scope, receive, send)
            return

        metodo = scope["method"]
        caminho = scope["path"].rstrip("/") or "/"
        regra = next((r for r in self.regras if r.casa(metodo, caminho)), None)

        if regra is not None:
            liberado, espera = self.limitador.tentar(
                f"{regra.balde}:{self._ip(scope)}", regra.maximo, regra.janela
            )
            if not liberado:
                resposta = JSONResponse(
                    {"detail": "Muitas tentativas. Aguarde alguns minutos e tente de novo."},
                    status_code=429,
                    headers={"Retry-After": str(espera)},
                )
                await resposta(scope, receive, send)
                return

        await self.app(scope, receive, send)