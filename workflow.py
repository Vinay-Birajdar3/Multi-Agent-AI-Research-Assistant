from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import re
import time
from typing import Any, Callable, Dict, List, Optional

from langchain_core.callbacks.base import BaseCallbackHandler

from agents import build_planner_agent, llm, writer_chain
from tool import search_web, scrape_webpage


PLANNER_PROMPT = """
You are the Planner / Coordinator Agent for a multi-agent research system.

Your job is to create a practical execution plan for the user's research query.

Guidelines:
1. Break the query into exactly 4 independent research tasks.
2. Each task should be a short, specific research sub-question.
3. Prefer tasks that can be executed in parallel.
4. Include a mix of recent information, applications, benefits, challenges, statistics, and policy/regulatory topics when relevant.
5. Return only a numbered list.
6. Do not include any commentary outside the numbered list.

Research topic:
{topic}

Session context:
{session_context}
"""


FACT_CHECK_PROMPT = """
You are the Fact Checker / Verification Agent.

Task:
Review the report below and compare its claims against the trusted sources provided.
For every important claim, decide whether it is:
- Supported
- Partially Supported
- Unsupported

Return valid JSON only with this structure:
{{
  "overall_verdict": "string",
  "claims": [
    {{
      "claim": "string",
      "status": "Supported|Partially Supported|Unsupported",
      "evidence": ["source title or URL"],
      "notes": "string"
    }}
  ],
  "unsupported_claims": ["string"]
}}

Report:
{report}

Sources:
{sources}
"""


REVISION_PROMPT = """
You are the Writer Agent performing a revision.

Your task is to rewrite the report so that it stays useful and well-structured, but removes unsupported claims and incorporates only claims supported by the provided evidence.

Important instructions:
1. Keep the report clear, professional, and detailed.
2. Do not invent facts.
3. If a claim is unsupported, either remove it or soften it using careful wording like 'according to available evidence'.
4. Preserve the original high-level structure.
5. Include a brief section named 'Fact Verification Summary' that states which parts were verified and which were revised.
6. Keep the final content grounded in the research findings.

Original topic:
{topic}

Current report:
{report}

Fact checker findings:
{fact_check}

Research sources:
{sources}
"""


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _count_words(text: str) -> int:
    return len((text or "").split())


def _safe_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def _parse_json_block(content: str) -> Optional[Dict[str, Any]]:
    if not content:
        return None

    text = content.strip()

    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            return json.loads(candidate)
        except Exception:
            pass

    try:
        return json.loads(text)
    except Exception:
        return None


def _extract_plan(text: str) -> List[str]:
    if not text:
        return []

    lines = []
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if re.match(r"^\d+[\.)-]\s+", stripped):
            lines.append(re.sub(r"^\d+[\.)-]\s+", "", stripped))

    tasks = [task.strip() for task in lines if task.strip()]
    return tasks or [task.strip() for task in text.splitlines() if task.strip()]


def _format_sources(sources: List[Dict[str, Any]]) -> str:
    if not sources:
        return "No sources found."

    parts = []
    for index, source in enumerate(sources, start=1):
        title = source.get("title", "Untitled source")
        url = source.get("url", "")
        snippet = (source.get("content") or "")[:180]
        parts.append(f"[{index}] {title} - {url}\nSnippet: {snippet}")
    return "\n\n".join(parts)


def _prepare_history(session_context: Optional[List[str]]) -> str:
    if not session_context:
        return "No previous research context in this session."

    history_items = []
    for item in session_context[-5:]:
        history_items.append(f"- {item}")
    return "\n".join(history_items)


class UsageTrackingCallbackHandler(BaseCallbackHandler):
    def __init__(self):
        super().__init__()
        self.llm_calls = 0
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0

    def on_llm_start(self, serialized, prompts, **kwargs):
        self.llm_calls += 1

    def on_llm_end(self, response, **kwargs):
        usage = getattr(response, "usage_metadata", None)

        if usage is None:
            llm_output = getattr(response, "llm_output", {}) or {}
            usage = llm_output.get("token_usage") or {}

        if usage is None or not isinstance(usage, dict):
            try:
                generations = getattr(response, "generations", []) or []
                if generations:
                    message = generations[0].message
                    usage = getattr(message, "usage_metadata", None) or {}
            except Exception:
                usage = {}

        if not isinstance(usage, dict):
            return

        prompt_tokens = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
        total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))

        self.prompt_tokens += prompt_tokens
        self.completion_tokens += completion_tokens
        self.total_tokens += total_tokens

    def get_metrics(self) -> Dict[str, int]:
        return {
            "llm_calls": self.llm_calls,
            "input_tokens": self.prompt_tokens,
            "output_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
        }


