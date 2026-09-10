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


# For Streamlit Cloud, try to import st.secrets
try:
    import streamlit as st
    if hasattr(st, 'secrets'):
        for key in ("GROQ_API_KEY", "TAVILY_API_KEY"):
            try:
                value = st.secrets.get(key)
                value = _clean_key(value)
                if value and not value.lower().startswith("your_"):
                    os.environ[key] = value
            except (KeyError, FileNotFoundError, TypeError):
                pass
except ImportError:
    pass


def _clean_key(value):
    return str(value or "").strip().strip('"').strip("'")

GROQ_API_KEY = _clean_key(os.getenv("GROQ_API_KEY"))
if GROQ_API_KEY:
    os.environ["GROQ_API_KEY"] = GROQ_API_KEY

GROQ_MODEL = _clean_key(os.getenv("GROQ_MODEL") or "openai/gpt-oss-20b")

llm = ChatGroq(
  model = GROQ_MODEL,
  temperature = 0,
  api_key = GROQ_API_KEY,
) if GROQ_API_KEY else None


def build_planner_agent():
  if llm is None:
    def planner_runner(prompt, callbacks=None):
      return "Missing GROQ_API_KEY. Add a valid key to .env or Streamlit secrets and restart the app."
    return planner_runner

  def planner_runner(prompt, callbacks=None):
    config = {"callbacks": callbacks} if callbacks else None
    return llm.invoke(prompt, config=config)

  return planner_runner

# creating first agent - bind tools and call directly
def build_search_agent():
  if llm is None:
    def search_runner(query):
      return "Missing GROQ_API_KEY. Add a valid key to .env or Streamlit secrets and restart the app."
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
      return "Missing GROQ_API_KEY. Add a valid key to .env or Streamlit secrets and restart the app."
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
  ("human", """Write a detailed research report on the topic below.
   
   Topic: {topic}
   
   Research Gathered:
   {research}
   
   Requirements:
   - Start with an "Abstract" section that gives a concise summary of the topic, the most important findings, and why the topic matters
   - Then structure the report as: Introduction, Key Findings, Why It Matters, Important Statistics / Examples, Challenges / Limitations, Conclusion, Sources
   - Use only information from the research gathered above
   - Add inline citation markers like [1], [2], [3] wherever a claim is based on a source
   - Never invent citations
   - Prioritize the most relevant, high-impact, and important information rather than filler or generic text
   - Keep the report factual, professional, and easy to read
   - At the end, list the sources with their titles and URLs in the same order as the numbered citations
   - If the research contains uncertainty or disagreement, mention it carefully and explain the main difference in interpretation
   """),
])
 
# this chain will technially will generate our output
writer_chain = writer_prompt | llm | StrOutputParser() if llm else None

#Critic_chain/ to get feed back on our research work

critic_prompt = ChatPromptTemplate.from_messages([
  ("system", "You are a sharp and constructive research critic. Be honest and specific"),
  ("human", """Review the research report below and evaluate it strictly.
   Report:
   {report}
   Respond in this exact format:
   
   Score: X/10
   
   Strengths:
   - ...
   - ...
   
   Areas  to Improve:
   - ...
   - ...
   
   One line verdict:
   - ...
   - ..."""),
])

# critic chain
critic_chain = critic_prompt | llm | StrOutputParser() if llm else None
