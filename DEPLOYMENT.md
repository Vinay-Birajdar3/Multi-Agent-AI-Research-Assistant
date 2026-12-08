# Run and Deploy Fieldwork

## Local run

1. Install the Python dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Create `.env` in the project root and set `GROQ_API_KEY` and `TAVILY_API_KEY`.
3. Start the application from the project directory:

   ```powershell
   python server.py
   ```

4. Open `http://localhost:8000`.

The Python server hosts the React interface and the `/api/research` endpoint. The browser loads React, Lucide icons, and fonts from public CDNs, so the first load needs internet access. Node.js is not required.

## Hosting

Deploy the repository to a Python host that supports a persistent web process. Configure `GROQ_API_KEY` and `TAVILY_API_KEY` as environment variables, then start:

```bash
HOST=0.0.0.0 PORT=8000 python server.py
```

Use the host's HTTPS endpoint or a reverse proxy with HTTPS. The research endpoint currently has no user authentication or rate limiting; do not expose it publicly until those controls are added.

## Troubleshooting

- **Missing model or search results:** verify both API keys are set in `.env` or the process environment, then restart the server.
- **Port already in use:** set `PORT` to an available port before starting the server.
- **Blank styles or icons:** check internet access to the configured public CDNs.
- **Slow or empty source extraction:** some websites block automated requests; the workflow continues with the remaining available sources.