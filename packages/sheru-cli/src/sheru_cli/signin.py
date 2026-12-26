"""Signing in to OpenRouter in the browser, which gives an ordinary API key (spec 10).

OpenRouter's flow is OAuth with PKCE: Sheru makes a random secret (the verifier), sends only its
hash (the challenge) to the browser, and listens on a loopback port for the code that comes back.
Exchanging the code needs the verifier, so a code seen by anyone else is useless to them. Pi does
the same in ai/src/auth/oauth/openrouter.ts.
"""

import base64
import hashlib
import json
import secrets
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

AUTHORIZE_URL = "https://openrouter.ai/auth"
KEYS_URL = "https://openrouter.ai/api/v1/auth/keys"
WAIT_SECONDS = 300

DONE_PAGE = b"<html><body><p>Signed in. Close this tab and go back to Sheru.</p></body></html>"


class SignInError(Exception):
    """The sign-in did not finish. The message contains no secret."""


def pkce_pair() -> tuple[str, str]:
    """A verifier and its S256 challenge, as RFC 7636 defines them."""
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    return verifier, base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def post_json(url: str, body: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        raise SignInError(f"OpenRouter refused the code (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError) as error:
        raise SignInError(f"OpenRouter could not be reached: {error}") from None


def sign_in_openrouter(
    say: Callable[[str], None],
    open_url: Callable[[str], object] = webbrowser.open,
    post: Callable[[str, dict[str, Any]], dict[str, Any]] = post_json,
    wait: float = WAIT_SECONDS,
) -> str:
    """Return a new OpenRouter API key, made by signing in in the browser."""
    verifier, challenge = pkce_pair()
    path = f"/callback/{secrets.token_hex(8)}"  # OpenRouter sends no `state`: stray requests fail
    found: dict[str, str] = {}
    arrived = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 (the name http.server calls)
            url = urllib.parse.urlparse(self.path)
            code = urllib.parse.parse_qs(url.query).get("code", [""])[0]
            if url.path != path or not code:
                self.send_response(404)
                self.end_headers()
                return
            found["code"] = code
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(DONE_PAGE)
            arrived.set()

        def log_message(self, *args: object) -> None:
            pass  # keep the terminal quiet

    server = HTTPServer(("127.0.0.1", 0), Handler)
    callback = f"http://localhost:{server.server_address[1]}{path}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        query = urllib.parse.urlencode(
            {"callback_url": callback, "code_challenge": challenge, "code_challenge_method": "S256"}
        )
        url = f"{AUTHORIZE_URL}?{query}"
        say(f"Opening OpenRouter in your browser. If it does not open, visit:\n  {url}")
        open_url(url)
        if not arrived.wait(wait):
            raise SignInError(f"No answer from the browser within {wait:.0f} seconds")
    finally:
        server.shutdown()
        server.server_close()
    body = {"code": found["code"], "code_verifier": verifier, "code_challenge_method": "S256"}
    key = post(KEYS_URL, body).get("key")
    if not isinstance(key, str) or not key:
        raise SignInError("OpenRouter's answer had no key")
    return key
