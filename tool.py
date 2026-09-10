from pathlib import Path
from typing import Any, Dict, List

from langchain.tools import tool
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from tavily import TavilyClient
import os
from rich import print

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


def _clean_key(value):
    return str(value or "").strip().strip('"').strip("'")


# For Streamlit Cloud, try to import st.secrets
try:
    import streamlit as st
    if hasattr(st, 'secrets'):
        try:
            value = _clean_key(st.secrets.get("TAVILY_API_KEY"))
            if value and not value.lower().startswith("your_"):
                os.environ['TAVILY_API_KEY'] = value
        except (KeyError, FileNotFoundError, TypeError):
            pass
except ImportError:
    pass

tavily = None
api_key = os.getenv("TAVILY_API_KEY")
if api_key:
    tavily = TavilyClient(api_key=api_key)


def search_web(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """Return structured search results as a list of dictionaries."""
    if not tavily:
        return []

    results = tavily.search(query=query, max_results=max_results)
    normalized: List[Dict[str, Any]] = []
    seen_urls = set()

    for item in results.get("results", []):
        url = (item.get("url") or "").strip()
        if not url or url in seen_urls:
            continue

        normalized.append(
            {
                "title": item.get("title", "Untitled Source"),
                "url": url,
                "content": (item.get("content") or "")[:400],
                "score": item.get("score"),
            }
        )
        seen_urls.add(url)

    return normalized


@tool
def web_search(query: str) -> str:
    """Search the web for recent and reliable information on a topic."""
    if not tavily:
        return "Missing TAVILY_API_KEY. Add it to your .env file or Streamlit secrets before running web search."

    found_results = search_web(query, max_results=5)
    if not found_results:
        return "No web results were returned for the provided query."

    out = []
    for result in found_results:
        title = result.get("title", "Untitled Source")
        url = result.get("url", "")
        snippet = result.get("content", "")
        out.append(
            f"Title: {title}\nURL: {url}\nSnippet: {snippet}\n"
        )

    return "\n--------\n".join(out)


def scrape_webpage(url: str) -> Dict[str, Any]:
    """Scrape a webpage and return a structured dictionary result."""
    try:
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        title = soup.title.get_text(strip=True) if soup.title else "Untitled Page"
        text = soup.get_text(separator=" ", strip=True)

        return {
            "url": url,
            "title": title,
            "text": text[:4000],
            "status": "success",
            "error": None,
        }
    except Exception as exc:
        return {
            "url": url,
            "title": "Unavailable",
            "text": "",
            "status": "error",
            "error": str(exc),
        }


@tool
def scrape_url(url: str) -> str:
    """Scrape and return clean text content from a given URL for deeper reading."""
    result = scrape_webpage(url)
    if result.get("status") == "error":
        return f"Could not scrape URL: {result.get('error', 'Unknown error')}"
    return result.get("text", "")
