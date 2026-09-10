import json
import streamlit as st
from workflow import run_research_pipeline
import time

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================
st.set_page_config(
    page_title="AI Research System",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={"About": "Multi-Agent AI Research System v1.0"}
)

# ============================================================================
# CUSTOM STYLING
# ============================================================================
st.markdown("""
<style>
    .main-header {
        font-size: 3.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.6rem;
        animation: fadeIn 0.5s;
    }
    
    .sub-header {
        text-align: center;
        color: #666;
        font-size: 1.1rem;
        margin-bottom: 1.25rem;
    }

    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 1.5rem;
    }
    
    .step-container {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 2rem;
        border-radius: 12px;
        margin: 1.5rem 0;
        border-left: 5px solid #667eea;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    
    .step-title {
        font-size: 1.4rem;
        font-weight: 600;
        color: #667eea;
        margin-bottom: 1rem;
    }
    
    .step-content {
        background: white;
        padding: 1.5rem;
        border-radius: 8px;
        font-size: 0.95rem;
        line-height: 1.6;
    }
    
    .success-badge {
        display: inline-block;
        background: #10b981;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-right: 0.5rem;
    }
    
    .info-badge {
        display: inline-block;
        background: #3b82f6;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    
    .sidebar-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1rem;
    }
    
    .report-score {
        font-size: 2.5rem;
        font-weight: 700;
        color: #667eea;
        text-align: center;
    }
    
    .url-badge {
        display: inline-block;
        background: #e0e7ff;
        color: #667eea;
        padding: 0.4rem 0.8rem;
        border-radius: 6px;
        font-size: 0.85rem;
        margin: 0.3rem 0.3rem 0.3rem 0;
        word-break: break-word;
    }

    .metric-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 0.9rem 1rem;
        box-shadow: 0 4px 10px rgba(15, 23, 42, 0.04);
        min-height: 110px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        margin-bottom: 0.75rem;
    }

    .metric-label {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #64748b;
        margin-bottom: 0.35rem;
    }

    .metric-value {
        font-size: 1.45rem;
        line-height: 1.2;
        font-weight: 700;
        color: #1f2937;
    }

    .metric-caption {
        margin-top: 0.35rem;
        font-size: 0.78rem;
        color: #475569;
    }

    .sidebar-summary {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 0.85rem 0.9rem;
        margin-top: 0.5rem;
    }

    .sidebar-summary h4 {
        margin: 0 0 0.5rem 0;
        font-size: 0.9rem;
        color: #334155;
    }

    .sidebar-summary ul {
        margin: 0;
        padding-left: 1rem;
        color: #475569;
        font-size: 0.82rem;
        line-height: 1.5;
    }

    .overview-banner {
        background: linear-gradient(135deg, #eef4ff 0%, #f8fafc 100%);
        border: 1px solid #dbeafe;
        border-radius: 12px;
        padding: 0.9rem 1rem;
        margin-bottom: 0.8rem;
    }

    .overview-banner-title {
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #475569;
        margin-bottom: 0.35rem;
    }

    .overview-banner-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(120px, 1fr));
        gap: 0.75rem;
        margin-top: 0.5rem;
    }

    .overview-pill {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 0.45rem 0.6rem;
    }

    .overview-pill-label {
        color: #64748b;
        font-size: 0.68rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }

    .overview-pill-value {
        margin-top: 0.2rem;
        color: #0f172a;
        font-size: 0.95rem;
        font-weight: 700;
    }

    .source-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 0.85rem 0.9rem;
        margin-bottom: 0.5rem;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.03);
    }

    .source-card-title {
        font-size: 1rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.25rem;
    }

    .source-card-snippet {
        color: #475569;
        font-size: 0.86rem;
        line-height: 1.5;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(-10px); }
        to { opacity: 1; transform: translateY(0); }
    }
</style>
""", unsafe_allow_html=True)

