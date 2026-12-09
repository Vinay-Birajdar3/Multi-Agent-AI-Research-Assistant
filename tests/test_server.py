import json
import sys
from http.server import ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import ResearchRequestHandler


class TestResearchServer:
    @classmethod
    def setup_class(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), ResearchRequestHandler)
        cls.thread = Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def teardown_class(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=2)

    def post_json(self, payload):
        status, _, body = self.post_request(payload)
        return status, json.loads(body)

    def post_request(self, payload):
        request = Request(
            f"{self.base_url}/api/research",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request) as response:
                return response.status, response.headers.get("Content-Type"), response.read().decode("utf-8")
        except HTTPError as error:
            return error.code, error.headers.get("Content-Type"), error.read().decode("utf-8")

    def test_research_rejects_non_object_payload(self):
        status, response = self.post_json(["not", "an", "object"])

        assert status == 400
        assert response["error"] == "Request body must be a JSON object."

    def test_research_rejects_non_text_topic(self):
        status, response = self.post_json({"topic": 42})

        assert status == 400
        assert response["error"] == "Research question must be text."

    def test_research_delegates_to_existing_workflow(self):
        def run_pipeline(topic, session_context=None, progress_callback=None):
            progress_callback({"agent": "Planner Agent", "status": "running", "message": "Planning."})
            progress_callback({"agent": "Planner Agent", "status": "completed", "message": "Planned."})
            return {"topic": topic}

        workflow = SimpleNamespace(run_research_pipeline=run_pipeline)

        with patch.dict(sys.modules, {"workflow": workflow}):
            status, content_type, body = self.post_request({
                "topic": " Study topic ",
                "session_context": ["previous topic", 5],
            })

        assert status == 200
        assert content_type.startswith("text/event-stream")
        assert "event: progress" in body
        assert body.count("event: progress") == 2
        assert body.index("event: progress") < body.index("event: result")
        assert '"agent": "Planner Agent"' in body
        assert "event: result" in body
        assert '"topic": "Study topic"' in body