def _apply_callback_metrics(state: Dict[str, Any], tracker: UsageTrackingCallbackHandler) -> None:
    state["metrics"]["llm_calls"] += tracker.llm_calls
    state["metrics"]["input_tokens"] += tracker.prompt_tokens
    state["metrics"]["output_tokens"] += tracker.completion_tokens
    state["metrics"]["total_tokens"] += tracker.total_tokens
    state["metrics"]["estimated_cost"] = round(
        state["metrics"]["total_tokens"] * 0.000002,
        6,
    )


def _update_metrics(state: Dict[str, Any], response: Any = None) -> None:
    state["metrics"]["llm_calls"] += 1

    metadata = getattr(response, "response_metadata", {}) or {}
    usage = metadata.get("usage", {}) or {}

    if isinstance(usage, dict):
        prompt_tokens = usage.get("prompt_tokens") or usage.get("input_tokens") or 0
        completion_tokens = usage.get("completion_tokens") or usage.get("output_tokens") or 0
        total_tokens = usage.get("total_tokens") or ((prompt_tokens or 0) + (completion_tokens or 0))
        state["metrics"]["input_tokens"] += int(prompt_tokens or 0)
        state["metrics"]["output_tokens"] += int(completion_tokens or 0)
        state["metrics"]["total_tokens"] += int(total_tokens or 0)

    content = _safe_text(response.content if hasattr(response, "content") else response)
    if content:
        state["metrics"]["estimated_characters"] += len(content)

    if state["metrics"]["total_tokens"]:
        state["metrics"]["estimated_cost"] = round(
            state["metrics"]["total_tokens"] * 0.000002,
            6,
        )


def _append_execution(state: Dict[str, Any], agent: str, status: str, error: Optional[str] = None, start_time: Optional[float] = None, end_time: Optional[float] = None):
    duration = None
    if start_time is not None and end_time is not None:
        duration = round(end_time - start_time, 2)

    state["execution_log"].append(
        {
            "agent": agent,
            "status": status,
            "started_at": _now_iso() if start_time is None else datetime.fromtimestamp(start_time).strftime("%Y-%m-%d %H:%M:%S"),
            "ended_at": _now_iso() if end_time is None else datetime.fromtimestamp(end_time).strftime("%Y-%m-%d %H:%M:%S"),
            "duration_seconds": duration,
            "error": error,
        }
    )


