import uuid
from typing import Literal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.model.models import Order, OrderStatus
from app.services import pedido_fluxo

LIMITE_CONCLUIDAS = 20


def listar(
    db: Session,
    restaurant_id: uuid.UUID,
    driver_id: uuid.UUID,
    aba: Literal["em_rota", "concluidas"],
) -> list[Order]:
    consulta = (
        db.query(Order)
        .join(OrderStatus, Order.status_id == OrderStatus.id)
        .filter(Order.restaurant_id == restaurant_id, Order.driver_id == driver_id)
    )
    if aba == "concluidas":
        return (
            consulta.filter(OrderStatus.code == pedido_fluxo.ENTREGUE)
            .order_by(Order.order_datetime.desc())
            .limit(LIMITE_CONCLUIDAS)
            .all()
        )
    return (
        consulta.filter(OrderStatus.code == pedido_fluxo.SAIU_PARA_ENTREGA)
        .order_by(Order.order_datetime.asc())
        .all()
    )


def buscar(
    db: Session, restaurant_id: uuid.UUID, driver_id: uuid.UUID, pedido_id: uuid.UUID
) -> Order:
    pedido = (
        db.query(Order)
        .filter(
            Order.id == pedido_id,
            Order.restaurant_id == restaurant_id,
            Order.driver_id == driver_id,
        )
        .first()
    )
    if pedido is None:
        raise HTTPException(status_code=404, detail="Entrega não encontrada.")
    return pedido