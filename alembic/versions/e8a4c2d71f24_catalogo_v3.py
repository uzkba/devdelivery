"""catalogo v3: ingrediente x produto, categorias por secao, opcional e vegetariano

Revision ID: e8a4c2d71f24
Revises: d7e2f9b13a48

O downgrade e de melhor esforco: a separacao dos alimentos duplos, a limpeza dos
ingredientes e as categorias apagadas ou reativadas NAO sao desfeitas.
"""
import sqlalchemy as sa
from alembic import op

revision = "e8a4c2d71f24"
down_revision = "d7e2f9b13a48"
branch_labels = None
depends_on = None


def _abortar_se_houver(consulta: str, mensagem: str) -> list[str]:
    linhas = op.get_bind().execute(sa.text(consulta)).mappings().all()
    return [mensagem.format(**linha) for linha in linhas]


def _levantar(problemas: list[str]) -> None:
    # A migration roda em uma transacao: levantar aqui nao altera nada.
    if problemas:
        raise RuntimeError("Migration abortada:\n- " + "\n- ".join(problemas))


def _prechecar() -> None:
    problemas = _abortar_se_houver(
        """
        SELECT c.nome AS combo, a.nome AS alimento
          FROM combo_item_alimento i
          JOIN combo c ON c.id = i.combo_id
          JOIN alimento a ON a.id = i.alimento_id
         WHERE a.categoria_venda_id IS NULL
         ORDER BY c.nome, a.nome
        """,
        "Combo '{combo}' contém o alimento de composição '{alimento}'. "
        "Remova-o do combo antes de migrar.",
    )
    problemas += _abortar_se_houver(
        """
        SELECT m.nome AS marmita, a.nome AS alimento
          FROM marmita_composicao mc
          JOIN marmita m ON m.id = mc.marmita_id
          JOIN alimento a ON a.id = mc.alimento_id
         WHERE a.categoria_composicao_id IS NULL
         ORDER BY m.nome, a.nome
        """,
        "Marmita '{marmita}' contém o produto '{alimento}', que não é alimento de composição. "
        "Ajuste a composição antes de migrar.",
    )
    problemas += _abortar_se_houver(
        """
        SELECT nome AS alimento FROM alimento
         WHERE categoria_venda_id IS NOT NULL AND preco_avulso IS NULL
         ORDER BY nome
        """,
        "O produto '{alimento}' está sem preço. Informe o preço antes de migrar.",
    )
    _levantar(problemas)


def _separar_duplos() -> None:
    op.execute(
        """
        CREATE TEMPORARY TABLE copia_ingrediente ON COMMIT DROP AS
        SELECT id AS original_id, gen_random_uuid() AS copia_id
          FROM alimento
         WHERE categoria_composicao_id IS NOT NULL AND categoria_venda_id IS NOT NULL
        """
    )
    # Sem imagem_url: dois itens nao podem apontar para o mesmo objeto no storage.
    op.execute(
        """
        INSERT INTO alimento (id, restaurante_id, nome, descricao, ativo, criado_em,
                              vegetariano, esgotado_em, categoria_composicao_id)
        SELECT c.copia_id, a.restaurante_id, a.nome, a.descricao, a.ativo, a.criado_em,
               a.vegetariano, a.esgotado_em, a.categoria_composicao_id
          FROM copia_ingrediente c
          JOIN alimento a ON a.id = c.original_id
        """
    )
    op.execute(
        """
        CREATE TEMPORARY TABLE copia_regra ON COMMIT DROP AS
        SELECT r.id AS original_id, gen_random_uuid() AS copia_id, c.copia_id AS alimento_id
          FROM disponibilidade_regra r
          JOIN copia_ingrediente c ON c.original_id = r.alimento_id
        """
    )
    op.execute(
        """
        INSERT INTO disponibilidade_regra (id, alimento_id, modo)
        SELECT c.copia_id, c.alimento_id, r.modo
          FROM copia_regra c
          JOIN disponibilidade_regra r ON r.id = c.original_id
        """
    )
    op.execute(
        """
        INSERT INTO disponibilidade_regra_dia (id, regra_id, dia_semana)
        SELECT gen_random_uuid(), c.copia_id, d.dia_semana
          FROM copia_regra c
          JOIN disponibilidade_regra_dia d ON d.regra_id = c.original_id
        """
    )
    op.execute(
        """
        INSERT INTO excecao_disponibilidade (id, alimento_id, data, disponivel)
        SELECT gen_random_uuid(), c.copia_id, e.data, e.disponivel
          FROM excecao_disponibilidade e
          JOIN copia_ingrediente c ON c.original_id = e.alimento_id
        """
    )
    op.execute(
        """
        UPDATE marmita_composicao mc SET alimento_id = c.copia_id
          FROM copia_ingrediente c
         WHERE mc.alimento_id = c.original_id
        """
    )
    op.execute(
        """
        UPDATE alimento a SET categoria_composicao_id = NULL
          FROM copia_ingrediente c
         WHERE a.id = c.original_id
        """
    )


