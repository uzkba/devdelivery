"""Produtos = pratos e bebidas: vendidos avulsos e usados em combos."""
import uuid
from typing import Literal, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.tempo import hoje_local
from app.model.models import Food, FoodCategory, FoodComponent
from app.schemas.produto_schemas import (
    ComponenteIn,
    ProdutoCreate,
    ProdutoUpdate,
    UnidadePorcao,
    validar_porcao,
)
from app.services.contagem_pedidos import contagem_ultimos_dias


def _get_categoria_de_venda(db: Session, categoria_id: uuid.UUID, restaurant_id: uuid.UUID) -> FoodCategory:
    categoria = db.query(FoodCategory).filter_by(id=categoria_id, restaurant_id=restaurant_id).first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoria não encontrada para este restaurante")
    if categoria.type != "venda":
        raise HTTPException(status_code=422, detail="A categoria informada deve ser do tipo 'venda'.")
    return categoria


_CAMPOS_OPCIONAIS = {
    "serve_pessoas": "serves_people",
    "porcao_quantidade": "portion_amount",
    "porcao_unidade": "portion_unit",
    "tempo_preparo_minutos": "prep_time_minutes",
    "calorias_kcal": "calories_kcal",
    "proteina_g": "protein_g",
    "carboidrato_g": "carbs_g",
    "gordura_g": "fat_g",
}

_CAMPOS_SO_DE_PRATO = (
    "serve_pessoas",
    "tempo_preparo_minutos",
    "calorias_kcal",
    "proteina_g",
    "carboidrato_g",
    "gordura_g",
)


def validar_campos_de_bebida(grupo: Optional[str], valores: dict, componentes) -> None:
    if grupo != "bebida":
        return
    preenchidos = [c for c in _CAMPOS_SO_DE_PRATO if valores.get(c) is not None]
    if componentes:
        preenchidos.append("componentes")
    if preenchidos:
        raise ValueError("Item do grupo bebida não aceita: " + ", ".join(preenchidos) + ".")


def _montar_componentes(itens: list[ComponenteIn]) -> list[FoodComponent]:
    return [
        FoodComponent(name=item.nome, description=item.descricao, position=posicao)
        for posicao, item in enumerate(itens)
    ]


def anotar(db: Session, restaurant_id: uuid.UUID, produtos: list[Food]) -> list[Food]:
    """Preenche grupo e pedidos_30d."""
    contagem = contagem_ultimos_dias(db, restaurant_id, hoje_local())
    for produto in produtos:
        produto.grupo = produto.sale_category.group
        produto.pedidos_30d = contagem.get(("produto", produto.id), 0)
    return produtos


def get_produto_por_id(db: Session, produto_id: uuid.UUID, restaurant_id: uuid.UUID) -> Food:
    produto = (
        db.query(Food)
        .filter(
            Food.id == produto_id,
            Food.restaurant_id == restaurant_id,
            Food.sale_category_id.is_not(None),
        )
        .first()
    )
    if not produto:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return produto


def listar_produtos(
    db: Session,
    restaurant_id: uuid.UUID,
    grupo: Optional[Literal["prato", "bebida"]] = None,
    categoria_id: Optional[uuid.UUID] = None,
    incluir_inativos: bool = False,
) -> list[Food]:
    query = db.query(Food).join(FoodCategory, Food.sale_category_id == FoodCategory.id).filter(
        Food.restaurant_id == restaurant_id
    )
    if grupo:
        query = query.filter(FoodCategory.group == grupo)
    if categoria_id:
        query = query.filter(Food.sale_category_id == categoria_id)
    if not incluir_inativos:
        query = query.filter(Food.is_active.is_(True))
    return query.order_by(Food.name).all()


def criar_produto(db: Session, payload: ProdutoCreate, restaurant_id: uuid.UUID) -> Food:
    categoria = _get_categoria_de_venda(db, payload.categoria_id, restaurant_id)
    try:
        validar_campos_de_bebida(
            categoria.group,
            {c: getattr(payload, c) for c in _CAMPOS_SO_DE_PRATO},
            payload.componentes,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    produto = Food(
        restaurant_id=restaurant_id,
        name=payload.nome,
        description=payload.descricao,
        sale_category_id=categoria.id,
        is_sellable_alone=True,
        standalone_price=payload.preco,
        is_featured=payload.destaque,
        is_vegetarian=payload.vegetariano,
        serves_people=payload.serve_pessoas,
        portion_amount=payload.porcao_quantidade,
        portion_unit=payload.porcao_unidade.value if payload.porcao_unidade else None,
        prep_time_minutes=payload.tempo_preparo_minutos,
        calories_kcal=payload.calorias_kcal,
        protein_g=payload.proteina_g,
        carbs_g=payload.carboidrato_g,
        fat_g=payload.gordura_g,
        components=_montar_componentes(payload.componentes),
    )
    db.add(produto)
    db.commit()
    db.refresh(produto)
    return produto


_ATRIBUTOS = {
    "nome": "name",
    "descricao": "description",
    "categoria_id": "sale_category_id",
    "preco": "standalone_price",
    "destaque": "is_featured",
    "vegetariano": "is_vegetarian",
    **_CAMPOS_OPCIONAIS,
}
_NAO_ANULAVEIS = ("nome", "categoria_id", "preco", "destaque", "vegetariano")


def atualizar_produto(
    db: Session, produto_id: uuid.UUID, payload: ProdutoUpdate, restaurant_id: uuid.UUID
) -> Food:
    produto = get_produto_por_id(db, produto_id, restaurant_id)
    dados = {
        campo: valor
        for campo, valor in payload.model_dump(exclude_unset=True).items()
        if valor is not None or campo not in _NAO_ANULAVEIS
    }
    if not dados:
        return produto

    categoria = _get_categoria_de_venda(
        db, dados.get("categoria_id", produto.sale_category_id), restaurant_id
    )
    try:
        validar_porcao(
            dados.get("porcao_quantidade", produto.portion_amount),
            dados.get("porcao_unidade", produto.portion_unit),
        )
        validar_campos_de_bebida(
            categoria.group,
            {
                c: dados[c] if c in dados else getattr(produto, _CAMPOS_OPCIONAIS[c])
                for c in _CAMPOS_SO_DE_PRATO
            },
            payload.componentes if "componentes" in dados else produto.components,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    componentes = dados.pop("componentes", None)
    for campo, valor in dados.items():
        setattr(produto, _ATRIBUTOS[campo], valor.value if isinstance(valor, UnidadePorcao) else valor)

    if componentes is not None:
        produto.components.clear()
        db.flush()
        produto.components.extend(_montar_componentes(payload.componentes))

    db.commit()
    db.refresh(produto)
    return produto