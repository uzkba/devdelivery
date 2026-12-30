from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import CORS_ORIGINS, DOCS_ATIVAS, RATE_LIMIT_ATIVO, CONFIAR_X_REAL_IP
from app.core.limite_tentativas import LimiteDeTentativasMiddleware
from app.routers import (
    alimento_route,
    autenticacao_route,
    categoria_alimento_route,
    cliente_route,
    combo_route,
    endereco_route,
    marmita_route,
    pedido_route,
    relatorio_route,
    restaurante_publico_route,
    restaurante_admin_route,
    disponibilidade_route,
    cardapio_publico_route,
    entrega_admin_route,
    bairro_entrega_route,
    pagamento_admin_route,
    ws_notificacoes_route,
    painel_route,
    caixa_route,
    equipe_route,
    entregador_route,
    produto_route,
)

app = FastAPI(
    title="NexusDelivery API",
    description="API do NexusDelivery: delivery para restaurantes (cardápio, pedidos, caixa e equipe)",
    version="0.1.0",
    docs_url="/docs" if DOCS_ATIVAS else None,
    redoc_url="/redoc" if DOCS_ATIVAS else None,
    openapi_url="/openapi.json" if DOCS_ATIVAS else None,
)

app.add_middleware(
    LimiteDeTentativasMiddleware,
    ativo=RATE_LIMIT_ATIVO,
    confiar_x_real_ip=CONFIAR_X_REAL_IP,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(autenticacao_route.router)
app.include_router(cliente_route.router)
app.include_router(endereco_route.me_router)
app.include_router(endereco_route.router)
app.include_router(categoria_alimento_route.router)
app.include_router(alimento_route.router)
app.include_router(produto_route.router)
app.include_router(pedido_route.router)
app.include_router(relatorio_route.router)
app.include_router(restaurante_publico_route.router)
app.include_router(restaurante_admin_route.router)
app.include_router(marmita_route.router)
app.include_router(combo_route.router)
app.include_router(cardapio_publico_route.router)
app.include_router(entrega_admin_route.router)
app.include_router(bairro_entrega_route.router)
app.include_router(pagamento_admin_route.router)
app.include_router(ws_notificacoes_route.router)
app.include_router(painel_route.router)
app.include_router(caixa_route.router)
app.include_router(equipe_route.router)
app.include_router(entregador_route.router)

for _router in disponibilidade_route.routers:
    app.include_router(_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}