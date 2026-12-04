from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

RAIZ = Path(__file__).resolve().parents[2]


def _config() -> Config:
    return Config(str(RAIZ / "alembic.ini"))


def test_migrations_tem_uma_unica_cabeca():
    cabecas = ScriptDirectory.from_config(_config()).get_heads()
    assert len(cabecas) == 1, f"Migrations divergentes: {cabecas}"


def test_modelos_e_migrations_estao_sincronizados():
    command.check(_config())