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

## Deploy to Render

The repository includes a `render.yaml` Blueprint. It configures the Python web service, public host binding, health check, and required secrets.

1. Sign in at [dashboard.render.com](https://dashboard.render.com) and connect your GitHub account if needed.
2. Select **New > Blueprint** and choose `Vinay-Birajdar3/Multi-Agent-AI-Research-Assistant` on the `main` branch.
3. Keep `render.yaml` as the Blueprint path and continue.
4. When prompted, enter `GROQ_API_KEY`, `TAVILY_API_KEY`, and a strong, unique `APP_PASSWORD` directly in Render. Do not put these values in `render.yaml` or GitHub.
5. Apply the Blueprint and wait for the first build and deploy to finish.
6. Open the service's `onrender.com` URL. The research form will show an access-password field; enter the `APP_PASSWORD` value you configured in Render.

Render supplies `PORT`; the Blueprint sets `HOST=0.0.0.0`. `/api/health` is configured as the service health check. The password protects research requests so visitors cannot spend your Groq or Tavily credits without it. Keep the password private and use a long random value.

Render only prompts for `sync: false` secrets during initial Blueprint creation. To rotate or add a secret later, update it in the service's **Environment** settings and redeploy.

## Troubleshooting

- **Missing model or search results:** verify `GROQ_API_KEY` and `TAVILY_API_KEY` in the local `.env` file or Render's Environment settings, then restart or redeploy.
- **Access password rejected:** confirm the entered value matches `APP_PASSWORD` in Render's Environment settings.
- **Port already in use:** set `PORT` to an available port before starting the server.
- **Blank styles or icons:** check internet access to the configured public CDNs.
- **Slow or empty source extraction:** some websites block automated requests; the workflow continues with the remaining available sources.