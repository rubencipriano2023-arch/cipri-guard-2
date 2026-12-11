# Definição do produto

## O problema

As PME que fazem produtos com software, ou que operam drones e robôs, têm cada vez mais obrigações e riscos de cibersegurança, mas raramente têm uma equipa de segurança.

- **Fabricantes:** o Cyber Resilience Act (Regulamento UE 2024/2847) obriga a reportar vulnerabilidades exploradas ativamente desde 11 de setembro de 2026 e torna a segurança uma condição para vender na UE a partir de 11 de dezembro de 2027.
- **Operadores de drones e robôs:** um GPS falsificado, um sensor manipulado ou um comando injetado podem causar acidentes, e quase não existem ferramentas simples e acessíveis para os detetar.

## Para quem

1. **Fabricante PME** (5 a 250 pessoas) de equipamentos industriais, IoT ou eletrónica, sem equipa de segurança. Quem decide: diretor técnico ou de qualidade.
2. **Operador de frota pequena** de drones ou robôs (agricultura, inspeção, logística).

## A proposta

Uma única plataforma, simples e com preço para PME, que responde a três perguntas:

1. **O que tenho?** Inventário de ativos (produtos, dispositivos, drones, robôs).
2. **Que risco corro agora?** Alertas automáticos a partir de vulnerabilidades ou de telemetria.
3. **O que tenho de fazer?** Estados, responsáveis, prazos, relatórios e registo de auditoria.

## MVP por módulo

**Núcleo (v0.1, feito):** contas e empresas, ativos, alertas manuais, auditoria, painel.

**Módulo Produtos (Fase 2):**
- Importar SBOM (CycloneDX e SPDX) por produto e versão.
- Cruzar componentes com NVD, EPSS e CISA KEV; alerta automático quando uma vulnerabilidade está a ser explorada.
- Rascunho das notificações CRA e exportação do histórico.

**Módulo Frotas (Fase 3):**
- Receber telemetria (API e, mais tarde, MAVLink/ROS 2).
- Regras de coerência (GPS vs IMU, limites físicos) e deteção de anomalias com machine learning.
- Simulador de ataques baseado na simulação 6-DOF, para gerar dados e demonstrar o produto.

## Fora de âmbito (por agora)

Certificação oficial, consultoria jurídica, testes de intrusão, software embebido nos dispositivos, aplicação móvel.

## Como validamos

Antes de construir a fundo cada módulo: 15 conversas com potenciais clientes. Sinal verde: 3 ou mais aceitam um piloto ou pré-pagam.
