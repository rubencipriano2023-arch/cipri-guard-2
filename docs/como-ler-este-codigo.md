# Como ler este código (guia do Rúben)

Lê os ficheiros por esta ordem. Em cada um, tenta responder às perguntas antes de passares ao seguinte.

1. **`backend/app/main.py`** — Onde são registadas as rotas? O que faz o `CORSMiddleware`?
2. **`backend/app/core/config.py`** — Como mudarias a duração do token sem tocar no código?
3. **`backend/app/db/base.py` e `backend/app/models/`** — Porque é que os ids são UUID? Que tabelas têm `organization_id` e porquê?
4. **`backend/app/schemas/`** — Qual é a diferença entre `AssetCreate`, `AssetUpdate` e `AssetRead`?
5. **`backend/app/core/security.py`** — Porque é que o login verifica um hash "falso" quando o email não existe?
6. **`backend/app/api/deps.py`** — Como é que uma rota sabe quem é o utilizador? O que faz `Manager`?
7. **`backend/app/api/routes/assets.py`** — Encontra a linha que impede uma empresa de ver os ativos de outra.
8. **`backend/tests/`** — Corre `make test`. Depois parte de propósito o filtro por organização e vê que teste falha.
9. **`frontend/src/api.ts` e `frontend/src/components/`** — Como chega o token a cada pedido?

## Exercícios para fazeres sozinho

Por ordem de dificuldade. Quando acabares cada um, mostra-me o código para revisão.

1. **Fácil:** acrescentar o campo `location` (texto) aos ativos. Modelo, schemas, migração (`make migrate m="location nos ativos"`), teste e uma coluna na tabela do frontend.
2. **Médio:** endpoint `POST /api/v1/users` para um owner convidar um `member`, e um teste que prova que um `member` não consegue apagar ativos (403).
3. **Médio:** página de auditoria no frontend, visível só para owners e admins.
4. **Difícil:** limitar o login a 5 tentativas falhadas por email em 15 minutos.
