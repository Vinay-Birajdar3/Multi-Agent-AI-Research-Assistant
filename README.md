# 🔬 Multi-Agent AI Research System

A powerful AI-driven research platform that automatically searches the web, extracts information, generates detailed reports, and evaluates their quality. Perfect for academics, journalists, content creators, and anyone needing quick, accurate research!

---

## 📋 Table of Contents

- [What is This Project?](#what-is-this-project)
- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [Project Architecture](#project-architecture)
- [Technology Stack](#technology-stack)
- [Installation Guide](#installation-guide)
- [Setup Instructions](#setup-instructions)
- [How to Use](#how-to-use)
- [Project Structure](#project-structure)
- [Detailed Explanation](#detailed-explanation)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

---

## What is This Project?

This is an **Intelligent Research Assistant** that uses multiple AI agents working together to help you research any topic automatically. Instead of manually searching Google, reading articles, and writing summaries, just tell it what you want to research, and it does everything for you!

The project has been upgraded into a stronger **multi-agent AI / generative AI interview project** while preserving the original workflow. It now includes:

- A **Planner / Coordinator Agent** that decomposes the research task
- Parallel search and reader execution for faster research
- A **Fact Checker / Verification Agent** for claim validation
- A **Writer Agent** that generates citation-aware reports
- A **Deterministic Evidence Evaluator** for reproducible claim, citation, plan, and structure checks
- **LangChain callback-based token and estimated cost monitoring**
- Execution tracking, metrics, session memory, and exportable results

Think of it as having 6 cooperative agents:
1. **Planner / Coordinator** - Breaks the query into research tasks and orchestrates the workflow
2. **Search Agent** - Finds recent and relevant sources
3. **Reader Agent** - Scrapes and cleans web pages
4. **Writer Agent** - Produces the structured report with citations
5. **Fact Checker** - Verifies claims against the gathered sources
6. **Evidence Evaluator** - Scores observable research signals with a transparent rubric

---

## Key Features

✨ **Automated Research Pipeline**
- Searches for reliable information automatically
- Extracts content from multiple sources
- Generates professional reports with citations
- Validates claims and evaluates report quality
- Tracks token usage and estimated cost through LangChain callbacks

🎨 **Beautiful Web Interface**
- Modern, user-friendly dashboard
- Live agent-by-agent progress with current task and completed stages
- Visual quality scores
- Easy export options

📥 **Multiple Export Formats**
- Download as Markdown
- Download as Plain Text
- Formatted for easy sharing

⚙️ **Powered by Advanced AI**
- Uses Groq's lightning-fast LLaMA model
- Integrates with Tavily search API
- BeautifulSoup for intelligent web scraping
- LangChain for agent orchestration

---

## How It Works

### The End-to-End Multi-Agent Workflow

```
1. PLAN PHASE
   ↓
   Planner breaks the topic into parallelizable research tasks
   ↓
2. SEARCH PHASE
   ↓
   Search agent finds relevant sources across the web
   ↓
3. READ PHASE
   ↓
   Reader agent scrapes and cleans the best sources
   ↓
4. WRITE PHASE
   ↓
   Writer generates a citation-aware research report
   ↓
5. VERIFY PHASE
   ↓
   Fact checker validates claims against gathered evidence
   ↓
6. EVALUATE PHASE
   ↓
   Critic + evaluator score quality and provide recommendations
   ↓
   FINAL REPORT READY FOR DOWNLOAD
```

### What Happens in Each Step

**Step 1: Planner / Coordinator** 🧭
- Takes your research topic
- Breaks it into multiple parallelizable sub-questions
- Creates a structured execution plan

**Step 2: Search Agent** 🔍
- Searches across the internet
- Finds relevant and recent sources
- Returns titles, URLs, snippets, and search batches

**Step 3: Reader Agent** 📖
- Takes the search results
- Scrapes and cleans the top sources
- Extracts meaningful content for grounded writing

**Step 4: Writer Agent** ✍️
- Combines research findings into a detailed report
- Adds citation markers like [1], [2], [3]
- Produces a professional, structured document

**Step 5: Fact Checker** ✅
- Verifies major claims against the source material
- Flags unsupported or partially supported statements
- Supports revision loops for stronger accuracy

**Step 6: Evidence Evaluator**
- Counts supported, partially supported, and unsupported fact-check claims
- Checks whether inline citations resolve to returned sources
- Measures research-plan and required-section coverage
- Shows its calculation method; these signals are not a guarantee of factual truth

---

## Project Architecture

### System Diagram

```
┌─────────────────┐
│  User Input     │
│  (Research      │
│   Topic)        │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│    REACT RESEARCH STUDIO            │
│  (Brief, sources, verification)     │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│    MULTI-AGENT PIPELINE             │
│                                     │
│  ┌──────────────────────────────┐  │
│  │ 1. Search Agent              │  │
│  │    (Web Search via Tavily)   │  │
│  └──────────────────────────────┘  │
│            ↓                        │
│  ┌──────────────────────────────┐  │
│  │ 2. Reader Agent              │  │
│  │    (Content Extraction)      │  │
│  └──────────────────────────────┘  │
│            ↓                        │
│  ┌──────────────────────────────┐  │
│  │ 3. Writer Chain              │  │
│  │    (Report Generation)       │  │
│  └──────────────────────────────┘  │
│            ↓                        │
│  ┌──────────────────────────────┐  │
│  │ 4. Evidence Evaluator        │  │
│  │    (Deterministic Checks)    │  │
│  └──────────────────────────────┘  │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  OUTPUT & DOWNLOADS                 │
│  - Markdown Report                  │
│  - Text Report                      │
│  - Quality Metrics                  │
└─────────────────────────────────────┘
```

---

## Technology Stack

### AI & Agent Workflow
- **Groq API** - Provides the LLM inference backend for planning, writing, and fact-checking
- **LangChain** - Builds the multi-agent workflow, prompt chaining, and tool orchestration
- **LangChain-Groq** - Connects LangChain to Groq models
- **LangChain-Core** - Provides the core runnable, callback, and prompt abstractions used by the app
- **LangChain-Community** - Supplies additional community utilities and integrations used in the workflow

### Web Search & Content Extraction
- **Tavily API** - Searches the web and returns relevant source results
- **Requests** - Fetches webpage HTML safely and quickly
- **BeautifulSoup4** - Parses HTML and extracts readable text from pages
- **lxml** - Speeds up HTML/XML parsing and content extraction
- **html5lib** - Handles messy or inconsistent HTML structures more robustly

### User Interface & App Layer
- **React 18** - Builds the interactive research desk and results views
- **Python 3.12** - Serves the React app and research JSON API
- **python-dotenv** - Loads secrets and environment variables from the `.env` file

### Data, Reliability & Utility Libraries
- **pandas** - Helps structure and display tabular data when needed
- **tiktoken** - Counts tokens for usage and cost-estimation logic
- **rich** - Improves terminal console output and progress logging
- **tenacity** - Adds retry handling for transient API or scraping failures
- **orjson** - Fast JSON serialization and parsing support
- **pydantic** - Validates structured data models in the workflow
- **aiohttp** - Supports asynchronous HTTP operations when needed

### Testing
- **pytest** - Runs regression tests and verifies the workflow remains stable

---

## Installation Guide

### Prerequisites

You need:
- **Python 3.8 or higher** (preferably 3.12)
- **Git** (for cloning the repository)
- **API Keys**: Groq and Tavily (free tier available)

### Step 1: Get API Keys

**Groq API Key:**
1. Go to https://console.groq.com
2. Sign up for a free account
3. Create a new API key
4. Copy your API key

**Tavily API Key:**
1. Go to https://tavily.com
2. Sign up for free
3. Get your API key from the dashboard
4. Copy your API key

### Step 2: Clone the Repository

```bash
git clone https://github.com/Vinay-Birajdar3/Multi-Agent-AI-Research-Assistant.git
cd Multi-Agent-AI-Research-Assistant
```

### Step 3: Create Virtual Environment

This isolates project dependencies so they don't conflict with other projects.

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

> In this workspace, the project is already using the virtual environment at `c:\Users\Vinay\OneDrive\Desktop\AI_Multi_Agent\.venv`.

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs all required packages automatically.

### Step 5: Set Up Environment Variables

Create a `.env` file in the project folder and add:

```
GROQ_API_KEY=your_groq_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

Replace `your_groq_api_key_here` and `your_tavily_api_key_here` with your actual keys.

---

## Setup Instructions

### Quick Start (5 Minutes)

1. **Install Python packages:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Create `.env` file** with your API keys (see Installation Guide)

3. **Start the React research studio from the project folder:**
   ```powershell
   cd "c:\Users\Vinay\OneDrive\Desktop\AI_Multi_Agent\Multi-Agent-AI-Research-System-2"
   & "C:\Users\Vinay\OneDrive\Desktop\AI_Multi_Agent\.venv\Scripts\python.exe" server.py
   ```

   Or, with the virtual environment activated:
   ```powershell
   python server.py
   ```

4. **Open in browser:**
   ```
   http://localhost:8000
   ```

5. **Use the interface:**
   - Enter a research question or choose a starting point
   - Review the generated brief, source ledger, and claim checks
   - Export the brief as Markdown or plain text

The React interface loads its browser runtime, icons, and fonts from public CDNs, so the first page load requires an internet connection. No Node.js installation or frontend build step is needed.

---

## How to Use

### Using the React Web Interface (Recommended)

**1. Start the Application:**
```powershell
cd "c:\Users\Vinay\OneDrive\Desktop\AI_Multi_Agent\Multi-Agent-AI-Research-System-2"
& "C:\Users\Vinay\OneDrive\Desktop\AI_Multi_Agent\.venv\Scripts\python.exe" server.py
```

**2. Open Your Browser:**
Visit `http://localhost:8000`

**3. Enter Research Topic:**
- Enter what you want to research in the brief composer
- Examples:
  - "Artificial Intelligence in Healthcare"
  - "Climate Change Solutions"
  - "Quantum Computing Basics"
  - "Machine Learning Algorithms"

**4. Click "Run Research Pipeline"**
- Wait while the research agents work
- Review the report, cited sources, and claim checks

**5. Review Results:**
- Search results with sources
- Extracted content from pages
- Generated research report
- Quality evaluation and score

**6. Download Report:**
- Click "Download as Markdown" or "Download as Text"
- Use it in your project, blog, or presentation

### Using Command Line (Alternative)

**1. Run Pipeline Directly:**
```bash
python pipeline.py
```

**2. Enter Topic When Prompted:**
```
Enter a research topic : Renewable Energy
```

**3. Get Output:**
- Prints all 4 steps to console
- Shows final report and evaluation

---

## Project Structure

```
Multi-Agent-AI-Research-Assistant/
│
├── server.py              # React static host and research API
├── frontend/              # React interface, styles, and page shell
├── agents.py              # AI agent definitions and LLM setup
├── workflow.py            # Orchestration, metrics, evaluation, and callback tracking
├── tool.py                # Web search and scraping helpers
├── pipeline.py            # Simple CLI-oriented pipeline entry point
├── requirements.txt       # Python dependencies
├── .env                   # API keys (keep secret, don't share!)
├── .env.example           # Example environment file
├── tests/                 # Regression tests
├── .gitignore             # Files to ignore in git
└── README.md              # This file

```

### File Descriptions

**server.py and frontend/**
- React research desk with local brief history
- Displays plans, linked sources, claim checks, and evidence-based scores
- Exports the final brief as Markdown or plain text
- Serves the UI and existing Python workflow from one local origin

**agents.py**
- Defines the Planner, Search, Reader, Writer, and Critic setup
- Configures Groq LLM access
- Builds callback-aware agent runners

**workflow.py**
- Orchestrates the full research workflow
- Runs parallel search and scraping
- Handles fact-check, revision, evaluation, and execution logging
- Tracks tokens and estimated cost with LangChain callbacks

**tool.py**
- `search_web()` function - Performs web search via Tavily API
- `scrape_webpage()` function - Extracts content from webpages
- Error handling for API failures

**pipeline.py**
- Contains a simpler CLI-style entry point for direct execution

**tests/**
- Includes regression validation for the workflow

**requirements.txt**
- Lists all Python packages needed
- Auto-installed with `pip install -r requirements.txt`

---

## Detailed Explanation

### How Search Agent Works

```python
# Input: "Find information about Quantum Computing"
# 
# Process:
# 1. Sends query to Tavily API
# 2. Tavily searches internet
# 3. Returns 5 best results with:
#    - Title
#    - URL
#    - Snippet (preview text)
#
# Output:
# Title: "Quantum Computing Explained - MIT"
# URL: https://...
# Snippet: "Quantum computers use quantum bits..."
```

### How Reader Agent Works

```python
# Input: Search results with URLs
#
# Process:
# 1. Picks best URL from results
# 2. Downloads HTML from webpage
# 3. Uses BeautifulSoup to parse HTML
# 4. Removes: scripts, styles, navigation, ads
# 5. Extracts: main content text
# 6. Limits to first 3000 characters
# 7. Applies 8-second timeout (no slow pages)
#
# Output: Clean, readable text content
```

### How Writer Chain Works

```python
# Input: 
# - Research topic
# - Search results
# - Extracted content
#
# Process:
# 1. Creates prompt with all input data
# 2. Sends to Groq LLM (AI)
# 3. LLM generates structured report with:
#    - Introduction
#    - Key Findings (3-5 points)
#    - Conclusion
#    - Source citations
#
# Output: Professional research report
```

### How Evidence Evaluation Works

Scores are computed from the report and research evidence rather than generated by another LLM call. Claim support uses the fact-check labels; citation integrity verifies inline reference numbers; plan coverage checks for planned-task terms in the report; section coverage checks required headings. The overall index averages available signals and is not a ground-truth accuracy score.

### API Keys Explained

**Groq API Key**
- Gives access to fast AI model (LLaMA 3.1)
- Used for: planning, writing, and fact-checking
- Free tier: Generous limits
- Where: agents.py line 12

**Tavily API Key**
- Gives access to smart web search
- Used for: finding web sources
- Free tier: 100 searches/month
- Where: tools.py line 15

---

## Troubleshooting

### Problem: "API Key Invalid"
**Solution:**
- Check `.env` file has correct keys
- Ensure no extra spaces or quotes
- Format: `GROQ_API_KEY=key_without_quotes`
- Regenerate keys from respective dashboards

### Problem: "ModuleNotFoundError"
**Solution:**
```bash
# Activate virtual environment first
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

# Then install dependencies
pip install -r requirements.txt
```

### Problem: "Web scraping returns empty"
**Solution:**
- Some websites block scraping
- Try with different search topic
- System automatically handles failures
- Check API limits (Tavily free tier: 100/month)

### Problem: "Slow responses"
**Solution:**
- Groq API should be instant
- Check internet connection
- Tavily API might need moment
- Scraping has 8-second timeout

### Problem: ".env file not found"
**Solution:**
```bash
# Create .env file in project root:
echo GROQ_API_KEY=your_key_here > .env
echo TAVILY_API_KEY=your_key_here >> .env
```

### Problem: Port 8000 already in use
**Solution:**
```bash
# Use a different port in PowerShell:
$env:PORT=8001; python server.py
```

---

## Understanding the Code Flow

### When You Click "Run Research Pipeline"

```
1. React sends the research question to `server.py`
2. The planner creates four focused search queries
3. Tavily searches in parallel and the reader extracts up to four sources
4. The writer produces a concise, citation-aware brief
5. The fact checker validates claims and can request one revision
6. A deterministic evaluator scores claim support, citations, plan coverage, and structure
7. React displays the brief, evidence, and score methodology for export
```

---

## Example Usage

### Research Topic: "AI in Healthcare"

**Input:**
```
Topic: AI in Healthcare
```

**Step 1 Output:**
```
Found 5 sources:
- "AI Transforming Medical Diagnostics" - Medical Journal
- "Machine Learning in Drug Discovery" - Tech Today
- "AI-Powered Healthcare Systems" - Healthcare Weekly
...
```

**Step 2 Output:**
```
Extracted Content:
Artificial intelligence is revolutionizing healthcare
by improving diagnostic accuracy. Deep learning models
can detect diseases from medical images with higher
accuracy than human radiologists...
```

**Step 3 Output:**
```
# AI in Healthcare Research Report

## Introduction
Healthcare industry is experiencing a transformation...

## Key Findings
1. AI improves diagnostic accuracy by 15-20%
2. Machine learning accelerates drug discovery
3. Natural language processing aids clinical notes analysis

## Conclusion
AI is becoming essential in modern healthcare...

## Sources
- [Title](URL)
- [Title](URL)
```

**Step 4 Output:**
```
Quality Score: 8/10

Strengths:
✓ Well-structured report
✓ Accurate information
✓ Good source citations

Weaknesses:
- Could include more recent data
- Missing some alternative perspectives

Verdict: Good quality report suitable for academic use
```

---

## Tips for Best Results

1. **Be Specific** - "AI in Healthcare" better than "AI"
2. **Use Recent Topics** - Current events get better results
3. **Try Multiple Topics** - See different outputs
4. **Review Quality Scores** - 7+/10 is excellent
5. **Download Reports** - Keep them for reference

---

## Frequently Asked Questions

**Q: Can I use this without API keys?**
A: No, you need Groq and Tavily API keys. Both have free tiers.

**Q: Do the scores prove that a report is true?**
A: No. They report reproducible evidence signals: fact-check outcomes, citation integrity, plan coverage, and structure. Read the linked sources and verification notes before relying on a claim.

**Q: Can I modify the code?**
A: Yes! Fork the repository and make your own improvements.

**Q: What are rate limits?**
A: Tavily free tier: 100 searches/month. Groq: very generous limits.

**Q: Can I deploy this online?**
A: Yes, on a Python host that supports a persistent server. The API has no authentication or rate limiting yet, so do not expose it publicly until those protections are added.

**Q: Is my data private?**
A: Your `.env` file is private. Reports are not stored.

---

## Contributing

Want to improve this project? 

1. Fork the repository
2. Create a new branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Commit (`git commit -m 'Add amazing feature'`)
5. Push (`git push origin feature/amazing-feature`)
6. Open a Pull Request

---

## License

This project is open source and available under the MIT License.

---

## Support & Feedback

- 🐛 Found a bug? Open an issue
- 💡 Have an idea? Start a discussion
- ❓ Have questions? Check the FAQ section

---

## Changelog

### Version 1.0 (Current)
✅ Core 4-agent research pipeline
✅ React research studio
✅ Multiple export formats
✅ Quality evaluation system
✅ Progress tracking
✅ Error handling

---

## Future Improvements

🔄 Planned Features:
- Support for more LLM providers
- Custom agent configurations
- Multi-language support
- PDF export
- Report caching
- Research history
- Collaborative research
- API endpoint for integration

---

## Acknowledgments

- **Groq** - Fast AI inference
- **Tavily** - Intelligent web search
- **LangChain** - Agent framework
- **React** - Web UI framework
- **BeautifulSoup** - Web scraping

---

## Quick Links

- [Groq Console](https://console.groq.com)
- [Tavily API](https://tavily.com)
- [LangChain Docs](https://python.langchain.com)

---

**Happy Researching! 🚀**

*Built with ❤️ using AI and Python*

