"""Regras comuns a alimentos (ingredientes) e produtos (pratos e bebidas)."""
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.model.models import Combo, ComboFoodItem, Food, MealBox, MealBoxComposition
from app.services import imagem_service


def definir_ativo(db: Session, item: Food, ativo: bool) -> None:
    item.is_active = ativo
    db.commit()
    db.refresh(item)


def _onde_e_usado(db: Session, item: Food) -> str:
    consultas = (
        ("marmitas", select(MealBox.name).join(
            MealBoxComposition, MealBoxComposition.meal_box_id == MealBox.id
        ).where(MealBoxComposition.food_id == item.id)),
        ("combos", select(Combo.name).join(
            ComboFoodItem, ComboFoodItem.combo_id == Combo.id
        ).where(ComboFoodItem.food_id == item.id)),
    )
    partes = []
    for rotulo, consulta in consultas:
        nomes = sorted(set(db.scalars(consulta)))
        if nomes:
            partes.append(f"{rotulo}: {', '.join(nomes)}")
    return "; ".join(partes)


def _em_uso(usos: str) -> HTTPException:
    detalhe = f"O item é usado em {usos}. " if usos else "O item está em uso. "
    return HTTPException(status_code=409, detail=detalhe + "Remova-o de lá ou desative-o.")


def excluir_item(db: Session, item: Food, armazenamento) -> None:
    """Apaga de verdade. Pedidos antigos nao bloqueiam: guardam o nome do item."""
    usos = _onde_e_usado(db, item)
    if usos:
        raise _em_uso(usos)
    imagem_url = item.image_url
    try:
        db.delete(item)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _em_uso(_onde_e_usado(db, item))
    imagem_service.apagar_arquivo_do_item(armazenamento, imagem_url)