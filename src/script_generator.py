"""Generate educational, evidence-led bilingual scripts from repository documentation."""
from __future__ import annotations

import re
from typing import Any


def _clean(value: str) -> str:
    value = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", value or "")
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"<[^>]+>", "", value)
    return re.sub(r"\s+", " ", value).strip()


def _readme_signal(value: str, limit: int = 240) -> str:
    """Extract a short descriptive sentence while filtering legal boilerplate."""
    boilerplate = (
        "licensed to the apache software foundation", "contributor license agreement",
        "copyright", "all rights reserved", "see the notice file", "apache license",
        "under the terms of", "redistribution and use", "distributed with this work",
        "additional information regarding copyright", "you may not use this file",
        "except in compliance with the license", "license text",
        "terms and conditions for use, reproduction, and distribution",
    )
    candidates = []
    for raw in (value or "").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "!", "|", "<", "```")):
            continue
        line = re.sub(r"^[-*+]\s+", "", line)
        line = _clean(line)
        if not line or line.startswith(("http://", "https://")):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            sentence = sentence.strip()
            lowered = sentence.lower()
            if sentence and not any(term in lowered for term in boilerplate):
                candidates.append(sentence)
    text = _clean(" ".join(candidates))
    if len(text) <= limit:
        return text
    sentence = re.match(rf"^(.{{1,{limit}}}?[.!?])(?:\s|$)", text)
    if sentence:
        return sentence.group(1)
    clipped = text[:limit]
    return clipped.rsplit(" ", 1)[0] if " " in clipped else clipped


def extract_readme_insights(value: str) -> dict[str, list[str]]:
    """Extract grounded feature, setup, and example statements from README sections."""
    sections: dict[str, list[str]] = {}
    current = "overview"
    in_code = False
    for raw in (value or "").splitlines():
        line = raw.strip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line:
            continue
        heading = re.match(r"^#{1,4}\s+(.+)$", line)
        if heading:
            current = _clean(heading.group(1)).lower()
            sections.setdefault(current, [])
            continue
        if line.startswith(("![", "<!--", "|")):
            continue
        item = re.sub(r"^[-*+]\s+", "", line)
        item = re.sub(r"^\d+[.)]\s+", "", item)
        item = _clean(item)
        if len(item) >= 24 and not item.lower().startswith(("http://", "https://")):
            sections.setdefault(current, []).append(item)

    def select(*terms: str) -> list[str]:
        chosen: list[str] = []
        for heading, lines in sections.items():
            if any(term in heading for term in terms):
                chosen.extend(lines)
        return chosen[:4]

    overview = sections.get("overview", [])[:3]
    features = select("feature", "capabilit", "what it", "key")
    usage = select("usage", "quick start", "getting started", "example", "how to")
    install = select("install", "setup", "requirements", "prerequisite")
    # Use only content explicitly present in the README; do not infer missing sections.
    return {
        "overview": overview,
        "features": features,
        "usage": usage,
        "installation": install,
    }


def _format_stars(value: int, language: str) -> str:
    return f"{value:,}"


