"""Select complete sourced news text without expanding truncated quotations."""
import re
import unicodedata


def complete_news_text(fact, evidence):
    statement = " ".join((fact.get("statement") or "").split())
    if not statement:
        return None
    if statement.endswith(("...", "…")):
        prefix = statement.rstrip(".… ").casefold()
        for eid in fact.get("evidence_ids", []):
            excerpt = " ".join((evidence.get(eid, {}).get("excerpt") or "").split())
            if excerpt.casefold().startswith(prefix) and not excerpt.endswith(("...", "…")):
                statement = excerpt
                break
        else:
            return None
    return None if news_quality_reason(statement) else statement


def normalized_news_text(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def news_quality_reason(text):
    """Reject identifiable extraction defects; missing dates alone are not a defect."""
    text = (text or "").strip()
    if not text:
        return "empty_text"
    if text.endswith(("...", "…")):
        return "truncated_excerpt"
    normalized = normalized_news_text(text)
    if re.fullmatch(r"(?:decouvrez|consultez|retrouvez) (?:notre|nos|toute notre|toutes nos) actualites?(?: ici)?", normalized):
        return "navigation_text"
    if normalized in ("notre actualite", "nos actualites", "lire la suite", "en savoir plus"):
        return "navigation_text"
    if normalized.endswith(("notre actualite", "nos actualites")):
        return "navigation_text"
    if re.search(r"nous sommes passes de l exploration a la production sur une periode de [0-9]+ ans", normalized):
        return "company_history"
    return None


def news_headline(text, limit=255):
    """Keep a whole-word headline; the complete statement remains in the summary."""
    if len(text) <= limit:
        return text
    return text[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
