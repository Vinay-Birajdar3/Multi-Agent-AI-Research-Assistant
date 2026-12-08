from workflow import _run_evaluator


def test_evaluator_scores_claims_citations_plan_and_sections_from_evidence():
    result = _run_evaluator(
        topic="AI in healthcare",
        report=(
            "## In Brief\nAI healthcare diagnosis evidence.\n"
            "## Key Findings\nHospitals use clinical diagnosis tools [1].\n"
            "## Evidence and Context\nClinical outcomes vary [1].\n"
            "## Limitations\nMore clinical trials are needed.\n"
            "## Sources\n[1] Study"
        ),
        fact_check={"claims": [
            {"status": "Supported"},
            {"status": "Partially Supported"},
            {"status": "Unsupported"},
        ]},
        plan=["Compare hospital diagnosis tools", "Review policy funding"],
        sources=[{"title": "Clinical study", "url": "https://example.com/study"}],
    )

    assert result["Claim Support"] == 5.0
    assert result["Citation Integrity"] == 10.0
    assert result["Plan Coverage"] == 5.0
    assert result["Section Coverage"] == 10.0
    assert result["Overall Quality"] == 7.5
    assert result["signals"]["citations"] == {"valid": 2, "total": 2, "sources": 1}
    assert "not a guarantee of factual truth" in result["methodology"]


def test_evaluator_marks_unavailable_claim_and_citation_signals_as_not_applicable():
    result = _run_evaluator(
        topic="A topic",
        report="",
        fact_check={"claims": []},
        plan=[],
        sources=[],
    )

    assert result["Claim Support"] is None
    assert result["Citation Integrity"] is None
    assert result["Plan Coverage"] is None
    assert result["Section Coverage"] is None
    assert result["Overall Quality"] is None