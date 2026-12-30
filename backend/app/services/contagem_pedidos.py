"""Contagem de pedidos por item, usada pelo cardapio publico e pelo admin."""
import uuid
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.tempo import FUSO_LOCAL, hoje_local
from app.model.models import Order, OrderItem, OrderStatus

STATUS_IGNORADOS = ("CANCELADO", "RECUSADO")
DIAS_MAIS_PEDIDOS = 30


def _inicio_da_janela(hoje: date) -> datetime:
    """Meia-noite local de (hoje - 30 dias), em UTC sem fuso, como order_datetime."""
    inicio_local = datetime.combine(
        hoje - timedelta(days=DIAS_MAIS_PEDIDOS), time.min, tzinfo=FUSO_LOCAL
    )
    return inicio_local.astimezone(timezone.utc).replace(tzinfo=None)


def contagem_ultimos_dias(
    db: Session, restaurant_id: uuid.UUID, hoje: date
) -> dict[tuple[str, uuid.UUID], int]:
    """Linhas de pedido_item por item nos ultimos 30 dias, sem pedidos cancelados."""
    linhas = db.execute(
        select(OrderItem.food_id, OrderItem.meal_box_id, OrderItem.combo_id, func.count())
        .select_from(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .join(OrderStatus, Order.status_id == OrderStatus.id)
        .where(
            Order.restaurant_id == restaurant_id,
            Order.order_datetime >= _inicio_da_janela(hoje),
            OrderStatus.code.not_in(STATUS_IGNORADOS),
        )
        .group_by(OrderItem.food_id, OrderItem.meal_box_id, OrderItem.combo_id)
    ).all()

    contagem: dict[tuple[str, uuid.UUID], int] = {}
    for food_id, meal_box_id, combo_id, total in linhas:
        if food_id is not None:
            chave = ("produto", food_id)
        elif meal_box_id is not None:
            chave = ("marmita", meal_box_id)
        elif combo_id is not None:
            chave = ("combo", combo_id)
        else:
            continue
        contagem[chave] = contagem.get(chave, 0) + total
    return contagem


def anotar_pedidos_30d(db: Session, restaurant_id: uuid.UUID, tipo: str, itens: list) -> list:
    """tipo: "marmita" | "combo" | "produto"."""
    contagem = contagem_ultimos_dias(db, restaurant_id, hoje_local())
    for item in itens:
        item.pedidos_30d = contagem.get((tipo, item.id), 0)
    return itens