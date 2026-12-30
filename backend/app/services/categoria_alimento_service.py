import uuid
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.model.models import Food, FoodCategory, MealBox, MealBoxCategory
from app.schemas.categoria_alimento_schemas import (
    CategoriaAlimentoCreate,
    CategoriaAlimentoUpdate,
)

SECAO_COMPOSICAO = "composicao"


def _secao(categoria: FoodCategory) -> str:
    return categoria.group or SECAO_COMPOSICAO


def _buscar_por_nome(
    db: Session,
    restaurant_id: uuid.UUID,
    nome: str,
    secao: str,
    excluir_id: uuid.UUID | None = None,
):
    query = db.query(FoodCategory).filter(
        FoodCategory.restaurant_id == restaurant_id,
        func.coalesce(FoodCategory.group, SECAO_COMPOSICAO) == secao,
        func.lower(FoodCategory.name) == func.lower(nome),
    )
    if excluir_id is not None:
        query = query.filter(FoodCategory.id != excluir_id)
    return query.first()


def _nome_repetido(nome: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Já existe uma categoria com o nome '{nome}' nesta seção.",
    )


def _coluna_do_item(categoria: FoodCategory):
    return Food.sale_category_id if categoria.type == "venda" else Food.composition_category_id


def _anotar(db: Session, categorias: List[FoodCategory]) -> List[FoodCategory]:
    """Preenche secao, quantidade_itens e quantidade_marmitas em lote."""
    ids = [c.id for c in categorias]
    itens: dict = {}
    for coluna in (Food.composition_category_id, Food.sale_category_id):
        itens.update(
            db.query(coluna, func.count(Food.id)).filter(coluna.in_(ids)).group_by(coluna).all()
        )
    marmitas = dict(
        db.query(MealBoxCategory.food_category_id, func.count(MealBoxCategory.meal_box_id))
        .filter(MealBoxCategory.food_category_id.in_(ids))
        .group_by(MealBoxCategory.food_category_id)
        .all()
    )
    for categoria in categorias:
        categoria.secao = _secao(categoria)
        categoria.quantidade_itens = itens.get(categoria.id, 0)
        categoria.quantidade_marmitas = marmitas.get(categoria.id, 0)
    return categorias


def criar_categoria(db: Session, restaurant_id: uuid.UUID, dados: CategoriaAlimentoCreate) -> FoodCategory:
    if _buscar_por_nome(db, restaurant_id, dados.nome, dados.grupo or SECAO_COMPOSICAO):
        raise _nome_repetido(dados.nome)

    categoria = FoodCategory(
        restaurant_id=restaurant_id,
        name=dados.nome,
        description=dados.descricao,
        display_order=dados.ordem_exibicao,
        type=dados.tipo,
        group=dados.grupo,
    )
    db.add(categoria)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _nome_repetido(dados.nome)
    db.refresh(categoria)
    return _anotar(db, [categoria])[0]


def listar_categorias(
    db: Session,
    restaurant_id: uuid.UUID,
    tipo: Optional[str] = None,
    grupo: Optional[str] = None,
) -> List[FoodCategory]:
    query = db.query(FoodCategory).filter(FoodCategory.restaurant_id == restaurant_id)
    if tipo:
        query = query.filter(FoodCategory.type == tipo)
    if grupo:
        query = query.filter(FoodCategory.group == grupo)
    return _anotar(db, query.order_by(FoodCategory.display_order, FoodCategory.name).all())


def _obter(db: Session, restaurant_id: uuid.UUID, categoria_id: uuid.UUID) -> FoodCategory:
    categoria = (
        db.query(FoodCategory)
        .filter(FoodCategory.id == categoria_id, FoodCategory.restaurant_id == restaurant_id)
        .first()
    )
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Categoria {categoria_id} não encontrada.",
        )
    return categoria


def buscar_categoria_por_id(db: Session, restaurant_id: uuid.UUID, categoria_id: uuid.UUID) -> FoodCategory:
    return _anotar(db, [_obter(db, restaurant_id, categoria_id)])[0]


_CAMPOS_SO_DE_PRATO = (
    "serves_people",
    "prep_time_minutes",
    "calories_kcal",
    "protein_g",
    "carbs_g",
    "fat_g",
)


