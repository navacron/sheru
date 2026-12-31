"""A tiny model server, so the adapters are tested over real HTTP."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


class ModelServer:
    """Answers each request with the next queued response and records what it was sent."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.headers: list[dict] = []
        self.raw: list[bytes] = []
        self.responses: list[tuple[int, str, str]] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["content-length"]))
                outer.raw.append(body)
                outer.requests.append(json.loads(body))
                outer.headers.append({k.lower(): v for k, v in self.headers.items()})
                status, kind, text = outer.responses.pop(0)
                self.send_response(status)
                self.send_header("content-type", kind)
                self.send_header("retry-after-ms", "1")
                self.end_headers()
                self.wfile.write(text.encode())

            def do_GET(self) -> None:  # lists, such as /v1/models
                outer.requests.append({"path": self.path})
                status, kind, text = outer.responses.pop(0)
                self.send_response(status)
                self.send_header("content-type", kind)
                self.end_headers()
                self.wfile.write(text.encode())

            def log_message(self, *args) -> None:
                pass

        self._http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._http.server_port}"
        threading.Thread(target=self._http.serve_forever, args=(0.01,), daemon=True).start()

    def openai(self, *chunks: dict, done: bool = True) -> None:
        base = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": "served"}
        lines = [f"data: {json.dumps(base | {'choices': []} | c)}\n\n" for c in chunks]
        self.responses.append(
            (200, "text/event-stream", "".join(lines) + ("data: [DONE]\n\n" if done else ""))
        )

    def anthropic(self, *events: dict) -> None:
        text = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        self.responses.append((200, "text/event-stream", text))

    def openai_responses(self, *events: dict) -> None:
        """A Responses API stream: each event named and sent as data."""
        text = "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        self.responses.append((200, "text/event-stream", text))

    def json(self, body: dict) -> None:
        self.responses.append((200, "application/json", json.dumps(body)))

    def error(self, status: int, body: dict) -> None:
        self.responses.append((status, "application/json", json.dumps(body)))

    def close(self) -> None:
        self._http.shutdown()
        self._http.server_close()


@pytest.fixture
def server():
    server = ModelServer()
    yield server
    server.close()
