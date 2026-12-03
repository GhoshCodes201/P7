from ingest.wikivoyage import normalize_page, summarize


def test_summarize_skips_headings() -> None:
    text = "== Understand ==\n\nDelhi is India's capital.\n\nMore text."
    assert summarize(text) == "Delhi is India's capital."


def test_summarize_empty() -> None:
    assert summarize("") == ""


def test_normalize_page() -> None:
    page = {
        "pageid": 123,
        "title": "Delhi",
        "fullurl": "https://en.wikivoyage.org/wiki/Delhi",
        "extract": "Delhi is India's capital.",
        "revisions": [{"revid": 999}],
    }
    normalized = normalize_page(page, "en")
    assert normalized is not None
    assert normalized["page_id"] == 123
    assert normalized["source"] == "wikivoyage"
    assert normalized["revision"] == 999
    assert normalized["summary"] == "Delhi is India's capital."


def test_normalize_missing_page() -> None:
    assert normalize_page({"title": "Missing", "missing": True}, "en") is None
