# ADR 0001: Monólito modular com FastAPI e PostgreSQL

**Data:** 9 de dezembro de 2026 · **Estado:** aceite

## Contexto

O CIPRI Guard terá dois módulos (Produtos e Frotas) sobre um núcleo comum. A equipa é uma pessoa e o produto ainda não está validado com clientes. Precisamos de avançar depressa sem fechar portas.

## Decisão

- Uma só aplicação FastAPI organizada em núcleo e módulos, com uma só base de dados PostgreSQL.
- SQLAlchemy 2 com Alembic para as migrações; SQLite só em desenvolvimento e nos testes.
- Isolamento entre clientes por `organization_id` em cada tabela (multi-tenant partilhado).
- Frontend React separado, que fala com a API por JSON.

## Alternativas consideradas

- **Microserviços:** mais complexidade operacional (deploys, rede, observabilidade) sem benefício nesta fase.
- **Uma base de dados por cliente:** isolamento mais forte, mas migrações e custos multiplicados. Podemos oferecer isto mais tarde a clientes grandes.
- **Django:** muito completo, mas o FastAPI dá tipagem forte, documentação OpenAPI automática e é o que já usei no CIPRI SENTINEL.

## Consequências

- Deploy simples: um contentor para a API e um PostgreSQL gerido.
- A regra "o núcleo não conhece os módulos" tem de ser respeitada nas revisões de código, para que um módulo possa ser extraído no futuro se for preciso.
- O filtro por organização é crítico: cada rota nova precisa de um teste de isolamento.
