const { useState } = React;

const starterQuestions = [
  "How are cities redesigning for extreme heat?",
  "What is changing in long-duration energy storage?",
  "How is AI changing clinical diagnostics?",
];

const tabs = [
  { id: "report", label: "The brief", icon: "file-text" },
  { id: "sources", label: "Sources", icon: "library" },
  { id: "verification", label: "Verification", icon: "badge-check" },
  { id: "evaluation", label: "Evaluation", icon: "clipboard-check" },
];

function Icon({ name, size = 17 }) {
  const iconNames = {
    "triangle-alert": "AlertTriangle",
  };
  const iconName = iconNames[name] || name.replace(/(^|-)([a-z])/g, (_, separator, letter) => letter.toUpperCase());
  const iconNode = window.lucide?.[iconName];
  if (!iconNode) return null;

  const renderNode = ([tag, attributes, children = []], index) => {
    const props = Object.fromEntries(Object.entries(attributes).map(([key, value]) => [
      key.replace(/-([a-z])/g, (_, letter) => letter.toUpperCase()), value,
    ]));
    if (tag === "svg") {
      props.width = size;
      props.height = size;
      props["aria-hidden"] = true;
    }
    return React.createElement(tag, { ...props, key: index }, ...children.map(renderNode));
  };

  return renderNode(iconNode, name);
}

function readHistory() {
  try {
    return JSON.parse(localStorage.getItem("fieldwork-history") || "[]");
  } catch {
    return [];
  }
}

function formatNumber(value) {
  return new Intl.NumberFormat("en-US").format(Number(value) || 0);
}

function formatScore(value) {
  return value === null || value === undefined || !Number.isFinite(Number(value))
    ? "N/A"
    : Number(value).toFixed(1);
}

async function consumeResearchStream(response, onProgress) {
  if (!response.body) throw new Error("The research server did not start a progress stream.");

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let result = null;
  let streamError = null;

  function consumeBlock(block) {
    const lines = block.split(/\r?\n/);
    const eventName = lines.find((line) => line.startsWith("event:"))?.slice(6).trim();
    const data = lines.filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trim()).join("\n");
    if (!data) return;

    const payload = JSON.parse(data);
    if (eventName === "progress") onProgress(payload);
    if (eventName === "result") result = payload;
    if (eventName === "error") streamError = payload.error || "The research run failed.";
  }

  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
    let boundary;
    while ((boundary = buffer.match(/\r?\n\r?\n/))) {
      const index = boundary.index;
      consumeBlock(buffer.slice(0, index));
      buffer = buffer.slice(index + boundary[0].length);
    }
    if (done) break;
  }

  if (buffer.trim()) consumeBlock(buffer);
  if (streamError) throw new Error(streamError);
  if (!result) throw new Error("The research stream ended before returning a final report.");
  return result;
}

function extractBriefLead(report) {
  const match = (report || "").match(/(?:^|\n)#{1,6}\s*(?:in brief|executive brief|abstract)\s*\n+([\s\S]*?)(?=\n#{1,6}\s|\s*$)/i);
  return match?.[1].trim() || "";
}

function removeBriefLead(report) {
  return (report || "").replace(/(?:^|\n)#{1,6}\s*(?:in brief|executive brief|abstract)\s*\n+[\s\S]*?(?=\n#{1,6}\s|\s*$)/i, "\n");
}

function reportBlocks(report, sources = []) {
  const lines = (report || "No report was returned.").split("\n");
  return lines.map((line, index) => {
    const text = line.trim();
    if (!text) return <div className="report-space" key={index} />;
    if (text.startsWith("### ")) return <h3 key={index}>{text.slice(4)}</h3>;
    if (text.startsWith("## ")) return <h2 key={index}>{text.slice(3)}</h2>;
    if (text.startsWith("# ")) return <h2 key={index}>{text.slice(2)}</h2>;
    if (/^[-*]\s/.test(text)) return <p className="report-bullet" key={index}>{renderInline(text.slice(2), sources)}</p>;
    if (/^\d+[.)]\s/.test(text)) return <p className="report-bullet" key={index}>{renderInline(text, sources)}</p>;
    return <p key={index}>{renderInline(text, sources)}</p>;
  });
}

function renderInline(text, sources) {
  return text.split(/(\[\d+\]|\*\*[^*]+\*\*|\*[^*]+\*)/g).map((part, index) => {
    const citation = part.match(/^\[(\d+)\]$/);
    if (citation) {
      const source = sources[Number(citation[1]) - 1];
      return source?.url
        ? <a className="citation-link" href={source.url} target="_blank" rel="noreferrer" key={index}>{part}</a>
        : <sup className="citation-missing" key={index}>{part}</sup>;
    }
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={index}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("*") && part.endsWith("*")) return <em key={index}>{part.slice(1, -1)}</em>;
    return part;
  });
}

