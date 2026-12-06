import httpx

from research.web_research import WebResearchService


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_research_returns_wikipedia_and_crossref_evidence():
    def handler(request):
        if request.url.host == "en.wikipedia.org":
            return httpx.Response(200, json={"query": {"search": [
                {"title": "Benue State", "snippet": "A state in Nigeria."}
            ]}})
        return httpx.Response(200, json={"message": {"items": [
            {
                "title": ["Language diversity in Nigeria"],
                "DOI": "10.1234/example",
                "published": {"date-parts": [[2024, 2]]},
                "container-title": ["Journal of Linguistics"],
                "abstract": "<jats:p>A scholarly overview.</jats:p>",
            }
        ]}})

    with WebResearchService(_client(handler)) as service:
        result = service.research("languages in Benue")

    assert result["status"] == "completed"
    assert len(result["sources"]) == 2
    assert result["sources"][0]["source"] == "Wikipedia"
    assert result["sources"][1]["source"] == "Crossref"
    assert result["sources"][1]["url"] == "https://doi.org/10.1234/example"
    assert "<jats:" not in result["sources"][1]["excerpt"]
    assert "not proof" in result["summary"]


def test_research_reports_partial_source_failure():
    def handler(request):
        if request.url.host == "en.wikipedia.org":
            return httpx.Response(200, json={"query": {"search": [
                {"title": "Benue State", "snippet": "Reference excerpt."}
            ]}})
        return httpx.Response(503)

    with WebResearchService(_client(handler)) as service:
        result = service.research("Benue State")

    assert result["status"] == "partial"
    assert len(result["sources"]) == 1
    assert result["source_errors"][0]["source"] == "Crossref"


def test_research_reports_failure_when_all_sources_fail():
    def handler(request):
        return httpx.Response(503)

    with WebResearchService(_client(handler)) as service:
        result = service.research("Benue State")

    assert result["status"] == "failed"
    assert result["sources"] == []
    assert result["summary"].startswith("NOVA could not retrieve")


def test_research_rejects_blank_or_oversized_questions():
    with WebResearchService(_client(lambda request: httpx.Response(200))) as service:
        try:
            service.research("   ")
        except ValueError as exc:
            assert "question" in str(exc)
        else:
            raise AssertionError("Blank question should be rejected")
