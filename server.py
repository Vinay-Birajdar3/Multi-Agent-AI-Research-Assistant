import json
import hmac
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


FRONTEND_DIR = Path(__file__).parent / "frontend"
MAX_BODY_SIZE = 32_000
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")


class ResearchRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)

    def do_GET(self):
        if urlsplit(self.path).path == "/api/health":
            self._send_json(200, {"status": "ok", "auth_required": bool(APP_PASSWORD)})
            return
        super().do_GET()

    def do_POST(self):
        if urlsplit(self.path).path != "/api/research":
            self.send_error(404)
            return
        if APP_PASSWORD and not self._is_authorized():
            self._send_json(401, {"error": "Enter the app access password to run research."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length <= 0 or content_length > MAX_BODY_SIZE:
                self._send_json(400, {"error": "Request body must be under 32 KB."})
                return

            payload = json.loads(self.rfile.read(content_length))
            if not isinstance(payload, dict):
                self._send_json(400, {"error": "Request body must be a JSON object."})
                return

            topic = payload.get("topic", "")
            if not isinstance(topic, str):
                self._send_json(400, {"error": "Research question must be text."})
                return
            topic = topic.strip()
            if not topic:
                self._send_json(400, {"error": "Enter a research question to continue."})
                return
            if len(topic) > 500:
                self._send_json(400, {"error": "Research questions must be 500 characters or fewer."})
                return

            session_context = payload.get("session_context", [])
            if not isinstance(session_context, list):
                session_context = []
            session_context = [item for item in session_context if isinstance(item, str)][-5:]

            from workflow import run_research_pipeline

            result = run_research_pipeline(topic, session_context=session_context)
            self._send_json(200, result)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "Request body must contain valid JSON."})
        except Exception as error:
            self._send_json(500, {"error": str(error) or "The research run failed."})

    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _is_authorized(self):
        scheme, separator, token = self.headers.get("Authorization", "").partition(" ")
        return bool(
            separator
            and scheme.lower() == "bearer"
            and hmac.compare_digest(token, APP_PASSWORD)
        )


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), ResearchRequestHandler)
    print(f"Research Studio is running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nResearch Studio stopped.")
    finally:
        server.server_close()