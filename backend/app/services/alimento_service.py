"""Alimentos = ingredientes: compoem marmitas e nunca sao vendidos avulsos."""
import uuid
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.model.models import Food, FoodCategory
from app.schemas.alimento_schemas import AlimentoCreate, AlimentoUpdate


def _validar_categoria(db: Session, categoria_id: uuid.UUID, restaurant_id: uuid.UUID) -> None:
    categoria = db.query(FoodCategory).filter_by(id=categoria_id, restaurant_id=restaurant_id).first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoria não encontrada para este restaurante")
    if categoria.type != "composicao":
        raise HTTPException(status_code=422, detail="A categoria informada deve ser do tipo 'composicao'.")


def get_alimento_por_id(db: Session, alimento_id: uuid.UUID, restaurant_id: uuid.UUID) -> Food:
    alimento = (
        db.query(Food)
        .filter_by(id=alimento_id, restaurant_id=restaurant_id, sale_category_id=None)
        .first()
    )
    if not alimento:
        raise HTTPException(status_code=404, detail="Alimento não encontrado")
    return alimento


def listar_alimentos(
    db: Session,
    restaurant_id: uuid.UUID,
    categoria_id: Optional[uuid.UUID] = None,
    incluir_inativos: bool = False,
):
    query = db.query(Food).filter(
        Food.restaurant_id == restaurant_id, Food.sale_category_id.is_(None)
    )
    if not incluir_inativos:
        query = query.filter(Food.is_active.is_(True))
    if categoria_id:
        query = query.filter(Food.composition_category_id == categoria_id)
    return query.order_by(Food.name).all()


def criar_alimento(db: Session, payload: AlimentoCreate, restaurant_id: uuid.UUID) -> Food:
    _validar_categoria(db, payload.categoria_id, restaurant_id)
    alimento = Food(
        restaurant_id=restaurant_id,
        name=payload.nome,
        description=payload.descricao,
        composition_category_id=payload.categoria_id,
        is_vegetarian=payload.vegetariano,
    )
    db.add(alimento)
    db.commit()
    db.refresh(alimento)
    return alimento


_ATRIBUTOS = {
    "nome": "name",
    "descricao": "description",
    "categoria_id": "composition_category_id",
    "vegetariano": "is_vegetarian",
}


def atualizar_alimento(
    db: Session, alimento_id: uuid.UUID, payload: AlimentoUpdate, restaurant_id: uuid.UUID
) -> Food:
    alimento = get_alimento_por_id(db, alimento_id, restaurant_id)
    dados = {
        campo: valor
        for campo, valor in payload.model_dump(exclude_unset=True).items()
        if valor is not None or campo == "descricao"
    }
    if "categoria_id" in dados:
        _validar_categoria(db, dados["categoria_id"], restaurant_id)
    for campo, valor in dados.items():
        setattr(alimento, _ATRIBUTOS[campo], valor)
    db.commit()
    db.refresh(alimento)
    return alimento