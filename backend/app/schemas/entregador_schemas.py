import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class MinhaEntregaOut(BaseModel):
    id: uuid.UUID
    numero_pedido: int
    status: str
    data_hora: datetime
    cliente_nome: str
    telefone: str
    rua: str | None
    numero: str | None
    bairro: str | None
    complemento: str | None
    observacoes: str | None
    forma_pagamento: str
    forma_pagamento_nome: str
    valor_total: Decimal
    valor_pago_dinheiro: Decimal | None
    valor_troco: Decimal | None