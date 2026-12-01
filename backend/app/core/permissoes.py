from enum import StrEnum


class Permissao(StrEnum):
    CATALOGO_GERENCIAR = "catalogo.gerenciar"
    CATALOGO_LER = "catalogo.ler"
    ITEM_ESGOTAR = "item.esgotar"
    RESTAURANTE_GERENCIAR = "restaurante.gerenciar"
    PAINEL_GERENCIAR = "painel.gerenciar"
    PEDIDO_VER = "pedido.ver"
    PEDIDO_OPERAR = "pedido.operar"
    CLIENTE_ATENDER = "cliente.atender"
    CLIENTE_GERENCIAR = "cliente.gerenciar"
    CAIXA_OPERAR = "caixa.operar"
    CAIXA_REABRIR = "caixa.reabrir"
    RELATORIO_VER = "relatorio.ver"
    EQUIPE_GERENCIAR = "equipe.gerenciar"
    ENTREGA_PROPRIA = "entrega.propria"


_P = Permissao

PERMISSOES_POR_PAPEL: dict[str, frozenset[Permissao]] = {
    "admin": frozenset(Permissao),
    "atendente": frozenset(
        {_P.CATALOGO_LER, _P.ITEM_ESGOTAR, _P.PEDIDO_VER, _P.PEDIDO_OPERAR, _P.CLIENTE_ATENDER}
    ),
    "caixa": frozenset(
        {_P.CATALOGO_LER, _P.PEDIDO_VER, _P.CLIENTE_ATENDER, _P.CAIXA_OPERAR, _P.RELATORIO_VER}
    ),
    "entregador": frozenset({_P.ENTREGA_PROPRIA}),
}


def permissoes_do_papel(papel: str) -> frozenset[Permissao]:
    return PERMISSOES_POR_PAPEL.get(papel, frozenset())


def papel_tem(papel: str, permissao: Permissao) -> bool:
    return permissao in permissoes_do_papel(papel)


ROTULO_E_RESUMO_DO_PAPEL: dict[str, tuple[str, str]] = {
    "admin": ("Administrador", "Acesso total, inclusive Ajustes"),
    "atendente": ("Atendente", "Pedidos e esgotar itens do dia"),
    "caixa": ("Caixa", "Caixa, relatórios e fechamento do dia"),
    "entregador": ("Entregador", "Só as próprias entregas"),
}