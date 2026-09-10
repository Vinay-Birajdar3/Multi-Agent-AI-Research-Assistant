from workflow import run_research_pipeline


def test_run_research_pipeline_returns_expected_structure():
    result = run_research_pipeline("AI in healthcare in India", max_revisions=1)

    assert isinstance(result, dict)
    assert isinstance(result.get("plan", []), list)
    assert isinstance(result.get("sources", []), list)
    assert isinstance(result.get("execution_log", []), list)
    assert isinstance(result.get("metrics", {}), dict)
    assert result.get("report")
