# Roadmap

## Fase 0: fundações ✅
- [x] Estrutura do repositório, backend FastAPI e frontend React
- [x] Testes automáticos, lint e CI no GitHub Actions
- [x] Docker Compose com PostgreSQL

## Fase 1: núcleo
- [x] Registo, login JWT e papéis (owner, admin, member)
- [x] Ativos com isolamento entre empresas
- [x] Alertas com ciclo de vida (aberto, em análise, resolvido)
- [x] Registo de auditoria
- [x] Painel com resumo
- [ ] Convidar utilizadores para a organização (e testes de permissões de `member`)
- [ ] Limite de tentativas de login (rate limiting)
- [ ] Página de detalhe do ativo e do alerta no frontend
- [ ] Página de auditoria no frontend
- [ ] Deploy de demonstração (ex.: Render, Fly.io ou um VPS)

## Fase 2: módulo Produtos (CRA)
- [x] Importação de SBOM CycloneDX (com componentes aninhados e reimportação)
- [x] Clientes OSV + FIRST EPSS + CISA KEV, com modo de demonstração sem internet
- [x] Correspondência componente → vulnerabilidade por Package URL (purl)
- [x] Alertas automáticos para vulnerabilidades exploradas (KEV) e críticas (CVSS ≥ 9)
- [x] Avaliação por vulnerabilidade (por avaliar, afeta, não afeta, corrigida)
- [x] Prazos do artigo 14.º (24 h, 72 h, 14 dias) e rascunho de notificação
- [ ] Importação de SBOM SPDX
- [ ] Componentes sem purl (firmware, C/C++) por CPE
- [ ] Reanálise automática diária e aviso por email
- [ ] Exportação do rascunho em PDF
- [ ] Mostrar a 10 fabricantes PME e conseguir 1 ou 2 pilotos

## Fase 3: módulo Frotas (drones e robôs)
- [ ] Modelo de telemetria e endpoint de ingestão
- [ ] Gerador de voos e ataques a partir da simulação 6-DOF (CIPRI AEROSYS)
- [ ] Regras de coerência física (GPS vs IMU, velocidades, limites)
- [ ] Deteção de anomalias com machine learning
- [ ] Mapa e linha temporal do incidente no frontend
- [ ] Integração MAVLink (PX4/ArduPilot)

## Mais tarde
- Faturação e planos (Stripe)
- Interface em inglês, espanhol, italiano e francês
- SSO para empresas maiores