def _run_fact_checker(state: Dict[str, Any], report: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
    if llm is None:
        return {
            "overall_verdict": "No fact checker available because no LLM key was configured.",
            "claims": [],
            "unsupported_claims": [],
        }

    prompt = FACT_CHECK_PROMPT.format(
        report=report,
        sources=_format_sources(sources),
    )

    tracker = UsageTrackingCallbackHandler()
    response = llm.invoke(prompt, config={"callbacks": [tracker]})
    _apply_callback_metrics(state, tracker)
    parsed = _parse_json_block(_safe_text(response.content if hasattr(response, "content") else response))

    if not parsed:
        return {
            "overall_verdict": _safe_text(response.content if hasattr(response, "content") else response),
            "claims": [],
            "unsupported_claims": [],
        }

    parsed.setdefault("unsupported_claims", [])
    parsed.setdefault("claims", [])
    return parsed


def _evaluation_tokens(text: str) -> set:
    stop_words = {
        "about", "after", "also", "among", "and", "are", "based", "both", "can",
        "for", "from", "have", "into", "its", "more", "most", "than", "that",
        "the", "their", "them", "then", "there", "these", "this", "through",
        "using", "were", "what", "when", "where", "which", "with", "within",
    }
    return {
        token for token in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(token) > 2 and token not in stop_words
    }


def _score_ratio(numerator: int, denominator: int) -> Optional[float]:
    if denominator <= 0:
        return None
    return round(10 * numerator / denominator, 1)


def _run_evaluator(topic: str, report: str, fact_check: Dict[str, Any], plan: List[str], sources: List[Dict[str, Any]]) -> Dict[str, Any]:
    claims = fact_check.get("claims", []) if isinstance(fact_check, dict) else []
    status_counts = {"supported": 0, "partially supported": 0, "unsupported": 0}
    for claim in claims:
        status = str(claim.get("status", "")).strip().lower()
        if status in status_counts:
            status_counts[status] += 1

    claim_total = sum(status_counts.values())
    claim_weight = status_counts["supported"] + status_counts["partially supported"] * 0.5
    claim_score = round(10 * claim_weight / claim_total, 1) if claim_total else None

    report_body = re.split(r"(?im)^\s*#{1,6}\s*sources\b", report or "", maxsplit=1)[0]
    citation_numbers = [int(number) for number in re.findall(r"\[(\d+)\]", report_body)]
    valid_citations = sum(1 for number in citation_numbers if 1 <= number <= len(sources))
    citation_score = _score_ratio(valid_citations, len(citation_numbers))
    if not citation_numbers and sources:
        citation_score = 0.0

    topic_terms = _evaluation_tokens(topic)
    report_terms = _evaluation_tokens(report_body)
    covered_tasks = 0
    for task in plan:
        task_terms = _evaluation_tokens(task) - topic_terms
        if not task_terms:
            task_terms = _evaluation_tokens(task)
        matches = len(task_terms & report_terms)
        minimum_matches = min(2, len(task_terms))
        if task_terms and matches >= minimum_matches and matches / len(task_terms) >= 0.2:
            covered_tasks += 1
    plan_score = _score_ratio(covered_tasks, len(plan))

    section_patterns = {
        "In brief": r"(?im)^\s*#{1,6}\s*(?:in brief|executive brief|abstract)\b",
        "Key findings": r"(?im)^\s*#{1,6}\s*key findings\b",
        "Evidence and context": r"(?im)^\s*#{1,6}\s*evidence and context\b",
        "Limitations": r"(?im)^\s*#{1,6}\s*(?:limitations|gaps and limitations)\b",
    }
    present_sections = [name for name, pattern in section_patterns.items() if re.search(pattern, report or "")]
    section_score = _score_ratio(len(present_sections), len(section_patterns)) if report_body.strip() else None

    dimensions = {
        "Claim Support": claim_score,
        "Citation Integrity": citation_score,
        "Plan Coverage": plan_score,
        "Section Coverage": section_score,
    }
    available_scores = [score for score in dimensions.values() if score is not None]
    overall_score = round(sum(available_scores) / len(available_scores), 1) if available_scores else None

    summary = (
        f"{status_counts['supported']} of {claim_total} checked claims supported; "
        f"{valid_citations} of {len(citation_numbers)} inline citations resolve; "
        f"{covered_tasks} of {len(plan)} planned tasks covered; "
        f"{len(present_sections)} of {len(section_patterns)} brief sections present."
    )
    methodology = (
        "Deterministic evidence signals: claim support weights Supported=1, Partially Supported=0.5, "
        "Unsupported=0; citation integrity checks that inline [n] references point to returned sources; "
        "plan coverage uses keyword overlap; section coverage checks required headings. "
        "These signals are reproducible but are not a guarantee of factual truth."
    )

    return {
        **dimensions,
        "Overall Quality": overall_score,
        "summary": summary,
        "methodology": methodology,
        "signals": {
            "claims": {**status_counts, "total": claim_total},
            "citations": {"valid": valid_citations, "total": len(citation_numbers), "sources": len(sources)},
            "plan": {"covered": covered_tasks, "total": len(plan)},
            "sections": {"present": present_sections, "total": len(section_patterns)},
        },
    }


def _run_writer_with_context(topic: str, research: str, state: Dict[str, Any], fact_check: Optional[Dict[str, Any]] = None) -> str:
    if writer_chain is None:
        return "Writer is unavailable because the LLM provider is not configured."

    payload = {
        "topic": topic,
        "research": research,
    }

    if fact_check:
        payload["fact_check"] = json.dumps(fact_check, ensure_ascii=False)

    tracker = UsageTrackingCallbackHandler()
    response = writer_chain.invoke(payload, config={"callbacks": [tracker]})
    _apply_callback_metrics(state, tracker)
    return _safe_text(response)


def _search_task(query: str) -> List[Dict[str, Any]]:
    return search_web(query, max_results=5)


def _scrape_task(url: str) -> Dict[str, Any]:
    return scrape_webpage(url)


def _merge_sources(search_batches: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    unique_sources: Dict[str, Dict[str, Any]] = {}
    for batch in search_batches:
        for item in batch:
            url = (item or {}).get("url")
            if not url:
                continue
            if url not in unique_sources:
                unique_sources[url] = item

    return list(unique_sources.values())


def _build_research_context(sources: List[Dict[str, Any]], scraped_content: List[Dict[str, Any]]) -> str:
    parts = []
    for source in sources:
        url = source.get("url", "")
        matching = next((item for item in scraped_content if item.get("url") == url), None)
        text = matching.get("text", "") if matching else ""
        parts.append(f"Source: {source.get('title', 'Untitled')}\nURL: {url}\nSnippet: {source.get('content', '')}\nScraped content: {text[:2500]}\n")
    return "\n--------\n".join(parts)


def _extract_claims_from_report(report: str) -> List[str]:
    bullet_points = []
    for line in report.splitlines():
        stripped = line.strip()
        if stripped.startswith("- ") or stripped.startswith("*"):
            bullet_points.append(stripped[2:].strip())
    return bullet_points


def _emit_progress(
    progress_callback: Optional[Callable[[Dict[str, str]], None]],
    agent: str,
    status: str,
    message: str,
) -> None:
    if progress_callback:
        progress_callback({"agent": agent, "status": status, "message": message})


def run_research_pipeline(
    topic: str,
    session_context: Optional[List[str]] = None,
    max_revisions: int = 1,
    progress_callback: Optional[Callable[[Dict[str, str]], None]] = None,
) -> Dict[str, Any]:
    state: Dict[str, Any] = {
        "topic": topic,
        "plan": [],
        "search_results": [],
        "sources": [],
        "scraped_content": [],
        "report": "",
        "fact_check": {},
        "critic": "",
        "evaluation": {},
        "execution_log": [],
        "metrics": {
            "llm_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "estimated_cost": 0.0,
            "estimated_characters": 0,
            "agent_executions": 0,
            "total_research_time": 0.0,
        },
    }

    state["metrics"]["agent_executions"] = 0
    overall_start = time.time()

    planner = build_planner_agent()
    _emit_progress(progress_callback, "Planner Agent", "running", "Breaking the question into focused research tasks.")
    planner_start = time.time()
    state["metrics"]["agent_executions"] += 1

    session_history = _prepare_history(session_context)
    planner_tracker = UsageTrackingCallbackHandler()
    planner_response = planner(
        PLANNER_PROMPT.format(topic=topic, session_context=session_history),
        callbacks=[planner_tracker],
    ) if planner else "No planner available"

    if hasattr(planner_response, "content"):
        planner_text = planner_response.content
    else:
        planner_text = str(planner_response)

    _apply_callback_metrics(state, planner_tracker)
    _append_execution(state, "Planner Agent", "completed", None, planner_start, time.time())

    state["plan"] = _extract_plan(planner_text)
    if not state["plan"]:
        state["plan"] = [
            f"Find recent developments and evidence about {topic}",
            f"Find major applications, outcomes, and examples of {topic}",
            f"Find statistics and strongest supporting evidence for {topic}",
            f"Find limitations, risks, and open questions about {topic}",
        ]
    _emit_progress(progress_callback, "Planner Agent", "completed", f"Created {len(state['plan'])} research tasks.")

    parallel_search_queries = [f"{topic}: {task}" for task in state["plan"]]

    search_batches: List[List[Dict[str, Any]]] = []
    _emit_progress(progress_callback, "Search Agent", "running", f"Searching {len(parallel_search_queries)} research angles in parallel.")
    search_start = time.time()
    state["metrics"]["agent_executions"] += 1

    with ThreadPoolExecutor(max_workers=min(4, len(parallel_search_queries) or 1)) as executor:
        search_batches = list(executor.map(_search_task, parallel_search_queries))

    state["search_results"] = search_batches
    state["sources"] = _merge_sources(search_batches)[:10]
    _append_execution(state, "Search Agent", "completed", None, search_start, time.time())
    _emit_progress(progress_callback, "Search Agent", "completed", f"Collected {len(state['sources'])} unique sources.")

    top_sources = state["sources"][:6]
    reader_jobs = [source.get("url") for source in top_sources if source.get("url")]
    scraped_results: List[Dict[str, Any]] = []

    _emit_progress(progress_callback, "Reader Agent", "running", f"Reading up to {len(reader_jobs)} source pages.")
    reading_start = time.time()
    state["metrics"]["agent_executions"] += 1

    with ThreadPoolExecutor(max_workers=min(4, len(reader_jobs) or 1)) as executor:
        scraped_results = list(executor.map(_scrape_task, reader_jobs))

    state["scraped_content"] = [result for result in scraped_results if result.get("text")]
    _append_execution(state, "Reader Agent", "completed", None, reading_start, time.time())
    _emit_progress(progress_callback, "Reader Agent", "completed", f"Extracted content from {len(state['scraped_content'])} pages.")

    research_context = _build_research_context(state["sources"], state["scraped_content"])

    writer_start = time.time()
    _emit_progress(progress_callback, "Writer Agent", "running", "Synthesizing source material into the research brief.")
    state["metrics"]["agent_executions"] += 1
    report = _run_writer_with_context(topic, research_context, state)
    state["report"] = report
    _append_execution(state, "Writer Agent", "completed", None, writer_start, time.time())
    _emit_progress(progress_callback, "Writer Agent", "completed", "Drafted the research brief.")

    fact_check_start = time.time()
    _emit_progress(progress_callback, "Fact Checker Agent", "running", "Checking report claims against gathered sources.")
    state["metrics"]["agent_executions"] += 1
    state["fact_check"] = _run_fact_checker(state, report, state["sources"])
    _append_execution(state, "Fact Checker Agent", "completed", None, fact_check_start, time.time())
    _emit_progress(progress_callback, "Fact Checker Agent", "completed", f"Reviewed {len(state['fact_check'].get('claims', []))} claims.")

    if state["fact_check"].get("unsupported_claims"):
        attempts = 0
        while attempts < max_revisions:
            attempts += 1
            _emit_progress(progress_callback, "Writer Agent", "running", f"Revising the brief from verification feedback (attempt {attempts}).")
            revised_report = _run_writer_with_context(
                topic,
                research_context + "\n\nPrevious fact-check findings:\n" + json.dumps(state["fact_check"], ensure_ascii=False),
                state,
                state["fact_check"],
            )
            state["report"] = revised_report
            _emit_progress(progress_callback, "Writer Agent", "completed", "Updated the brief with verification feedback.")
            _emit_progress(progress_callback, "Fact Checker Agent", "running", "Rechecking the revised claims against sources.")
            state["fact_check"] = _run_fact_checker(state, revised_report, state["sources"])
            _emit_progress(progress_callback, "Fact Checker Agent", "completed", f"Rechecked {len(state['fact_check'].get('claims', []))} claims.")
            if not state["fact_check"].get("unsupported_claims"):
                break

        state["metrics"]["revision_attempts"] = attempts

    evaluation_start = time.time()
    _emit_progress(progress_callback, "Evidence Evaluator", "running", "Scoring claim support, citations, plan coverage, and brief structure.")
    state["metrics"]["agent_executions"] += 1
    state["evaluation"] = _run_evaluator(
        topic,
        state["report"],
        state["fact_check"],
        state["plan"],
        state["sources"],
    )
    state["critic"] = state["evaluation"]["summary"]
    _append_execution(state, "Evidence Evaluator", "completed", None, evaluation_start, time.time())
    _emit_progress(progress_callback, "Evidence Evaluator", "completed", "Evidence-based evaluation is ready.")

    state["major_claims"] = _extract_claims_from_report(state["report"])
    state["sources_summary"] = [
        {
            "title": source.get("title", "Untitled Source"),
            "url": source.get("url", ""),
            "snippet": source.get("content", "")[:180],
        }
        for source in state["sources"]
    ]

    state["metrics"]["total_research_time"] = round(time.time() - overall_start, 2)
    state["metrics"]["agent_executions"] = len(state["execution_log"])

    return state
