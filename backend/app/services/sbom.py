"""Leitura de SBOM no formato CycloneDX (JSON)."""

from dataclasses import dataclass
from typing import Any

MAX_COMPONENTS = 5000


class SbomError(ValueError):
    """A SBOM não é válida ou não é suportada."""


@dataclass(frozen=True)
class ParsedComponent:
    name: str
    version: str
    purl: str | None
    component_type: str


def parse_cyclonedx(document: dict[str, Any]) -> list[ParsedComponent]:
    """Extrai os componentes de uma SBOM CycloneDX, incluindo os aninhados."""
    if document.get("bomFormat") != "CycloneDX":
        raise SbomError("Só suportamos SBOM CycloneDX em JSON (campo bomFormat = 'CycloneDX').")

    found: dict[tuple[str, str], ParsedComponent] = {}

    def walk(items: Any) -> None:
        if not isinstance(items, list):
            return
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            if name:
                group = str(item.get("group") or "").strip()
                full_name = f"{group}/{name}" if group else name
                version = str(item.get("version") or "").strip()
                purl = item.get("purl")
                found.setdefault(
                    (full_name, version),
                    ParsedComponent(
                        name=full_name[:300],
                        version=version[:100],
                        purl=str(purl)[:500] if purl else None,
                        component_type=str(item.get("type") or "library")[:50],
                    ),
                )
                if len(found) > MAX_COMPONENTS:
                    raise SbomError(f"A SBOM tem mais de {MAX_COMPONENTS} componentes.")
            walk(item.get("components"))

    walk(document.get("components"))
    if not found:
        raise SbomError("A SBOM não tem componentes.")
    return list(found.values())