function App() {
  const [topic, setTopic] = useState("");
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState(readHistory);
  const [activeTab, setActiveTab] = useState("report");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [agentProgress, setAgentProgress] = useState([]);

  async function runResearch(event) {
    event.preventDefault();
    const question = topic.trim();
    if (!question || loading) return;

    setLoading(true);
    setError("");
    setAgentProgress([]);
    try {
      const response = await fetch("/api/research", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic: question,
          session_context: history.map((item) => `Completed research on: ${item.topic}`),
        }),
      });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || "The research run could not be completed.");
      }
      const data = await consumeResearchStream(response, (update) => {
        setAgentProgress((current) => {
          const index = current.findIndex((item) => item.agent === update.agent);
          if (index < 0) return [...current, update];
          const next = [...current];
          next[index] = update;
          return next;
        });
      });

      setResult(data);
      setActiveTab("report");
      const nextHistory = [
        { topic: question, result: data, createdAt: new Date().toISOString() },
        ...history.filter((item) => item.topic !== question),
      ].slice(0, 5);
      setHistory(nextHistory);
      localStorage.setItem("fieldwork-history", JSON.stringify(nextHistory));
    } catch (requestError) {
      setError(requestError.message || "Could not reach the research server.");
    } finally {
      setLoading(false);
    }
  }

  function downloadReport(format) {
    if (!result) return;
    const lines = [
      `# Research brief: ${result.topic || topic}`,
      "",
      "## Research plan",
      ...(result.plan || []).map((item, index) => `${index + 1}. ${item}`),
      "",
      "## Report",
      result.report || "",
      "",
      "## Sources",
      ...(result.sources_summary || []).map((source) => `- [${source.title}](${source.url})\n  ${source.snippet || ""}`),
      "",
      "## Verification",
      result.fact_check?.overall_verdict || "No verification summary was returned.",
      "",
      "## Evaluation",
      JSON.stringify(result.evaluation || {}, null, 2),
    ];
    const content = lines.join("\n");
    const blob = new Blob([format === "txt" ? content.replace(/[#*]/g, "") : content], {
      type: format === "txt" ? "text/plain" : "text/markdown",
    });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `fieldwork-${(result.topic || topic).toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}.${format}`;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  function openHistory(item) {
    setTopic(item.topic);
    setResult(item.result);
    setActiveTab("report");
    setError("");
  }

  const evaluation = result?.evaluation || {};
  const activeAgent = [...agentProgress].reverse().find((item) => item.status === "running") || agentProgress[agentProgress.length - 1];
  const scores = [
    ["Claim support", evaluation["Claim Support"]],
    ["Citation integrity", evaluation["Citation Integrity"]],
    ["Plan coverage", evaluation["Plan Coverage"]],
    ["Section coverage", evaluation["Section Coverage"]],
  ];
  const signals = evaluation.signals || {};
  const claimSignals = signals.claims || {};
  const citationSignals = signals.citations || {};
  const planSignals = signals.plan || {};
  const sectionSignals = signals.sections || {};
  const evaluationDetails = [
    {
      label: "Claim support",
      score: evaluation["Claim Support"],
      detail: claimSignals.total
        ? `${claimSignals.supported || 0} supported, ${claimSignals["partially supported"] || 0} partially supported, ${claimSignals.unsupported || 0} unsupported.`
        : "No structured claim labels were returned by the fact checker.",
    },
    {
      label: "Citation integrity",
      score: evaluation["Citation Integrity"],
      detail: `${citationSignals.valid || 0} of ${citationSignals.total || 0} inline citations resolve to ${citationSignals.sources || 0} gathered sources.`,
    },
    {
      label: "Plan coverage",
      score: evaluation["Plan Coverage"],
      detail: `${planSignals.covered || 0} of ${planSignals.total || 0} planned research questions have matching terms in the report.`,
    },
    {
      label: "Section coverage",
      score: evaluation["Section Coverage"],
      detail: `${sectionSignals.present?.length || 0} of ${sectionSignals.total || 0} required brief sections were detected.`,
    },
  ];

  return (
    <div className="app-shell">
      <aside className="rail">
        <a className="brand" href="/" onClick={(event) => { event.preventDefault(); setResult(null); setTopic(""); }}>
          <span className="brand-mark"><Icon name="orbit" size={21} /></span>
          <span><strong>fieldwork</strong><small>AI RESEARCH STUDIO</small></span>
        </a>

        <div className="rail-section-label">WORKSPACE</div>
        <button className={`rail-link ${!result ? "is-active" : ""}`} onClick={() => { setResult(null); setError(""); }}>
          <Icon name="scan-search" /><span>Research desk</span><span className="rail-key">01</span>
        </button>
        <div className="rail-section-label history-label">RECENT BRIEFS</div>
        <div className="history-list">
          {history.length ? history.map((item, index) => (
            <button className="history-link" key={`${item.topic}-${index}`} title={item.topic} onClick={() => openHistory(item)}>
              <span className="history-dot" /><span>{item.topic}</span>
            </button>
          )) : <p className="history-empty">Your recent work will live here.</p>}
        </div>

        <div className="rail-bottom">
          <div className="system-status"><span className="status-dot" /><span>Research engine ready</span></div>
          <div className="rail-footnote">PLANNER / SEARCH / READER<br />WRITER / VERIFY / EVALUATE</div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>FIELDWORK</span><span className="breadcrumb-slash">/</span><span>{result ? "YOUR BRIEF" : "RESEARCH DESK"}</span></div>
          <div className="topbar-right"><span className="live-dot" /> LOCAL WORKSPACE <span className="topbar-divider" /> <span className="date-stamp">VOL. 01 / 2026</span></div>
        </header>

        <div className="content-wrap">
          {!result && (
            <>
              <section className="feature-banner">
                <div className="feature-copy">
                  <div className="eyebrow"><span className="eyebrow-line" /> THE EVIDENCE-FIRST RESEARCH DESK</div>
                  <h1>Follow<br /><em>the evidence.</em></h1>
                  <p>Start with a question. Leave with a grounded brief.</p>
                </div>
                <div className="feature-caption"><span>01 / OPEN INQUIRY</span><span>FIELD NOTES, NOT HOT TAKES</span></div>
              </section>

              <section className="composer-section" aria-label="Start research">
                <div className="section-heading"><div><span className="section-index">01</span><h2>What are we looking into?</h2></div><span className="character-count">{topic.length}/500</span></div>
                <form className="research-form" onSubmit={runResearch}>
                  <textarea
                    aria-label="Research question"
                    maxLength={500}
                    placeholder="Ask a specific, open-ended question..."
                    value={topic}
                    onChange={(event) => setTopic(event.target.value)}
                    onKeyDown={(event) => { if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) runResearch(event); }}
                    rows={3}
                  />
                  <div className="form-footer"><span className="form-hint"><Icon name="corner-down-left" size={14} /> CTRL + ENTER TO RUN</span>
                    <button className="run-button" type="submit" disabled={loading || !topic.trim()}>
                      {loading ? <><span className="button-spinner" /> Working</> : <>Build research brief <Icon name="arrow-up-right" size={16} /></>}
                    </button>
                  </div>
                </form>
                {error && <div className="error-message" role="alert"><Icon name="triangle-alert" />{error}</div>}
                {loading && <div className="progress-note">
                  <div className="progress-summary"><span className="progress-pulse" /><div><strong>{activeAgent?.agent || "Starting research"}</strong><span>{activeAgent?.message || "Preparing the research workflow."}</span></div></div>
                  {agentProgress.length > 0 && <ol className="agent-tracker">{agentProgress.map((item) => <li className={`agent-step is-${item.status}`} key={item.agent}><span className="agent-step-mark">{item.status === "completed" ? <Icon name="check" size={13} /> : <span className="agent-step-pulse" />}</span><div className="agent-step-copy"><strong>{item.agent}</strong><span>{item.message}</span></div><span className="agent-step-status">{item.status === "completed" ? "DONE" : "ACTIVE"}</span></li>)}</ol>}
                </div>}
                <div className="suggestions"><span className="suggestions-label">A FEW STARTING POINTS</span>{starterQuestions.map((question) => <button key={question} onClick={() => setTopic(question)}>{question}<Icon name="arrow-up-right" size={13} /></button>)}</div>
              </section>

              <section className="method-strip" aria-label="Research workflow">
                <div><span>01</span><strong>Find</strong><small>Parallel web search</small></div>
                <div><span>02</span><strong>Read</strong><small>Source extraction</small></div>
                <div><span>03</span><strong>Synthesize</strong><small>Citation-aware writing</small></div>
                <div><span>04</span><strong>Verify</strong><small>Claim review</small></div>
              </section>
            </>
          )}

          {result && (
            <section className="results-view">
              <div className="results-heading">
                <div><div className="eyebrow"><span className="eyebrow-line" /> RESEARCH BRIEF / COMPLETE</div><h1>{result.topic || topic}</h1></div>
                <div className="export-menu"><button className="export-button" onClick={() => downloadReport("md")}><Icon name="download" size={16} /> Export brief</button><button className="icon-button" title="Download plain text" aria-label="Download plain text" onClick={() => downloadReport("txt")}><Icon name="file-down" /></button></div>
              </div>

              <div className="score-strip">
                <div className="score-lead"><span>QUALITY INDEX</span><strong>{formatScore(evaluation["Overall Quality"])}{evaluation["Overall Quality"] != null && <small> / 10</small>}</strong></div>
                {scores.map(([label, value]) => <div className="score-item" key={label}><span>{label}</span><strong>{formatScore(value)}{value != null && <small> / 10</small>}</strong></div>)}
              </div>
              <p className="evaluation-method"><Icon name="badge-info" size={14} />{evaluation.methodology || "Scores are unavailable until evidence is collected."}</p>

              <div className="result-toolbar">
                <div className="tab-list" role="tablist">{tabs.map((tab) => <button role="tab" aria-selected={activeTab === tab.id} className={activeTab === tab.id ? "tab is-selected" : "tab"} key={tab.id} onClick={() => setActiveTab(tab.id)}><Icon name={tab.icon} size={16} />{tab.label}<span>{tab.id === "sources" ? (result.sources_summary || []).length : tab.id === "verification" ? (result.fact_check?.claims || []).length : ""}</span></button>)}</div>
                <span className="run-time"><Icon name="timer" size={14} /> {result.metrics?.total_research_time || 0}s</span>
              </div>

              {activeTab === "report" && <div className="report-layout">
                <article className="report-content"><div className="report-meta"><span>FIELDWORK / SYNTHESIS</span><span>{formatNumber(result.metrics?.total_tokens)} TOKENS</span></div>{extractBriefLead(result.report) && <div className="brief-lede"><span>IN BRIEF</span><p>{renderInline(extractBriefLead(result.report), result.sources_summary || [])}</p></div>}<div className="report-prose">{reportBlocks(removeBriefLead(result.report), result.sources_summary || [])}</div></article>
                <aside className="brief-sidebar"><div className="side-block"><span className="side-label">THE QUESTION</span><p>{result.topic || topic}</p></div><div className="side-block"><span className="side-label">RESEARCH PLAN</span><ol className="plan-list">{(result.plan || []).map((item, index) => <li key={index}><span>{String(index + 1).padStart(2, "0")}</span>{item}</li>)}</ol></div><div className="side-block"><span className="side-label">EVALUATOR'S NOTE</span><p className="evaluation-note">{evaluation.summary || "No evaluator summary was returned."}</p></div><div className="usage-note"><Icon name="activity" size={15} /><span>{result.metrics?.llm_calls || 0} model calls <i>/</i> ${Number(result.metrics?.estimated_cost || 0).toFixed(4)} estimated</span></div></aside>
              </div>}

              {activeTab === "sources" && <div className="sources-view"><div className="tab-intro"><span className="section-index">02</span><div><h2>Source ledger</h2><p>Material gathered for this brief. Open any source to inspect it directly.</p></div></div>{result.sources_summary?.length ? <div className="source-list">{result.sources_summary.map((source, index) => <a className="source-row" href={source.url} target="_blank" rel="noreferrer" key={`${source.url}-${index}`}><span className="source-number">{String(index + 1).padStart(2, "0")}</span><div className="source-copy"><strong>{source.title || "Untitled source"}</strong><p>{source.snippet || "No preview available."}</p><span>{source.url}</span></div><Icon name="arrow-up-right" size={17} /></a>)}</div> : <p className="empty-state">No sources were returned for this research run.</p>}</div>}

              {activeTab === "verification" && <div className="verification-view"><div className="tab-intro"><span className="section-index">03</span><div><h2>Claim check</h2><p>{result.fact_check?.overall_verdict || "No overall verdict was returned."}</p></div></div>{result.fact_check?.claims?.length ? <div className="claim-list">{result.fact_check.claims.map((claim, index) => <article className="claim-row" key={index}><div className="claim-status"><span className={`verdict verdict-${(claim.status || "unknown").toLowerCase().replaceAll(" ", "-")}`}>{claim.status || "Unrated"}</span><span>CLAIM {String(index + 1).padStart(2, "0")}</span></div><h3>{claim.claim}</h3><p>{claim.notes || "No additional notes."}</p>{claim.evidence?.length > 0 && <div className="claim-evidence">EVIDENCE: {claim.evidence.join(" / ")}</div>}</article>)}</div> : <p className="empty-state">No claim-level verification was returned.</p>}{result.fact_check?.unsupported_claims?.length > 0 && <div className="unsupported-note"><strong>Needs another look</strong>{result.fact_check.unsupported_claims.map((claim, index) => <p key={index}>{claim}</p>)}</div>}</div>}

              {activeTab === "evaluation" && <div className="evaluation-view">
                <div className="tab-intro"><span className="section-index">04</span><div><h2>Evaluation details</h2><p>{evaluation.summary || "No evaluation summary was returned."}</p></div></div>
                <div className="evaluation-grid">{evaluationDetails.map((item) => <article className="evaluation-card" key={item.label}><div className="evaluation-card-head"><span>{item.label}</span><strong>{formatScore(item.score)}{item.score != null && <small> / 10</small>}</strong></div><p>{item.detail}</p><div className="evaluation-meter"><span style={{ width: item.score == null ? "0%" : `${Math.max(0, Math.min(10, Number(item.score))) * 10}%` }} /></div></article>)}</div>
                <div className="evaluation-total"><span>COMPOSITE QUALITY INDEX</span><strong>{formatScore(evaluation["Overall Quality"])}{evaluation["Overall Quality"] != null && <small> / 10</small>}</strong><p>Mean of the available evidence signals above. A missing signal is excluded rather than treated as zero.</p></div>
                <div className="evaluation-method-card"><Icon name="badge-info" size={17} /><div><strong>How to read these scores</strong><p>{evaluation.methodology || "Scores are unavailable until evidence is collected."}</p></div></div>
              </div>}

              <footer className="results-footer"><span>FIELDWORK / RESEARCH STUDIO</span><span>{result.execution_log?.length || 0} AGENT EVENTS <i>/</i> {formatNumber(result.metrics?.total_tokens)} TOKENS</span></footer>
            </section>
          )}
        </div>
      </main>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);