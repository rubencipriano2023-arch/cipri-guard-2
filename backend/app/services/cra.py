"""Rascunho das notificações do Cyber Resilience Act (artigo 14.º).

Para uma vulnerabilidade explorada ativamente, o fabricante tem de enviar,
através da plataforma única de notificação da ENISA:
- um alerta inicial até 24 horas depois de tomar conhecimento;
- uma notificação até 72 horas depois;
- um relatório final até 14 dias depois de existir uma correção ou mitigação.

Isto é uma ajuda ao preenchimento, não aconselhamento jurídico.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.models import Asset, Finding, FindingStatus

TODO = "[A PREENCHER]"


@dataclass
class CraDeadlines:
    aware_at: datetime | None
    early_warning_due: datetime | None
    notification_due: datetime | None
    final_report_due: datetime | None


@dataclass
class CraDraft:
    reportable: bool
    reason: str
    deadlines: CraDeadlines
    text: str


def _fmt(dt: datetime | None) -> str:
    return dt.strftime("%Y-%m-%d %H:%M UTC") if dt else TODO


def build_cra_draft(finding: Finding, asset: Asset) -> CraDraft:
    vuln = finding.vulnerability
    comp = finding.component
    aware = finding.aware_at
    deadlines = CraDeadlines(
        aware_at=aware,
        early_warning_due=aware + timedelta(hours=24) if aware else None,
        notification_due=aware + timedelta(hours=72) if aware else None,
        final_report_due=(
            finding.fix_available_at + timedelta(days=14) if finding.fix_available_at else None
        ),
    )

    if finding.status == FindingStatus.NOT_AFFECTED:
        reportable, reason = (
            False,
            "Marcada como «não afeta o produto»: não há notificação a fazer.",
        )
    elif vuln.kev and finding.status in (FindingStatus.AFFECTED, FindingStatus.FIXED):
        reportable, reason = (
            True,
            (
                "Confirmada como afetando o produto e consta do catálogo de vulnerabilidades "
                "exploradas (CISA KEV): a notificação ao abrigo do artigo 14.º do CRA é provável."
            ),
        )
    elif vuln.kev:
        reportable, reason = (
            False,
            (
                "Está a ser explorada no mundo, mas ainda não confirmaste se afeta o produto. "
                "Avalia já: se afetar, os prazos começam a contar a partir dessa confirmação."
            ),
        )
    else:
        reportable, reason = (
            False,
            (
                "Não há indicação de exploração ativa. O CRA obriga a notificar vulnerabilidades "
                "exploradas ativamente; mantém a avaliação e a correção no teu processo normal."
            ),
        )

    label = vuln.cve_id or vuln.source_id
    ids = label if label == vuln.source_id else f"{label} ({vuln.source_id})"
    fixed = ", ".join(vuln.fixed_versions) or TODO
    cvss = f"{vuln.cvss_score:.1f} ({vuln.cvss_vector})" if vuln.cvss_score else TODO
    epss = f"{vuln.epss * 100:.1f}%" if vuln.epss is not None else "n/d"
    product = f"{asset.name} {asset.version or ''}".strip()
    kev = f"sim, desde {vuln.kev_date_added or '?'}" if vuln.kev else "não"

    text = f"""# Rascunho de notificação CRA — {label}

> Ajuda ao preenchimento. Confirma todos os dados e submete na plataforma única de
> notificação da ENISA (Single Reporting Platform). Não é aconselhamento jurídico.

**Produto:** {product}
**Componente afetado:** {comp.name} {comp.version}
**Vulnerabilidade:** {ids}
**Gravidade (CVSS):** {cvss}
**Probabilidade de exploração (EPSS, 30 dias):** {epss}
**Explorada ativamente (CISA KEV):** {kev}
**Tomada de conhecimento:** {_fmt(aware)}

## 1. Alerta inicial — até {_fmt(deadlines.early_warning_due)}
- Produto afetado: {product}
- Natureza: vulnerabilidade explorada ativamente em {comp.name} {comp.version}
- Estados-Membros onde o produto está disponível: {TODO}

## 2. Notificação — até {_fmt(deadlines.notification_due)}
- Descrição geral: {vuln.summary or TODO}
- Natureza da exploração: {TODO}
- Medidas corretivas ou de mitigação já tomadas: {TODO}
- Medidas que os utilizadores podem tomar: atualizar {comp.name} para {fixed}; {TODO}
- Informação sensível a proteger: {TODO}

## 3. Relatório final — até {_fmt(deadlines.final_report_due)}
- Descrição detalhada, gravidade e impacto: {TODO}
- Agente malicioso, se conhecido: {TODO}
- Atualização de segurança ou correção disponibilizada: {fixed}

## Referências
{chr(10).join("- " + r for r in vuln.references) or "- " + TODO}
"""
    return CraDraft(reportable=reportable, reason=reason, deadlines=deadlines, text=text)
