from pathlib import Path
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from tool import web_search, scrape_url
import os
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")


def _clean_key(value):
    return str(value or "").strip().strip('"').strip("'")


GROQ_API_KEY = _clean_key(os.getenv("GROQ_API_KEY"))
if GROQ_API_KEY:
    os.environ["GROQ_API_KEY"] = GROQ_API_KEY

MISSING_GROQ_KEY_MESSAGE = (
  "Missing GROQ_API_KEY. Add a valid key to .env or the process environment and restart the app."
)

GROQ_MODEL = _clean_key(os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b")

llm = ChatGroq(
  model = GROQ_MODEL,
  temperature = 0,
  api_key = GROQ_API_KEY,
) if GROQ_API_KEY else None


def build_planner_agent():
  if llm is None:
    def planner_runner(prompt, callbacks=None):
      return MISSING_GROQ_KEY_MESSAGE
    return planner_runner

  def planner_runner(prompt, callbacks=None):
    config = {"callbacks": callbacks} if callbacks else None
    return llm.invoke(prompt, config=config)

  return planner_runner

# creating first agent - bind tools and call directly
def build_search_agent():
  if llm is None:
    def search_runner(query):
      return MISSING_GROQ_KEY_MESSAGE
    return search_runner

  llm_with_tools = llm.bind_tools([web_search])
  
  def search_runner(query, callbacks=None):
    messages = [("user", query)]
    config = {"callbacks": callbacks} if callbacks else None
    response = llm_with_tools.invoke(messages, config=config)
    # Extract tool use and execute
    if hasattr(response, 'tool_calls') and response.tool_calls:
      for tool_call in response.tool_calls:
        if tool_call['name'] == 'web_search':
          result = web_search.invoke(tool_call['args']['query'])
          return result
    return str(response)
  
  return search_runner
  
# creating second agent

def build_reader_agent():
  if llm is None:
    def reader_runner(url):
      return MISSING_GROQ_KEY_MESSAGE
    return reader_runner

  llm_with_tools = llm.bind_tools([scrape_url])
  
  def reader_runner(url, callbacks=None):
    messages = [("user", url)]
    config = {"callbacks": callbacks} if callbacks else None
    response = llm_with_tools.invoke(messages, config=config)
    # Extract tool use and execute
    if hasattr(response, 'tool_calls') and response.tool_calls:
      for tool_call in response.tool_calls:
        if tool_call['name'] == 'scrape_url':
          result = scrape_url.invoke(tool_call['args']['url'])
          return result
    return str(response)
  
  return reader_runner
  
# writer chain: we will use LCEL pipline/ Runnables

writer_prompt = ChatPromptTemplate.from_messages([
  ("system", "You are an expert research writer. Write clear, structured and insightful reports that cite the research sources used and prioritize the most important, evidence-backed information."),
  ("human", """Write a concise, evidence-first research brief on the topic below.

   Topic: {topic}

   Research Gathered:
   {research}

   Requirements:
  - Keep the brief between 800 and 1,000 words, prioritizing useful evidence over filler.
   - Use exactly these headings: In Brief, Key Findings, Evidence and Context, Limitations, Sources.
  - Make "In Brief" one direct paragraph of 100-130 words that answers the research question.
  - Put 5-7 specific findings under "Key Findings"; explain what happened, where, and when where the sources support it.
  - In "Evidence and Context", compare findings across sources and include relevant quantities, dates, and concrete examples.
  - State material uncertainty, conflicting evidence, and research gaps under "Limitations".
   - Use only information from the research gathered above.
   - Add inline citation markers like [1], [2], [3] wherever a claim is based on a source.
   - Never invent citations.
   - Prioritize relevant, high-impact information over filler or generic text.
   - Keep the report factual, professional, and easy to read.
   - Under "Sources", list only sources actually used, with titles and URLs in citation order.
   - Explain meaningful uncertainty or disagreement between sources.
   """),
])
# this chain will technially will generate our output
writer_chain = writer_prompt | llm | StrOutputParser() if llm else None