def render_metric_card(label: str, value: str, caption: str = ""):
    caption_html = f'<div class="metric-caption">{caption}</div>' if caption else ""
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            {caption_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_source_card(source: dict):
    title = source.get("title", "Untitled Source")
    url = source.get("url", "#")
    snippet = source.get("snippet", "")
    st.markdown(
        f"""
        <div class="source-card">
            <div class="source-card-title"><a href="{url}" target="_blank" rel="noopener noreferrer">{title}</a></div>
            <div class="url-badge">{url}</div>
            <div class="source-card-snippet">{snippet}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ============================================================================
# HEADER
# ============================================================================
st.markdown('<div class="main-header">🔬 Multi-Agent AI Research System</div>', unsafe_allow_html=True)
st.markdown("""
<div class="sub-header">
    Autonomous AI-powered research platform with intelligent web search, content analysis, 
    report generation, and quality evaluation powered by advanced multi-agent workflows.
</div>
""", unsafe_allow_html=True)

st.divider()

# ============================================================================
# SIDEBAR CONFIGURATION
# ============================================================================
with st.sidebar:
    st.markdown("""
    <div class="sidebar-card">
        <h3 style="margin-top: 0;">⚙️ Research Configuration</h3>
        <p style="font-size: 0.9rem; opacity: 0.9; margin-bottom: 0;">Configure and execute your research query</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Topic Input
    topic = st.text_input(
        "🔍 Research Topic",
        placeholder="e.g., Quantum Computing, AI in Healthcare, Climate Change Solutions",
        help="Enter the topic you want to research"
    )
    
    st.divider()
    
    # Information Box
    st.info("""
    **How it works:**
    1. **Planner**: Breaks the task into research subtasks
    2. **Search + Reader**: Finds and extracts reliable content
    3. **Writer**: Produces a citation-aware report
    4. **Fact Checker**: Validates claims against sources
    5. **Evaluator + Critic**: Scores quality and gives feedback
    6. **Token Monitoring**: Tracks usage and cost via LangChain callbacks
    """)

    st.markdown(
        """
        <div class="sidebar-summary">
            <h4>Project Highlights</h4>
            <ul>
                <li>Multi-agent orchestration</li>
                <li>Search, scrape, and write pipeline</li>
                <li>Fact verification and quality scoring</li>
                <li>Token and cost tracking</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )
    
    st.divider()
    
    # Run Button
    run_button = st.button(
        "🚀 Run Research Pipeline",
        use_container_width=True,
        type="primary",
        help="Execute the multi-agent research workflow"
    )
    
    st.divider()
    
    # Stats
    st.subheader("📊 About This System")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Agents", "6", help="Planner, Search, Reader, Writer, Fact Checker, Critic/Evaluator")
    with col2:
        st.metric("Tools", "2", help="Web search & scraping")
    with col3:
        st.metric("LLM", "Groq", help="Language model")
    with col4:
        st.metric("Tracking", "Callbacks", help="LangChain callback-based token and cost monitoring")

# ============================================================================
# MAIN CONTENT AREA
# ============================================================================
if run_button and topic:
    st.success(f"🎯 **Researching:** {topic}")
    st.markdown("---")
    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        progress_bar.progress(10)
        status_text.info("⏳ Running the planner, search, reader, writer, verification, and critic agents...")

        history = st.session_state.get("research_history", [])
        session_context = list(history)

        with st.spinner("Executing the upgraded multi-agent workflow..."):
            result = run_research_pipeline(topic, session_context=session_context)

        st.session_state.research_history = session_context + [f"Completed research on: {topic}"]

        progress_bar.progress(100)
        status_text.success("✨ Research workflow completed successfully!")

        metrics = result.get("metrics", {})
        evaluation = result.get("evaluation") or {}
        overall_quality = evaluation.get("Overall Quality", 0.0)

        st.markdown(
            f"""
            <div class="overview-banner">
                <div class="overview-banner-title">Results Overview</div>
                <div class="overview-banner-grid">
                    <div class="overview-pill">
                        <div class="overview-pill-label">Topic</div>
                        <div class="overview-pill-value">{topic}</div>
                    </div>
                    <div class="overview-pill">
                        <div class="overview-pill-label">Sources</div>
                        <div class="overview-pill-value">{len(result.get('sources_summary', []))}</div>
                    </div>
                    <div class="overview-pill">
                        <div class="overview-pill-label">Tokens</div>
                        <div class="overview-pill-value">{metrics.get('total_tokens', 0)}</div>
                    </div>
                    <div class="overview-pill">
                        <div class="overview-pill-label">Quality</div>
                        <div class="overview-pill-value">{overall_quality:.1f}/10</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader("🧭 Planner / Coordinator Agent")
        if result.get("plan"):
            for index, task in enumerate(result["plan"], start=1):
                st.markdown(f"{index}. {task}")
        else:
            st.info("No plan generated.")

        st.divider()

        st.subheader("📊 Agent Execution Tracking")
        if result.get("execution_log"):
            st.dataframe(result["execution_log"], use_container_width=True)
        else:
            st.info("No execution records were captured.")

        st.divider()

        metrics = result.get("metrics", {})
        metrics_col1, metrics_col2, metrics_col3, metrics_col4 = st.columns(4)
        with metrics_col1:
            render_metric_card("LLM Calls", str(metrics.get("llm_calls", 0)), "Total LLM invocations across agents")
        with metrics_col2:
            render_metric_card("Total Tokens", str(metrics.get("total_tokens", 0)), "Total tokens consumed")
        with metrics_col3:
            render_metric_card("Est. Cost", f"${metrics.get('estimated_cost', 0.0):.6f}", "Approximate token-based cost")
        with metrics_col4:
            render_metric_card("Research Time", f"{metrics.get('total_research_time', 0.0)}s", "End-to-end workflow duration")

        st.divider()

        st.subheader("📚 Research Sources")
        sources = result.get("sources_summary", [])
        if sources:
            for source in sources:
                render_source_card(source)
        else:
            st.info("No sources were returned.")

        st.divider()

        st.subheader("📝 Final Research Report")
        st.markdown(result.get("report", "No report generated."))

        st.divider()

        st.subheader("✅ Fact Verification")
        if result.get("fact_check"):
            st.json(result.get("fact_check", {}))
        else:
            st.info("No fact verification results available.")

        st.divider()

        st.subheader("🧠 Critic Evaluation")
        st.markdown(result.get("critic", "No critic feedback available."))

        st.divider()

        st.subheader("📈 LLM Evaluation")
        evaluation = result.get("evaluation") or {}
        if evaluation:
            eval_cols = st.columns(5)
            score_map = {
                "Accuracy": "Accuracy",
                "Relevance": "Relevance",
                "Completeness": "Completeness",
                "Source Grounding": "Source Grounding",
                "Overall Quality": "Overall Quality",
            }

            for idx, (score_name, label) in enumerate(score_map.items()):
                with eval_cols[idx]:
                    score_value = evaluation.get(score_name, 0.0)
                    render_metric_card(label, f"{score_value:.1f}/10", "report dimension")

            summary = evaluation.get("summary", "")
            if summary:
                st.caption(summary)

            with st.expander("View raw evaluation JSON"):
                st.json(evaluation)
        else:
            st.info("No evaluation data available.")

        st.divider()

        st.subheader("📥 Export Results")
        full_report = f"""# Research Report: {topic}

## Planner Tasks
{chr(10).join(f'{index}. {task}' for index, task in enumerate(result.get('plan', []), start=1))}

## Research Sources
{chr(10).join(f'- [{source.get("title", "Untitled Source")}]({source.get("url", "#")})\n  {source.get("snippet", "")}' for source in result.get('sources_summary', []))}

## Final Report
{result.get('report', '')}

## Fact Verification
{json.dumps(result.get('fact_check', {}), indent=2)}

## Critic Feedback
{result.get('critic', '')}

## LLM Evaluation
{json.dumps(result.get('evaluation', {}), indent=2)}

---

*Generated by Multi-Agent AI Research System*
*Report Date: {time.strftime('%Y-%m-%d %H:%M:%S')}*
"""

        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📥 Download as Markdown",
                data=full_report,
                file_name=f"research_report_{topic.replace(' ', '_')}.md",
                mime="text/markdown",
                use_container_width=True
            )
        with col2:
            st.download_button(
                label="📄 Download as Text",
                data=full_report,
                file_name=f"research_report_{topic.replace(' ', '_')}.txt",
                mime="text/plain",
                use_container_width=True
            )

    except Exception as e:
        st.error(f"❌ An error occurred: {str(e)}")
        st.info("Please check your API keys in the .env file and try again.")

elif run_button and not topic:
    st.warning("⚠️ Please enter a research topic to proceed!")
    st.info("👈 Enter a topic in the sidebar and click 'Run Research Pipeline' to get started!")

else:
    # Welcome section
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        ### 🔍 Smart Search
        Find recent, reliable sources from across the web using advanced search algorithms.
        """)
    
    with col2:
        st.markdown("""
        ### 📚 Content Analysis
        Automatically extract and analyze relevant information from multiple sources.
        """)
    
    with col3:
        st.markdown("""
        ### 📝 Report Generation
        Generate comprehensive, well-structured research reports automatically.
        """)
    
    st.divider()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        ### 🤖 Multi-Agent AI
        Multiple specialized AI agents work together for superior results.
        """)
    
    with col2:
        st.markdown("""
        ### ⚡ Fast & Reliable
        Get instant research results with high-quality analysis.
        """)
    
    with col3:
        st.markdown("""
        ### 💾 Easy Export
        Download your reports in multiple formats for easy sharing.
        """)
    
    st.divider()
    
    st.info("""
    👈 **Getting Started:**
    1. Enter a research topic in the sidebar
    2. Click the "Run Research Pipeline" button
    3. Watch the AI agents work their magic
    4. Download your comprehensive research report
    """)

