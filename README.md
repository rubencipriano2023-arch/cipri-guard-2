# CIPRI Guard

**Plataforma de segurança para produtos conectados, drones e robôs.**

O CIPRI Guard ajuda pequenas e médias empresas a saber que ativos digitais têm, que riscos correm e o que fazer quando algo corre mal. A plataforma tem um núcleo comum e dois módulos:

| Módulo | Para quem | O que faz | Estado |
|---|---|---|---|
| **Núcleo** | Todos | Contas, empresas, ativos, alertas, auditoria, painel | ✅ v0.1 |
| **Produtos (CRA)** | Fabricantes de produtos com software | Lê a SBOM, encontra vulnerabilidades (OSV, EPSS, CISA KEV), alerta para as exploradas e prepara as notificações do Cyber Resilience Act | ✅ v0.2 |
| **Frotas** | Operadores de drones e robôs | Deteta telemetria anómala (GPS falsificado, sensores manipulados, comandos estranhos) | 🔜 Fase 3 |

Mais contexto em [docs/produto.md](docs/produto.md), [docs/arquitetura.md](docs/arquitetura.md) e [docs/roadmap.md](docs/roadmap.md).

---

## Arrancar no Mac (primeira vez)

Precisas de **Python 3.12+** e **Node.js 22+** (`brew install python node`).

```bash
make setup     # cria o ambiente Python, aplica as migrações e instala o frontend
```

Depois, em **dois terminais**:

```bash
make api       # API em http://localhost:8000  (docs em /docs)
make web       # Frontend em http://localhost:5173
```

Abre http://localhost:5173, clica em **Regista a tua empresa** e começa a usar.

### Experimentar o módulo CRA em 2 minutos

1. Cria um ativo do tipo **Produto** e clica no nome dele.
2. Carrega a SBOM de exemplo `samples/gateway-iot-sbom.cdx.json`.
3. Clica em **Procurar vulnerabilidades**. Com internet, a API consulta a OSV, a FIRST e a CISA.
   Sem internet ou numa apresentação, arranca a API com `make demo` em vez de `make api`.
4. Marca o Log4Shell como **Afeta o produto** e abre o botão **CRA** para ver os prazos e o rascunho.

### Alternativa com Docker (usa PostgreSQL)

```bash
docker compose up --build
```

## Comandos úteis

| Comando | O que faz |
|---|---|
| `make demo` | Arranca a API com dados de demonstração (sem internet) |
| `make test` | Corre os testes do backend |
| `make lint` | Verifica estilo e erros comuns (backend e frontend) |
| `make format` | Formata o código Python |
| `make migrate m="adiciona campo x"` | Gera e aplica uma migração depois de mudares um modelo |

## Stack

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2, Alembic, Pydantic, JWT, Argon2
- **Base de dados:** SQLite em desenvolvimento, PostgreSQL em Docker e produção
- **Frontend:** React 19, TypeScript, Vite
- **Qualidade:** pytest, Ruff, oxlint, GitHub Actions

## Estrutura

```
cipri-guard/
├── backend/
│   ├── app/
│   │   ├── main.py          # cria a aplicação e regista as rotas
│   │   ├── core/            # configuração e segurança (passwords, JWT)
│   │   ├── db/              # ligação à base de dados e classe base
│   │   ├── models/          # tabelas: organizações, utilizadores, ativos, alertas, auditoria
│   │   ├── schemas/         # o que entra e sai da API (validação)
│   │   ├── services/        # lógica partilhada (registo de auditoria)
│   │   └── api/             # rotas HTTP e dependências (utilizador autenticado)
│   ├── alembic/             # migrações da base de dados
│   └── tests/               # testes automáticos
├── frontend/src/            # interface React
├── docs/                    # produto, arquitetura, roadmap e decisões
└── .github/workflows/ci.yml # testes automáticos no GitHub
```

## Segurança desde o primeiro dia

- Palavras-passe com **Argon2**; o hash nunca sai da API.
- **Isolamento entre empresas**: todas as consultas filtram pela organização; um id de outra empresa responde 404 (há testes que o provam).
- Login com a mesma mensagem e o mesmo tempo de resposta para email inexistente ou palavra-passe errada.
- **Registo de auditoria** de todas as alterações.
- A API recusa arrancar em produção com a chave JWT de desenvolvimento.
- Ruff com regras de segurança (`S`, Bandit) no CI.

## Autor

Rúben Cipriano · Portugal