def _trocar_grupo(db: Session, categoria: FoodCategory, novo_grupo: str) -> int:
    """Move todos os itens da categoria de seção. Ao virar 'bebida', limpa os
    campos que só fazem sentido para prato (serve, preparo, nutrição, 'O que vem').
    Devolve quantos itens mudaram de seção."""
    itens = db.query(Food).filter(Food.sale_category_id == categoria.id).all()
    if novo_grupo == "bebida":
        for item in itens:
            for campo in _CAMPOS_SO_DE_PRATO:
                setattr(item, campo, None)
            item.components.clear()
    categoria.group = novo_grupo
    return len(itens)


def atualizar_categoria(
    db: Session, restaurant_id: uuid.UUID, categoria_id: uuid.UUID, dados: CategoriaAlimentoUpdate
) -> FoodCategory:
    categoria = _obter(db, restaurant_id, categoria_id)
    atualizacoes = dados.model_dump(exclude_unset=True)

    if "grupo" in atualizacoes and categoria.type != "venda":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Apenas categorias de venda possuem grupo.",
        )

    nome = atualizacoes.get("nome") or categoria.name
    secao = atualizacoes.get("grupo") or _secao(categoria)
    if _buscar_por_nome(db, restaurant_id, nome, secao, excluir_id=categoria_id):
        raise _nome_repetido(nome)

    itens_movidos = 0
    if "grupo" in atualizacoes and atualizacoes["grupo"] != categoria.group:
        itens_movidos = _trocar_grupo(db, categoria, atualizacoes["grupo"])

    categoria.name = nome
    if "descricao" in atualizacoes:
        categoria.description = atualizacoes["descricao"]
    if atualizacoes.get("ordem_exibicao") is not None:
        categoria.display_order = atualizacoes["ordem_exibicao"]

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _nome_repetido(nome)
    db.refresh(categoria)
    categoria.itens_movidos = itens_movidos
    return _anotar(db, [categoria])[0]


def remover_categoria(
    db: Session,
    restaurant_id: uuid.UUID,
    categoria_id: uuid.UUID,
    mover_para: uuid.UUID | None = None,
) -> None:
    """Apaga a categoria. So exclui vazia; com mover_para, leva antes os itens
    para outra categoria da mesma secao. Marmitas que a usam sempre bloqueiam."""
    categoria = _obter(db, restaurant_id, categoria_id)

    destino = None
    if mover_para is not None:
        destino = _obter(db, restaurant_id, mover_para)
        if destino.id == categoria.id or _secao(destino) != _secao(categoria):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Escolha outra categoria da mesma seção para receber os itens.",
            )

    marmitas = [
        nome
        for (nome,) in db.query(MealBox.name)
        .join(MealBoxCategory, MealBoxCategory.meal_box_id == MealBox.id)
        .filter(MealBoxCategory.food_category_id == categoria.id)
        .order_by(MealBox.name)
    ]
    if marmitas:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"A categoria é usada pelas marmitas: {', '.join(marmitas)}. "
                "Remova-a delas antes de excluir."
            ),
        )

    coluna = _coluna_do_item(categoria)
    itens = db.query(Food).filter(coluna == categoria.id)
    if destino is not None:
        itens.update({coluna: destino.id})
    elif (quantidade := itens.count()) > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"A categoria possui {quantidade} itens. "
                "Mova-os para outra categoria ou exclua-os antes."
            ),
        )

    try:
        db.delete(categoria)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A categoria passou a ser usada. Atualize a tela e tente novamente.",
        )


CATEGORIAS_INICIAIS = (
    ("Arroz", None, 0),
    ("Feijão", None, 1),
    ("Misturas", None, 2),
    ("Molhos", None, 3),
    ("Pratos principais", "prato", 0),
    ("Sobremesas", "prato", 1),
    ("Bebidas", "bebida", 0),
)


def criar_categorias_iniciais(db: Session, restaurant_id: uuid.UUID) -> List[FoodCategory]:
    criadas: List[FoodCategory] = []
    for nome, grupo, ordem in CATEGORIAS_INICIAIS:
        if _buscar_por_nome(db, restaurant_id, nome, grupo or SECAO_COMPOSICAO):
            continue
        categoria = FoodCategory(
            restaurant_id=restaurant_id,
            name=nome,
            display_order=ordem,
            type="venda" if grupo else "composicao",
            group=grupo,
        )
        db.add(categoria)
        criadas.append(categoria)
    db.flush()
    return criadas