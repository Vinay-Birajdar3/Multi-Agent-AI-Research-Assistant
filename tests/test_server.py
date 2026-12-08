import json
import sys
from http.server import ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace
from unittest.mock import Mock, patch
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
        request = Request(
            f"{self.base_url}/api/research",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            return error.code, json.loads(error.read())

    def test_research_rejects_non_object_payload(self):
        status, response = self.post_json(["not", "an", "object"])

        assert status == 400
        assert response["error"] == "Request body must be a JSON object."

    def test_research_rejects_non_text_topic(self):
        status, response = self.post_json({"topic": 42})

        assert status == 400
        assert response["error"] == "Research question must be text."

    def test_research_delegates_to_existing_workflow(self):
        run_pipeline = Mock(return_value={"topic": "Study topic"})
        workflow = SimpleNamespace(run_research_pipeline=run_pipeline)

        with patch.dict(sys.modules, {"workflow": workflow}):
            status, response = self.post_json({
                "topic": " Study topic ",
                "session_context": ["previous topic", 5],
            })

        assert status == 200
        assert response == {"topic": "Study topic"}
        run_pipeline.assert_called_once_with("Study topic", session_context=["previous topic"])