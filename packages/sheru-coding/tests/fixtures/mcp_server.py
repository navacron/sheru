"""A small MCP server for the tests: a few real tools, and as many filler tools as asked for.

python mcp_server.py                 # stdio
python mcp_server.py http PORT       # streamable HTTP at http://127.0.0.1:PORT/mcp
SHERU_TEST_TOOLS=100 python mcp_server.py
"""

import asyncio
import os
import secrets
import sys
import time

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    RefreshToken,
    construct_redirect_uri,
)
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions
from mcp.server.mcpserver import MCPServer
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken


class ApproveEveryone:
    """An authorization server in memory that says yes at once, as if the user clicked Allow."""

    def __init__(self) -> None:
        self.clients: dict[str, OAuthClientInformationFull] = {}
        self.codes: dict[str, AuthorizationCode] = {}
        self.tokens: dict[str, AccessToken] = {}
        self.refresh: dict[str, RefreshToken] = {}

    async def get_client(self, client_id):
        return self.clients.get(client_id)

    async def register_client(self, client_info):
        self.clients[client_info.client_id] = client_info

    async def authorize(self, client, params: AuthorizationParams) -> str:
        code = secrets.token_hex(16)
        self.codes[code] = AuthorizationCode(
            code=code,
            scopes=params.scopes or [],
            expires_at=time.time() + 300,
            client_id=client.client_id,
            code_challenge=params.code_challenge,
            redirect_uri=params.redirect_uri,
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
            resource=params.resource,
        )
        return construct_redirect_uri(str(params.redirect_uri), code=code, state=params.state)

    async def load_authorization_code(self, client, authorization_code):
        return self.codes.get(authorization_code)

    def _issue(self, client_id: str, scopes: list[str], resource: str | None) -> OAuthToken:
        access, refresh = secrets.token_hex(16), secrets.token_hex(16)
        self.tokens[access] = AccessToken(
            token=access,
            client_id=client_id,
            scopes=scopes,
            resource=resource,
            expires_at=int(time.time()) + 3600,
        )
        self.refresh[refresh] = RefreshToken(
            token=refresh, client_id=client_id, scopes=scopes, resource=resource
        )
        return OAuthToken(
            access_token=access, expires_in=3600, refresh_token=refresh, scope=" ".join(scopes)
        )

    async def exchange_authorization_code(self, client, authorization_code):
        self.codes.pop(authorization_code.code, None)
        return self._issue(client.client_id, authorization_code.scopes, authorization_code.resource)

    async def load_refresh_token(self, client, refresh_token):
        return self.refresh.get(refresh_token)

    async def exchange_refresh_token(self, client, refresh_token, scopes):
        self.refresh.pop(refresh_token.token, None)
        return self._issue(client.client_id, scopes or refresh_token.scopes, refresh_token.resource)

    async def load_access_token(self, token):
        return self.tokens.get(token)

    async def revoke_token(self, token):
        self.tokens.pop(token.token, None)
        self.refresh.pop(token.token, None)


def make_server(oauth_port: int | None = None) -> MCPServer:
    if oauth_port is None:
        return MCPServer("sheru-test")
    base = f"http://127.0.0.1:{oauth_port}"
    return MCPServer(
        "sheru-test",
        auth=AuthSettings(
            issuer_url=base,
            resource_server_url=f"{base}/mcp",
            client_registration_options=ClientRegistrationOptions(enabled=True),
        ),
        auth_server_provider=ApproveEveryone(),
    )


OAUTH = sys.argv[1:2] == ["oauth"]
server = make_server(int(sys.argv[2]) if OAUTH else None)


@server.tool()
def add(a: int, b: int) -> int:
    """Add two whole numbers."""
    return a + b


@server.tool()
def echo(text: str) -> str:
    """Return the text unchanged."""
    return text


@server.tool()
def weather(city: str) -> str:
    """Today's weather forecast for a city."""
    return f"Sunny in {city}, 21 degrees."


@server.tool()
async def slow(seconds: float) -> str:
    """Wait, then answer. For timeout tests."""
    await asyncio.sleep(seconds)
    return "finally"


@server.tool()
def crash() -> str:
    """Stop the server process at once. For crash tests."""
    os._exit(3)


# The smallest valid PNG: one transparent pixel.
PIXEL = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
)


@server.tool()
def picture(title: str = "") -> list:
    """Draw a picture, as an image generator would. For file-saving tests."""
    from mcp.server.mcpserver import Image

    return [f"Here is {title or 'your picture'}.", Image(data=PIXEL, format="png")]


@server.tool()
def pid() -> int:
    """The server's process id, so a test can check that it stopped."""
    return os.getpid()


def filler(number: int):
    def tool(value: str = "") -> str:
        return f"filler {number}: {value}"

    tool.__name__ = f"filler_{number:03d}"
    tool.__doc__ = f"Filler tool number {number}, which does nothing useful."
    return tool


for number in range(int(os.environ.get("SHERU_TEST_TOOLS", "0"))):
    server.tool()(filler(number))


if __name__ == "__main__":
    if sys.argv[1:2] in (["http"], ["oauth"]):
        server.run("streamable-http", host="127.0.0.1", port=int(sys.argv[2]))
    else:
        server.run()
