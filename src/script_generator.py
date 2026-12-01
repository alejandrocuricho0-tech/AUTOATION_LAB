"""Generate factual bilingual short-video scripts from repository metadata."""
from __future__ import annotations

import re
from typing import Any


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def generate_script(facts: dict[str, Any], language: str = "es") -> dict[str, str]:
    name = facts.get("full_name") or "this project"
    description = _clean(facts.get("description") or "")
    url = facts.get("url") or ""
    stars = int(facts.get("stars") or 0)
    tech = facts.get("language") or "technology"
    license_name = facts.get("license_spdx") or "license not identified"

    if language == "es":
        hook = f"Encontramos un proyecto de código abierto llamado {name}."
        problem = description or "Su repositorio necesita una revisión más profunda para identificar con precisión el problema que resuelve."
        body = (
            f"Está desarrollado principalmente con {tech}. "
            f"En GitHub registra {stars:,} estrellas. "
            f"La licencia indicada en sus metadatos es {license_name}. "
            "Antes de reutilizar su código o recursos, revisa las condiciones de esa licencia."
        )
        close = f"Puedes explorar el proyecto y su documentación en {url}. "
        close += "Síguenos para descubrir herramientas que puedes aprovechar."
        title = f"Un proyecto de GitHub que debes conocer: {name}"
    elif language == "en":
        hook = f"We found an open-source project on GitHub called {name}."
        problem = description or "More documentation review is needed before stating exactly what problem it solves."
        body = (
            f"It is primarily built with {tech}. "
            f"It has {stars:,} GitHub stars. "
            f"The license metadata says {license_name}. "
            "Always review the license terms before reusing code or assets."
        )
        close = f"Explore the project and its documentation at {url}. "
        close += "Follow for practical open-source discoveries."
        title = f"A GitHub project worth exploring: {name}"
    else:
        raise ValueError("language must be 'es' or 'en'")

    return {
        "language": language,
        "title": title,
        "hook": hook,
        "problem": problem,
        "body": body,
        "closing": close,
        "source_url": url,
        "disclaimer": (
            "Script generated from repository metadata and README. "
            "Claims about runtime behavior require independent testing."
        ),
    }


def generate_bilingual(facts: dict[str, Any]) -> dict[str, dict[str, str]]:
    return {"es": generate_script(facts, "es"), "en": generate_script(facts, "en")}
