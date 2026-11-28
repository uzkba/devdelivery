import uuid
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.api.depedencias import require_permission
from app.core.database import get_db
from app.core.permissoes import Permissao
from app.model.models import Order
from app.schemas.entregador_schemas import MinhaEntregaOut
from app.services import (
    entrega_entregador_service,
    notificacao_service,
    pedido_fluxo,
    pedido_service,
)

router = APIRouter(prefix="/entregador", tags=["Entregador"])

entregador = require_permission(Permissao.ENTREGA_PROPRIA)


def _entrega_out(pedido: Order) -> MinhaEntregaOut:
    return MinhaEntregaOut(
        id=pedido.id,
        numero_pedido=pedido.order_number,
        status=pedido.status.code,
        data_hora=pedido.order_datetime,
        cliente_nome=pedido.address_name,
        telefone=pedido.address_phone,
        rua=pedido.address_street,
        numero=pedido.address_number,
        bairro=pedido.address_neighborhood,
        complemento=pedido.address_complement,
        observacoes=pedido.notes,
        forma_pagamento=pedido.payment_method.code,
        forma_pagamento_nome=pedido.payment_method.name,
        valor_total=pedido.total_amount,
        valor_pago_dinheiro=pedido.cash_paid_amount,
        valor_troco=pedido.change_amount,
    )


@router.get("/entregas", response_model=list[MinhaEntregaOut])
def listar_minhas_entregas(
    aba: Literal["em_rota", "concluidas"] = Query("em_rota"),
    db: Session = Depends(get_db),
    usuario=Depends(entregador),
):
    pedidos = entrega_entregador_service.listar(db, usuario.restaurant_id, usuario.id, aba)
    return [_entrega_out(p) for p in pedidos]


@router.post("/entregas/{pedido_id}/entregue", response_model=MinhaEntregaOut)
def concluir_minha_entrega(
    pedido_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    usuario=Depends(entregador),
):
    entrega_entregador_service.buscar(db, usuario.restaurant_id, usuario.id, pedido_id)
    pedido = pedido_service.transicionar_pedido(
        db, pedido_id, usuario.restaurant_id, usuario.id, pedido_fluxo.ENTREGUE
    )
    background_tasks.add_task(
        notificacao_service.publicar,
        pedido.restaurant_id,
        pedido.client_id,
        notificacao_service.montar_evento_status(pedido),
    )
    return _entrega_out(pedido)