def upgrade() -> None:
    _prechecar()

    # a) colunas
    op.add_column(
        "alimento",
        sa.Column("vegetariano", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "marmita_categoria",
        sa.Column("opcional", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    # c) separar os alimentos que eram ingrediente e produto
    _separar_duplos()

    # d) ingredientes ficam so com o que faz sentido para composicao
    op.execute(
        """
        UPDATE alimento
           SET vendavel_avulso = false, destaque = false, preco_avulso = NULL,
               serve_pessoas = NULL, porcao_quantidade = NULL, porcao_unidade = NULL,
               tempo_preparo_minutos = NULL, calorias_kcal = NULL, proteina_g = NULL,
               carboidrato_g = NULL, gordura_g = NULL
         WHERE categoria_venda_id IS NULL
        """
    )
    op.execute(
        """
        DELETE FROM alimento_componente
         WHERE alimento_id IN (SELECT id FROM alimento WHERE categoria_venda_id IS NULL)
        """
    )

    # e) todo produto e vendavel
    op.execute("UPDATE alimento SET vendavel_avulso = true WHERE categoria_venda_id IS NOT NULL")

    # f) categorias inativas: apaga as sem referencia e reativa as demais
    op.execute(
        """
        DELETE FROM categoria_alimento c
         WHERE NOT c.ativo
           AND NOT EXISTS (SELECT 1 FROM alimento a
                            WHERE a.categoria_composicao_id = c.id OR a.categoria_venda_id = c.id)
           AND NOT EXISTS (SELECT 1 FROM marmita_categoria m WHERE m.categoria_alimento_id = c.id)
        """
    )
    op.execute("UPDATE categoria_alimento SET ativo = true WHERE NOT ativo")

    # nomes repetidos na mesma secao (so agora, depois de apagar as categorias mortas)
    _levantar(
        _abortar_se_houver(
            """
            SELECT r.nome_fantasia AS restaurante, COALESCE(c.grupo, 'composicao') AS secao,
                   string_agg(c.nome, ', ' ORDER BY c.nome) AS nomes
              FROM categoria_alimento c
              JOIN restaurante r ON r.id = c.restaurante_id
             GROUP BY r.id, r.nome_fantasia, COALESCE(c.grupo, 'composicao'), lower(c.nome)
            HAVING count(*) > 1
            """,
            "Restaurante '{restaurante}', seção '{secao}': categorias com nome repetido "
            "({nomes}). Renomeie antes de migrar.",
        )
    )

    # g) constraints
    op.drop_constraint("ck_alimento_tem_categoria", "alimento", type_="check")
    op.create_check_constraint(
        "ck_alimento_natureza_exclusiva",
        "alimento",
        "(categoria_composicao_id IS NULL) <> (categoria_venda_id IS NULL)",
    )
    op.create_check_constraint(
        "ck_alimento_avulso_coerente",
        "alimento",
        "vendavel_avulso = (categoria_venda_id IS NOT NULL)",
    )
    op.create_check_constraint(
        "ck_alimento_ingrediente_simples",
        "alimento",
        "categoria_venda_id IS NOT NULL OR (preco_avulso IS NULL AND destaque = false "
        "AND serve_pessoas IS NULL AND porcao_quantidade IS NULL AND porcao_unidade IS NULL "
        "AND tempo_preparo_minutos IS NULL AND calorias_kcal IS NULL AND proteina_g IS NULL "
        "AND carboidrato_g IS NULL AND gordura_g IS NULL)",
    )

    # h) nome unico por secao
    for unica in sa.inspect(op.get_bind()).get_unique_constraints("categoria_alimento"):
        if set(unica["column_names"]) == {"restaurante_id", "nome"}:
            op.drop_constraint(unica["name"], "categoria_alimento", type_="unique")
    op.create_index(
        "uq_categoria_alimento_secao_nome",
        "categoria_alimento",
        ["restaurante_id", sa.text("COALESCE(grupo, 'composicao')"), sa.text("lower(nome)")],
        unique=True,
    )


def downgrade() -> None:
    _levantar(
        _abortar_se_houver(
            """
            SELECT nome FROM categoria_alimento
             GROUP BY restaurante_id, nome
            HAVING count(*) > 1
            """,
            "A categoria '{nome}' existe em mais de uma seção. Renomeie antes de reverter.",
        )
    )

    op.drop_index("uq_categoria_alimento_secao_nome", table_name="categoria_alimento")
    op.create_unique_constraint(
        "categoria_alimento_restaurante_id_nome_key",
        "categoria_alimento",
        ["restaurante_id", "nome"],
    )

    op.drop_constraint("ck_alimento_ingrediente_simples", "alimento", type_="check")
    op.drop_constraint("ck_alimento_avulso_coerente", "alimento", type_="check")
    op.drop_constraint("ck_alimento_natureza_exclusiva", "alimento", type_="check")
    op.create_check_constraint(
        "ck_alimento_tem_categoria",
        "alimento",
        "categoria_composicao_id IS NOT NULL OR categoria_venda_id IS NOT NULL",
    )

    op.drop_column("marmita_categoria", "opcional")
    op.drop_column("alimento", "vegetariano")