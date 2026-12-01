"""Generate educational, fact-grounded bilingual scripts from repository data."""
from __future__ import annotations

import re
from typing import Any


def _clean(value: str) -> str:
    value = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", value or "")
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"<[^>]+>", "", value)
    return re.sub(r"\s+", " ", value).strip()


def _readme_signal(value: str, limit: int = 240) -> str:
    """Extract descriptive README sentences while filtering legal boilerplate."""
    boilerplate = (
        "licensed to the apache software foundation",
        "contributor license agreement",
        "copyright",
        "all rights reserved",
        "see the notice file",
        "apache license",
        "under the terms of",
        "redistribution and use",
        "distributed with this work",
        "additional information regarding copyright",
        "you may not use this file",
        "except in compliance with the license",
        "license text",
        "terms and conditions for use, reproduction, and distribution",
    )
    candidates = []
    for raw in (value or "").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "!", "|", "<")):
            continue
        line = re.sub(r"^[-*+]\\s+", "", line)
        line = _clean(line)
        if not line or line.startswith(("http://", "https://")):
            continue

        # License notices are often pasted as one long paragraph. Filter
        # sentence-by-sentence so a useful project description after them survives.
        for sentence in re.split(r"(?<=[.!?])\\s+", line):
            sentence = sentence.strip()
            lowered = sentence.lower()
            if sentence and not any(term in lowered for term in boilerplate):
                candidates.append(sentence)

    text = _clean(" ".join(candidates))
    if len(text) <= limit:
        return text

    sentence = re.match(rf"^(.{{1,{limit}}}?[.!?])(?:\\s|$)", text)
    if sentence:
        return sentence.group(1)
    clipped = text[:limit]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(" ,;:-")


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
    readme_signal = _readme_signal(facts.get("readme_excerpt") or "")

    if language == "es":
        project_line = description or "La descripción pública del repositorio no permite resumir todavía su propósito con precisión."
        hook = (
            f"¿Qué hay detrás de {name}? Vamos a descubrir qué propone este proyecto "
            "y por qué podría interesarte."
        )
        context = f"En su descripción de GitHub, el proyecto se presenta así: {project_line}"
        if readme_signal:
            context += f" En el README también encontramos esta pista: {readme_signal}"
        tech_line = f"El lenguaje principal registrado por GitHub es {tech}." if tech else "GitHub no especifica un lenguaje principal."
        stats_line = f"El repositorio registra {_format_stars(stars, language)} estrellas en GitHub; esta cifra puede cambiar."
        license_line = (
            f"Los metadatos indican la licencia {license_name}."
            if license_name and license_name != "NOASSERTION"
            else "GitHub no muestra una licencia SPDX identificable en los metadatos consultados."
        )
        value = (
            "Si estás aprendiendo tecnología, úsalo como punto de partida: revisa su documentación, "
            "identifica qué problema intenta resolver y comprueba qué requisitos y ejemplos ofrece."
        )
        if topics_text:
            value += f" Sus temas de GitHub incluyen: {topics_text}."
        closing = "Explora el repositorio y su documentación desde el enlace. Sigue AUTOMATION LAB para aprender con proyectos reales."
        title = f"{name}: qué es y por qué explorarlo"
        disclaimer = (
            "Guion elaborado a partir de metadatos públicos de GitHub y una extracción limitada del README. "
            "No implica que el código se haya ejecutado, probado ni auditado."
        )
        visual_plan = [
            "Mostrar el nombre del repositorio y su página de GitHub.",
            "Resaltar la descripción pública y, si existe, una frase descriptiva del README.",
            "Mostrar el lenguaje principal y el contador de estrellas como datos sujetos a cambio.",
            "Cerrar con una lista visual: documentación, requisitos y ejemplos por revisar."
        ]
        segments = [
            {"section": "Hook", "seconds": "0-5", "text": hook},
            {"section": "Contexto", "seconds": "5-18", "text": context},
            {"section": "Datos", "seconds": "18-27", "text": f"{tech_line} {stats_line} {license_line}"},
            {"section": "Valor educativo", "seconds": "27-42", "text": value},
            {"section": "Cierre", "seconds": "42-50", "text": closing},
        ]
        fact_check = [
            "Confirmar que la descripción y el README siguen vigentes.",
            "Actualizar estrellas antes de publicar; son una cifra variable.",
            "Abrir el archivo LICENSE y comprobar los términos antes de hacer afirmaciones legales.",
            "No afirmar que una función funciona sin probarla o citar documentación específica."
        ]
    elif language == "en":
        project_line = description or "The public repository description is not enough to summarize its purpose accurately yet."
        hook = f"What is behind {name}? Let's look at what this project sets out to do and why it may be worth exploring."
        context = f"On GitHub, the project describes itself this way: {project_line}"
        if readme_signal:
            context += f" The README offers another clue: {readme_signal}"
        tech_line = f"GitHub lists {tech} as its primary language." if tech else "GitHub does not specify a primary language."
        stats_line = f"The repository has {_format_stars(stars, language)} GitHub stars; this number can change."
        license_line = (
            f"The metadata identifies the license as {license_name}."
            if license_name and license_name != "NOASSERTION"
            else "GitHub metadata does not identify an SPDX license."
        )
        value = (
            "If you are learning technology, use it as a starting point: read the documentation, "
            "identify the problem it aims to solve, and check its requirements and examples."
        )
        if topics_text:
            value += f" Its GitHub topics include: {topics_text}."
        closing = "Explore the repository and its documentation using the link. Follow AUTOMATION LAB to learn from real projects."
        title = f"{name}: what it is and why explore it"
        disclaimer = (
            "Script based on public GitHub metadata and a limited README extraction. "
            "It does not mean the code has been run, tested, or audited."
        )
        visual_plan = [
            "Show the repository name and its GitHub page.",
            "Highlight the public description and, if available, a descriptive README sentence.",
            "Show the primary language and star count as changeable data.",
            "End with a visual checklist: documentation, requirements, and examples to review."
        ]
        segments = [
            {"section": "Hook", "seconds": "0-5", "text": hook},
            {"section": "Context", "seconds": "5-18", "text": context},
            {"section": "Facts", "seconds": "18-27", "text": f"{tech_line} {stats_line} {license_line}"},
            {"section": "Learning value", "seconds": "27-42", "text": value},
            {"section": "Closing", "seconds": "42-50", "text": closing},
        ]
        fact_check = [
            "Confirm the description and README are still current.",
            "Refresh the star count before publishing; it changes over time.",
            "Open the LICENSE file and verify its terms before making legal claims.",
            "Do not claim a feature works unless it has been tested or supported by specific documentation."
        ]
    else:
        raise ValueError("language must be 'es' or 'en'")

    narration = " ".join(segment["text"] for segment in segments)
    return {
        "language": language,
        "title": title,
        "hook": hook,
        "context": context,
        "facts": {"primary_language": tech or None, "stars": stars, "license_spdx": license_name, "topics": topics[:4]},
        "educational_value": value,
        "closing": closing,
        "narration": narration,
        "segments": segments,
        "visual_plan": visual_plan,
        "fact_check": fact_check,
        "source_url": url,
        "disclaimer": disclaimer,
    }


def generate_bilingual(facts: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {"es": generate_script(facts, "es"), "en": generate_script(facts, "en")}


def render_markdown(script: dict[str, Any]) -> str:
    """Render a complete editorial brief suitable for review before video production."""
    lines = [
        f"# {script['title']}",
        "",
        f"**Hook:** {script['hook']}",
        "",
        f"**Contexto:** {script['context']}",
        "",
        f"**Valor educativo:** {script['educational_value']}",
        "",
        "**Narración por segmentos:**",
        "",
    ]
    for segment in script["segments"]:
        lines.extend([f"- **{segment['seconds']} · {segment['section']}:** {segment['text']}"])
    lines.extend(["", "**Plan visual:**", ""])
    lines.extend(f"- {item}" for item in script["visual_plan"])
    lines.extend(["", "**Verificación antes de publicar:**", ""])
    lines.extend(f"- [ ] {item}" for item in script["fact_check"])
    lines.extend(["", f"**Fuente:** {script['source_url']}", "", f"> {script['disclaimer']}", ""])
    return "\n".join(lines)
