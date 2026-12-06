"""Bounded, source-attributed research using public reference APIs.

Retrieved material is evidence for review, not automatically verified knowledge.
External text is treated as untrusted data and is never executed.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote

import httpx


USER_AGENT = "NOVA-Research-Lab/0.2 (educational research; contact: project maintainer)"
TIMEOUT = httpx.Timeout(8.0, connect=4.0)
MAX_QUERY_LENGTH = 240
MAX_RESULTS = 5


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        return re.sub(r"\\s+", " ", " ".join(self.parts)).strip()


def _plain_text(value: str | None) -> str:
    parser = _TextExtractor()
    parser.feed(value or "")
    return parser.text()


class WebResearchService:
    """Retrieve limited general and scholarly evidence from public APIs."""

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._owns_client = client is None
        self.client = client or httpx.Client(
            timeout=TIMEOUT,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            follow_redirects=False,
        )

    def __enter__(self) -> "WebResearchService":
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self.client.close()

    def _wikipedia(self, question: str, limit: int) -> list[dict[str, Any]]:
        response = self.client.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": question,
                "srlimit": limit,
                "format": "json",
                "utf8": 1,
            },
        )
        response.raise_for_status()
        payload = response.json()
        results = payload.get("query", {}).get("search", [])
        evidence = []
        for item in results[:limit]:
            title = str(item.get("title", "")).strip()
            if not title:
                continue
            evidence.append({
                "source": "Wikipedia",
                "source_type": "encyclopedia",
                "title": title,
                "url": "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"), safe="()"),
                "publisher": "Wikimedia Foundation",
                "excerpt": _plain_text(item.get("snippet", ""))[:1200],
                "published": None,
            })
        return evidence

    def _crossref(self, question: str, limit: int) -> list[dict[str, Any]]:
        response = self.client.get(
            "https://api.crossref.org/works",
            params={"query": question, "rows": limit, "select": "title,author,published,container-title,DOI,URL,abstract"},
        )
        response.raise_for_status()
        items = response.json().get("message", {}).get("items", [])
        evidence = []
        for item in items[:limit]:
            titles = item.get("title") or []
            title = str(titles[0]).strip() if titles else ""
            if not title:
                continue
            doi = str(item.get("DOI", "")).strip()
            url = "https://doi.org/" + quote(doi, safe="/") if doi else str(item.get("URL", ""))
            if not url.startswith("https://"):
                continue
            date_parts = (item.get("published") or {}).get("date-parts") or []
            published = "-".join(str(part) for part in date_parts[0]) if date_parts else None
            publisher = item.get("container-title") or []
            evidence.append({
                "source": "Crossref",
                "source_type": "scholarly_metadata",
                "title": title,
                "url": url,
                "publisher": str(publisher[0]) if publisher else "Publication details not supplied",
                "excerpt": _plain_text(item.get("abstract", ""))[:1200],
                "published": published,
                "doi": doi or None,
            })
        return evidence

    def research(self, question: str, max_results: int = 5) -> dict[str, Any]:
        question = question.strip()
        if not question or len(question) > MAX_QUERY_LENGTH:
            raise ValueError(f"question must contain 1 to {MAX_QUERY_LENGTH} characters")
        if not 1 <= max_results <= MAX_RESULTS:
            raise ValueError(f"max_results must be between 1 and {MAX_RESULTS}")

        sources: list[dict[str, Any]] = []
        errors: list[dict[str, str]] = []
        for name, lookup in (("Wikipedia", self._wikipedia), ("Crossref", self._crossref)):
            try:
                sources.extend(lookup(question, max_results))
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                errors.append({
                    "source": name,
                    "error": "The source could not be reached or returned an invalid response.",
                    "detail": exc.__class__.__name__,
                })

        status = "completed" if sources and not errors else "partial" if sources else "failed"
        if sources:
            summary = (
                f"NOVA retrieved {len(sources)} source record(s) for review. "
                "These records are leads, not proof that the claims are correct. "
                "Compare the original sources, publication dates, methods, and independent evidence "
                "before accepting a conclusion."
            )
        else:
            summary = "NOVA could not retrieve evidence from the configured sources. No conclusion was produced."

        return {
            "status": status,
            "question": question,
            "summary": summary,
            "sources": sources,
            "source_errors": errors,
            "limitations": [
                "Search-result excerpts and publication metadata may be incomplete.",
                "Wikipedia is a starting reference, not an authoritative source for every claim.",
                "Crossref indexes scholarly publication metadata; a record does not mean its findings were independently verified.",
                "NOVA does not currently synthesize evidence with an AI model or automatically update verified knowledge.",
                "External source content is untrusted and is displayed only as text.",
            ],
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
        }


def research_question(question: str, max_results: int = 5) -> dict[str, Any]:
    """Convenience entry point with a short-lived HTTP client."""
    with WebResearchService() as service:
        return service.research(question, max_results)
