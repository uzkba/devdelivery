# Rollout do backend (Railway)

## Antes do primeiro deploy
- [ ] Suíte verde: `docker compose exec backend pytest -q backend/tests`
- [ ] `alembic upgrade head` roda num banco vazio (coberto por test_migrations.py)
- [ ] Branch mergeada na `develop` e `develop` na branch de deploy

## Serviço no Railway (painel, não há railway.json)
- [ ] Banco: adicionar o PostgreSQL do Railway ao projeto
- [ ] Settings > Build > Dockerfile Path: `backend/dockerfile` (raiz do repositório como contexto)
- [ ] Settings > Deploy > Healthcheck Path: `/health`
- [ ] Domínio público gerado (ou próprio) com HTTPS

## Variáveis do serviço
| Variável | Valor |
|---|---|
| DEVDELIVERY_ENV | production |
| DATABASE_URL | referência ao banco do Railway (deve começar com `postgresql://`) |
| SECRET_KEY | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| CORS_ORIGINS | URL(s) do frontend, com https, sem barra no final |
| TRUST_X_REAL_IP | true |
| R2_* | opcionais; sem elas o envio de imagem responde 503 |
| PORT | não definir: o Railway injeta |
| ENABLE_DOCS | não definir (em produção o /docs fica desligado) |

## Depois do deploy
- [ ] `GET /health` responde 200
- [ ] `GET /docs` e `GET /openapi.json` respondem 404
- [ ] Provisionar o primeiro restaurante com `backend/scripts/<script de provisionamento>`
      (nasce PAUSADO; anotar a senha gerada na hora)
- [ ] Entrar como admin, cadastrar os horários e retomar os pedidos
- [ ] Fazer um pedido de teste de ponta a ponta e fechar o caixa
- [ ] Conferir os logs: sem erro de configuração nem de migration

## Limites conhecidos
- Limite de tentativas em memória: vale para 1 réplica. Com mais de uma, migrar para Redis.
- Migrations rodam no início do container: com mais de uma réplica, mover para o
  "pre-deploy command" do Railway.
- Antes de uma migration destrutiva, fazer backup do banco.
- Trocar o passlib (sem manutenção) por bcrypt/argon2 direto.