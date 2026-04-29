"""OAuth token management for TickTick API."""
import json
import webbrowser
from pathlib import Path
from typing import Optional
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, urlencode
import requests
import sys

from config import (
    TICKTICK_CLIENT_ID,
    TICKTICK_CLIENT_SECRET,
    TICKTICK_REDIRECT_URI,
    TICKTICK_TOKEN_FILE,
    OAUTH_SERVER_PORT,
)


class TokenManager:
    """Handles OAuth token lifecycle."""

    OAUTH_AUTHORIZE_URL = "https://ticktick.com/oauth/authorize"
    OAUTH_TOKEN_URL = "https://ticktick.com/oauth/token"

    def __init__(self):
        self.token_file = TICKTICK_TOKEN_FILE
        self.token: Optional[str] = None
        self.load_token()

    def load_token(self) -> bool:
        """Load token from file. Returns True if valid token exists."""
        if not self.token_file.exists():
            return False
        try:
            with open(self.token_file) as f:
                data = json.load(f)
                self.token = data.get("access_token")
                return bool(self.token)
        except Exception as e:
            print(f"Error loading token: {e}")
            return False

    def save_token(self, access_token: str):
        """Save token to file."""
        self.token = access_token
        with open(self.token_file, "w") as f:
            json.dump({"access_token": access_token}, f)
        print(f"✓ Token saved to {self.token_file}")

    def get_token(self) -> str:
        """Get current valid token or raise error."""
        if self.token:
            return self.token
        raise ValueError("No token available. Run `python -m src.auth setup` first.")

    def cli_setup(self):
        """Interactive CLI setup for OAuth token exchange."""
        print("\n=== TickTick OAuth Setup ===")
        print(f"Opening authorization in your browser...")
        print(f"Redirect URI: {TICKTICK_REDIRECT_URI}\n")

        # Build auth URL
        params = {
            "client_id": TICKTICK_CLIENT_ID,
            "response_type": "code",
            "redirect_uri": TICKTICK_REDIRECT_URI,
            "scope": "tasks:read tasks:write",
            "state": "security_token",
        }

        auth_url = f"{self.OAUTH_AUTHORIZE_URL}?{urlencode(params)}"

        # Open browser
        webbrowser.open(auth_url)
        print("Browser opened. Waiting for authorization...")

        # Start local HTTP server to capture callback
        server = self._start_callback_server()

        # Keep server running until token is received
        while not self.token:
            try:
                server.handle_request()
            except KeyboardInterrupt:
                print("\nSetup cancelled.")
                sys.exit(1)

        server.server_close()
        print(f"✓ OAuth setup complete! Token saved.")

    def _start_callback_server(self) -> HTTPServer:
        """Start HTTP server to capture OAuth callback."""

        parent_manager = self

        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                # Parse redirect URI query params
                parsed = urlparse(self.path)
                params = parse_qs(parsed.query)
                code = params.get("code", [None])[0]
                error = params.get("error", [None])[0]

                if error:
                    self._send_response(f"Error: {error}", 400)
                    return

                if not code:
                    self._send_response("No auth code received.", 400)
                    return

                # Exchange code for token
                try:
                    parent_manager._exchange_code_for_token(code)
                    self._send_response("✓ Authorization successful! You can close this window.", 200)
                except Exception as e:
                    self._send_response(f"Token exchange failed: {e}", 500)

            def _send_response(self, message: str, status: int):
                self.send_response(status)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                html = f"<html><body><h2>{message}</h2></body></html>"
                self.wfile.write(html.encode())

            def log_message(self, format, *args):
                pass  # Suppress logs

        server = HTTPServer(("localhost", OAUTH_SERVER_PORT), CallbackHandler)
        return server

    def _exchange_code_for_token(self, code: str):
        """Exchange authorization code for access token."""
        payload = {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": TICKTICK_CLIENT_ID,
            "client_secret": TICKTICK_CLIENT_SECRET,
            "redirect_uri": TICKTICK_REDIRECT_URI,
            "scope": "tasks:read tasks:write"
        }

        print("\nExchanging code for token...")
        resp = requests.post(self.OAUTH_TOKEN_URL, data=payload)

        if resp.status_code != 200:
            raise ValueError(
                f"Token exchange failed: {resp.status_code} {resp.reason}\nResponse body: {resp.text}"
            )

        data = resp.json()
        access_token = data.get("access_token")
        if not access_token:
            raise ValueError(f"No access_token in response: {data}")

        self.save_token(access_token)


if __name__ == "__main__":
    # CLI entry point: python -m src.auth setup
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "setup":
        TokenManager().cli_setup()
    else:
        print("Usage: python -m src.auth setup")
