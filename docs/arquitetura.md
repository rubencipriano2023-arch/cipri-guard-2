# Arquitetura

## Visão geral

```mermaid
flowchart LR
    U[Browser<br/>React + TypeScript] -->|HTTPS + JWT| API[API FastAPI]
    API --> CORE[Núcleo<br/>auth · ativos · alertas · auditoria]
    API -.-> P[Módulo Produtos<br/>SBOM · NVD · EPSS · KEV]
    API -.-> F[Módulo Frotas<br/>telemetria · anomalias · ML]
    CORE --> DB[(PostgreSQL)]
    P -.-> DB
    F -.-> DB
    P -.-> EXT[Fontes externas<br/>NVD · FIRST · CISA]
```

Linhas tracejadas: fases seguintes.

## Monólito modular

Uma só aplicação e uma só base de dados, mas com fronteiras claras entre o núcleo e os módulos. É mais simples de construir, testar e pôr em produção do que microserviços, e chega bem para os primeiros milhares de clientes. Ver [ADR 0001](decisoes/0001-monolito-modular.md).

Regra: **os módulos usam o núcleo, o núcleo não conhece os módulos.** Um módulo cria alertas através do modelo `Alert` com `source="products"` ou `source="fleets"`.

## Camadas do backend

| Camada | Pasta | Responsabilidade |
|---|---|---|
| Rotas | `app/api/routes` | HTTP: recebe o pedido, chama a lógica, devolve a resposta |
| Dependências | `app/api/deps.py` | Sessão da base de dados, utilizador autenticado, permissões |
| Schemas | `app/schemas` | Validação do que entra e forma do que sai (Pydantic) |
| Serviços | `app/services` | Lógica partilhada entre rotas |
| Modelos | `app/models` | Tabelas (SQLAlchemy) |
| Migrações | `alembic/` | Evolução do esquema da base de dados |

## Multi-tenant (várias empresas na mesma base de dados)

Cada tabela de negócio tem `organization_id`. Todas as consultas filtram pela organização do utilizador autenticado, e os ids são UUID para não se poderem adivinhar. Um recurso de outra empresa responde **404** (não 403), para não confirmar que existe. Os testes `test_organizations_are_isolated` e `test_cannot_link_alert_to_other_org_asset` protegem esta regra.

## Autenticação e permissões

- `POST /auth/register` cria a organização e o primeiro utilizador (`owner`).
- `POST /auth/login` devolve um JWT (HS256, 60 minutos por omissão).
- Papéis: `owner` e `admin` podem apagar ativos e ver a auditoria; `member` faz o trabalho do dia a dia.

## Endpoints (v0.1)

| Método | Caminho | Descrição |
|---|---|---|
| GET | `/api/v1/health` | Estado da API |
| POST | `/api/v1/auth/register` | Regista empresa e owner |
| POST | `/api/v1/auth/login` | Devolve token |
| GET | `/api/v1/auth/me` | Utilizador atual |
| GET/POST | `/api/v1/assets` | Lista (filtros `kind`, `q`, paginação) e cria ativos |
| GET/PATCH/DELETE | `/api/v1/assets/{id}` | Detalhe, alteração parcial, remoção (admin) |
| GET/POST | `/api/v1/alerts` | Lista (filtros `status`, `severity`, `asset_id`) e cria alertas |
| PATCH | `/api/v1/alerts/{id}/status` | Muda o estado |
| GET | `/api/v1/audit` | Histórico (admin) |
| GET | `/api/v1/dashboard/summary` | Números do painel |
| POST | `/api/v1/assets/{id}/sbom` | Carrega a SBOM CycloneDX (JSON) do produto |
| GET | `/api/v1/assets/{id}/components` | Componentes do produto |
| POST | `/api/v1/assets/{id}/scan` | Procura vulnerabilidades (OSV, EPSS, KEV) e cria alertas |
| GET | `/api/v1/assets/{id}/findings` | Vulnerabilidades do produto, das mais urgentes para as menos |
| PATCH | `/api/v1/findings/{id}` | Avaliação: afeta, não afeta, corrigida (inicia o relógio do CRA) |
| GET | `/api/v1/findings/{id}/cra-draft` | Prazos e rascunho da notificação do artigo 14.º |

A documentação completa e interativa está em http://localhost:8000/docs.
