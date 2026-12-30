"""Migration do catalogo v3 aplicada sobre dados, em um banco temporario proprio."""
import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from tests.conftest import BACKEND_ROOT, DATABASE_URL

ANTERIOR = "d7e2f9b13a48"
REVISAO = "e8a4c2d71f24"


@pytest.fixture
def banco(monkeypatch):
    nome = f"devdelivery_test_mig_{uuid.uuid4().hex[:8]}"
    admin = create_engine(DATABASE_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as conexao:
        conexao.execute(text(f"CREATE DATABASE {nome} ENCODING 'UTF8' TEMPLATE template0"))
    url = make_url(DATABASE_URL).set(database=nome).render_as_string(hide_password=False)
    # o env.py le DATABASE_URL do ambiente; em modo "test" o .env.test passaria por cima
    monkeypatch.setenv("DEVDELIVERY_ENV", "development")
    monkeypatch.setenv("DATABASE_URL", url)
    engine = create_engine(url)
    config = Config(str(BACKEND_ROOT.parent / "alembic.ini"))
    command.upgrade(config, ANTERIOR)
    try:
        yield engine, config
    finally:
        engine.dispose()
        with admin.connect() as conexao:
            conexao.execute(text(f"DROP DATABASE {nome} WITH (FORCE)"))
        admin.dispose()


def _inserir(conexao, tabela: str, **valores) -> uuid.UUID:
    valores.setdefault("id", uuid.uuid4())
    colunas = ", ".join(valores)
    parametros = ", ".join(f":{c}" for c in valores)
    conexao.execute(text(f"INSERT INTO {tabela} ({colunas}) VALUES ({parametros})"), valores)
    return valores["id"]


def _restaurante(conexao):
    return _inserir(conexao, "restaurante", nome_fantasia="Teste", ativo=True, slug="teste")


def _categoria(conexao, restaurante, nome, grupo=None, ativo=True):
    return _inserir(
        conexao, "categoria_alimento", restaurante_id=restaurante, nome=nome,
        ordem_exibicao=0, tipo="venda" if grupo else "composicao", grupo=grupo, ativo=ativo,
    )


def _alimento(conexao, restaurante, nome, composicao=None, venda=None, preco=None, **extra):
    return _inserir(
        conexao, "alimento", restaurante_id=restaurante, nome=nome, ativo=True,
        categoria_composicao_id=composicao, categoria_venda_id=venda, preco_avulso=preco,
        vendavel_avulso=preco is not None, **extra,
    )


def test_separa_alimento_duplo_e_trata_categorias_inativas(banco):
    engine, config = banco
    with engine.begin() as c:
        r = _restaurante(c)
        misturas = _categoria(c, r, "Misturas")
        pratos = _categoria(c, r, "Pratos", grupo="prato")
        morta = _categoria(c, r, "Morta", ativo=False)
        usada = _categoria(c, r, "Usada", ativo=False)
        duplo = _alimento(
            c, r, "Frango", composicao=misturas, venda=pratos, preco=20,
            calorias_kcal=300, imagem_url="https://img/frango.jpg", esgotado_em="2026-12-29",
        )
        simples = _alimento(c, r, "Farofa", composicao=usada, calorias_kcal=100)
        _inserir(c, "alimento_componente", alimento_id=simples, nome="Sal", posicao=0)
        marmita = _inserir(c, "marmita", restaurante_id=r, nome="M", tipo="PRONTA", preco=25)
        _inserir(
            c, "marmita_composicao", marmita_id=marmita, alimento_id=duplo,
            quantidade_fixa=1, posicao=0,
        )
        regra = _inserir(c, "disponibilidade_regra", alimento_id=duplo, modo="PERSONALIZADO")
        _inserir(c, "disponibilidade_regra_dia", regra_id=regra, dia_semana=2)
        _inserir(c, "excecao_disponibilidade", alimento_id=duplo, data="2026-12-31", disponivel=False)

    command.upgrade(config, REVISAO)

    with engine.connect() as c:
        def linha(sql, **p):
            return c.execute(text(sql), p).mappings().one()

        produto = linha("SELECT * FROM alimento WHERE id = :i", i=duplo)
        assert produto["categoria_composicao_id"] is None
        assert produto["vendavel_avulso"] is True
        assert produto["calorias_kcal"] == 300

        copia = linha(
            "SELECT a.* FROM alimento a JOIN marmita_composicao m ON m.alimento_id = a.id"
        )
        assert copia["id"] != duplo
        assert copia["categoria_composicao_id"] == misturas
        assert copia["categoria_venda_id"] is None
        assert copia["preco_avulso"] is None and copia["calorias_kcal"] is None
        assert copia["imagem_url"] is None
        assert str(copia["esgotado_em"]) == "2026-12-29"

        dia = linha(
            "SELECT d.dia_semana FROM disponibilidade_regra r "
            "JOIN disponibilidade_regra_dia d ON d.regra_id = r.id WHERE r.alimento_id = :i",
            i=copia["id"],
        )
        assert dia["dia_semana"] == 2
        excecao = linha(
            "SELECT disponivel FROM excecao_disponibilidade WHERE alimento_id = :i", i=copia["id"]
        )
        assert excecao["disponivel"] is False

        assert linha("SELECT calorias_kcal FROM alimento WHERE id = :i", i=simples)[
            "calorias_kcal"
        ] is None
        assert linha("SELECT count(*) AS n FROM alimento_componente")["n"] == 0

        ids = set(c.execute(text("SELECT id FROM categoria_alimento WHERE ativo")).scalars())
        assert usada in ids and morta not in ids

    command.downgrade(config, ANTERIOR)
    command.upgrade(config, REVISAO)


@pytest.mark.parametrize(
    "problema, mensagem",
    [
        ("ingrediente_em_combo", "Combo 'C' contém o alimento de composição 'Arroz'"),
        ("produto_em_marmita", "Marmita 'M' contém o produto 'Lasanha'"),
        ("produto_sem_preco", "O produto 'Pudim' está sem preço"),
        ("nome_repetido", "categorias com nome repetido"),
    ],
)
def test_aborta_sem_alterar_nada(banco, problema, mensagem):
    engine, config = banco
    with engine.begin() as c:
        r = _restaurante(c)
        composicao = _categoria(c, r, "Arroz")
        pratos = _categoria(c, r, "Pratos", grupo="prato")
        if problema == "ingrediente_em_combo":
            arroz = _alimento(c, r, "Arroz", composicao=composicao)
            combo = _inserir(c, "combo", restaurante_id=r, nome="C", preco=10)
            _inserir(c, "combo_item_alimento", combo_id=combo, alimento_id=arroz,
                        quantidade=1, posicao=0)
        elif problema == "produto_em_marmita":
            lasanha = _alimento(c, r, "Lasanha", venda=pratos, preco=30)
            marmita = _inserir(c, "marmita", restaurante_id=r, nome="M", tipo="PRONTA", preco=25)
            _inserir(c, "marmita_composicao", marmita_id=marmita, alimento_id=lasanha,
                        quantidade_fixa=1, posicao=0)
        elif problema == "produto_sem_preco":
            _alimento(c, r, "Pudim", venda=pratos)
        else:
            _categoria(c, r, "ARROZ")

    with pytest.raises(RuntimeError, match=mensagem):
        command.upgrade(config, REVISAO)

    with engine.connect() as c:
        assert c.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == ANTERIOR
        colunas = c.execute(
            text("SELECT count(*) FROM information_schema.columns "
                    "WHERE table_name = 'alimento' AND column_name = 'vegetariano'")
        ).scalar_one()
        assert colunas == 0