def generate_script(facts: dict[str, Any], language: str = "es") -> dict[str, Any]:
    name = _clean(facts.get("full_name") or ("este proyecto" if language == "es" else "this project"))
    description = _clean(facts.get("description") or "")
    url = facts.get("url") or ""
    stars = int(facts.get("stars") or 0)
    tech = _clean(facts.get("language") or "")
    license_name = _clean(facts.get("license_spdx") or "NOASSERTION")
    topics = facts.get("topics") or []
    topics_text = ", ".join(_clean(str(topic)) for topic in topics[:4] if topic)
    readme = facts.get("readme_excerpt") or ""
    readme_signal = _readme_signal(readme)
    insights = extract_readme_insights(readme)
    evidence = insights["features"] or insights["usage"] or insights["overview"]
    setup = insights["installation"]

    if language == "es":
        project_line = description or "La descripción pública no permite resumir el propósito con precisión."
        hook = f"¿Cómo puede {name} ayudar a resolver una tarea real? Revisemos lo que su documentación sí explica."
        context = f"En GitHub, el proyecto se describe así: {project_line}"
        if readme_signal:
            context += f" El README añade: {readme_signal}"
        feature_text = " ".join(evidence[:2]) if evidence else (
            "La documentación consultada no contiene una lista de funciones suficientemente clara; "
            "no vamos a inventar capacidades."
        )
        tech_line = f"Lenguaje principal: {tech}." if tech else "GitHub no especifica el lenguaje principal."
        stats_line = f"Registra {stars:,} estrellas en GitHub; el dato puede cambiar."
        license_line = (f"Metadatos de licencia: {license_name}." if license_name != "NOASSERTION"
                        else "GitHub no muestra una licencia SPDX identificable en los metadatos consultados.")
        feature_text = f"{feature_text} {tech_line} {stats_line} {license_line}"
        setup_text = " ".join(setup[:2]) if setup else (
            "No se encontró una sección de instalación reconocible en el fragmento consultado."
        )
        educational = (
            f"Para evaluarlo, identifica primero la tarea que quieres automatizar. "
            f"Después contrasta estos puntos documentados: {feature_text} "
            f"Revisa también la configuración: {setup_text}"
        )
        tech_line = f"El lenguaje principal registrado por GitHub es {tech}." if tech else "GitHub no especifica un lenguaje principal."
        stats_line = f"Registra {stars:,} estrellas en GitHub; el dato puede cambiar."
        license_line = f"Los metadatos indican {license_name}." if license_name != "NOASSERTION" else "GitHub no identifica una licencia SPDX en los metadatos consultados."
        closing = "Antes de adoptarlo, verifica requisitos, licencia y ejemplos en el repositorio original."
        title = f"{name}: funciones documentadas y cómo evaluarlo"
        disclaimer = "Guion basado en metadatos públicos y texto limitado del README. No implica que el código se haya ejecutado, probado ni auditado; las funciones se presentan como afirmaciones documentadas."
        sections = [("Hook", "0-5", hook), ("Contexto", "5-14", context),
                    ("Qué documenta", "14-27", feature_text),
                    ("Cómo evaluarlo", "27-42", educational),
                    ("Cierre", "42-50", closing)]
        visual_plan = ["Presentar el problema descrito por el proyecto.",
                       "Destacar únicamente funciones encontradas en el README.",
                       "Mostrar requisitos o pasos de instalación si están documentados.",
                       "Terminar con una comprobación práctica que el espectador pueda realizar."]
        fact_check = ["Abrir el README y confirmar que las funciones citadas siguen allí.",
                      "Comprobar instalación y ejemplos en la versión actual.",
                      "Verificar la licencia en el archivo LICENSE, no solo en los metadatos.",
                      "No afirmar que el proyecto fue ejecutado, probado o auditado."]
    elif language == "en":
        project_line = description or "The public description is not enough to summarize the project's purpose accurately."
        hook = f"How could {name} help with a real task? Let's inspect what its documentation actually says."
        context = f"GitHub describes the project this way: {project_line}"
        if readme_signal:
            context += f" The README adds: {readme_signal}"
        feature_text = " ".join(evidence[:2]) if evidence else (
            "The available documentation does not provide a clear feature list, so we will not invent capabilities."
        )
        tech_line = f"Primary language: {tech}." if tech else "GitHub does not specify a primary language."
        stats_line = f"It has {stars:,} GitHub stars; this figure can change."
        license_line = (f"License metadata: {license_name}." if license_name != "NOASSERTION"
                        else "GitHub metadata does not identify an SPDX license.")
        feature_text = f"{feature_text} {tech_line} {stats_line} {license_line}"
        setup_text = " ".join(setup[:2]) if setup else "No recognizable installation section was found in the excerpt."
        educational = (
            f"To evaluate it, first identify the task you want to automate. "
            f"Then compare these documented points: {feature_text} "
            f"Also review its setup requirements: {setup_text}"
        )
        tech_line = f"GitHub lists {tech} as its primary language." if tech else "GitHub does not specify a primary language."
        stats_line = f"It has {stars:,} GitHub stars; this figure can change."
        license_line = f"Metadata identifies {license_name}." if license_name != "NOASSERTION" else "GitHub metadata does not identify an SPDX license."
        closing = "Before adopting it, verify requirements, licensing, and examples in the original repository."
        title = f"{name}: documented features and how to evaluate it"
        disclaimer = "Script based on public metadata and a limited README excerpt. The code has not necessarily been run, tested, or audited; features are presented as documented claims."
        sections = [("Hook", "0-5", hook), ("Context", "5-14", context),
                    ("Documented features", "14-27", feature_text),
                    ("How to evaluate it", "27-42", educational),
                    ("Closing", "42-50", closing)]
        visual_plan = ["Introduce the problem described by the project.",
                       "Highlight only features found in the README.",
                       "Show requirements or installation steps when documented.",
                       "End with a practical check viewers can perform."]
        fact_check = ["Open the README and confirm cited features are still present.",
                      "Check installation and examples against the current version.",
                      "Verify licensing in the LICENSE file, not only metadata.",
                      "Do not claim the project was run, tested, or audited."]
    else:
        raise ValueError("language must be 'es' or 'en'")

    segments = [{"section": section, "seconds": seconds, "text": text}
                for section, seconds, text in sections]
    narration = " ".join(segment["text"] for segment in segments)
    return {
        "language": language, "title": title, "hook": hook, "context": context,
        "facts": {"primary_language": tech or None, "stars": stars,
                  "license_spdx": license_name, "topics": topics[:4]},
        "readme_insights": insights, "educational_value": educational,
        "closing": closing, "narration": narration, "segments": segments,
        "visual_plan": visual_plan, "fact_check": fact_check,
        "source_url": url, "disclaimer": disclaimer,
    }


def generate_bilingual(facts: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {"es": generate_script(facts, "es"), "en": generate_script(facts, "en")}


def render_markdown(script: dict[str, Any]) -> str:
    lines = [f"# {script['title']}", "", f"**Hook:** {script['hook']}", "",
             f"**Contexto:** {script['context']}", "",
             f"**Valor educativo:** {script['educational_value']}", "",
             "**Narración por segmentos:**", ""]
    for segment in script["segments"]:
        lines.append(f"- **{segment['seconds']} · {segment['section']}:** {segment['text']}")
    lines.extend(["", "**Plan visual:**", ""])
    lines.extend(f"- {item}" for item in script["visual_plan"])
    lines.extend(["", "**Verificación antes de publicar:**", ""])
    lines.extend(f"- [ ] {item}" for item in script["fact_check"])
    lines.extend(["", f"**Fuente:** {script['source_url']}", "", f"> {script['disclaimer']}", ""])
    return "\n".join(lines)
