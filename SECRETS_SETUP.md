# Configure API Keys

The research workflow reads provider credentials from environment variables. For local development, create a `.env` file in the project root:

```dotenv
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Get keys from the Groq and Tavily provider dashboards. Do not commit `.env` or paste real keys into source files, screenshots, issues, or chat messages. The repository's `.gitignore` excludes local environment files.

Alternatively, set the same variable names in the environment where `server.py` runs. Restart the server after changing credentials.