"""OpenAI Codex OAuth2 PKCE client for LifeOS."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import secrets
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any

import keyring

logger = logging.getLogger(__name__)
_keyring_unavailable_logged = False

KEYRING_SERVICE = "lifeos-codex"
KEYRING_TOKEN_KEY = "tokens"
KEYRING_APIKEY_KEY = "api_key"

REDIRECT_PORT = 9876
REDIRECT_URI = f"http://localhost:{REDIRECT_PORT}/callback"

AUTH_ENDPOINT = "https://auth.openai.com/authorize"
TOKEN_ENDPOINT = "https://auth.openai.com/token"
API_COMPLETIONS_ENDPOINT = "https://api.openai.com/v1/completions"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _safe_get_password(service: str, username: str) -> str | None:
    global _keyring_unavailable_logged
    try:
        return keyring.get_password(service, username)
    except Exception as exc:  # pragma: no cover - depends on local keychain availability
        if not _keyring_unavailable_logged:
            logger.warning("Keyring access is unavailable; Codex auth will stay disabled. %s", exc)
            _keyring_unavailable_logged = True
        return None


def _safe_set_password(service: str, username: str, password: str) -> bool:
    global _keyring_unavailable_logged
    try:
        keyring.set_password(service, username, password)
        return True
    except Exception as exc:  # pragma: no cover - depends on local keychain availability
        if not _keyring_unavailable_logged:
            logger.warning("Keyring access is unavailable; Codex auth cannot be stored. %s", exc)
            _keyring_unavailable_logged = True
        return False


class CodexClient:
    def __init__(self, client_id: str = "") -> None:
        from lifeos import config

        self.client_id = client_id or config.get("ai.codex_client_id", "")

    def is_authenticated(self) -> bool:
        """Check if we have a stored token or API key."""
        token_json = _safe_get_password(KEYRING_SERVICE, KEYRING_TOKEN_KEY)
        api_key = _safe_get_password(KEYRING_SERVICE, KEYRING_APIKEY_KEY)
        return bool(token_json or api_key)

    def set_api_key(self, key: str) -> None:
        """Store an API key directly (fallback if OAuth isn't available)."""
        if _safe_set_password(KEYRING_SERVICE, KEYRING_APIKEY_KEY, key):
            logger.info("Codex API key stored in keyring.")

    def authenticate(self) -> None:
        """Full OAuth2 PKCE flow. Falls back to API key storage if OAuth fails."""
        if not self.client_id:
            logger.warning(
                "No Codex client_id configured. Set ai.codex_client_id in config or use set_api_key()."
            )
            return

        verifier_bytes = secrets.token_bytes(32)
        code_verifier = _b64url(verifier_bytes)
        challenge_bytes = hashlib.sha256(code_verifier.encode()).digest()
        code_challenge = _b64url(challenge_bytes)
        state = secrets.token_urlsafe(16)

        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": REDIRECT_URI,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "state": state,
            "scope": "openid profile email",
        }
        auth_url = AUTH_ENDPOINT + "?" + urllib.parse.urlencode(params)

        received: dict[str, str] = {}

        class CallbackHandler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                parsed = urllib.parse.urlparse(self.path)
                qs = urllib.parse.parse_qs(parsed.query)
                received["code"] = qs.get("code", [""])[0]
                received["state"] = qs.get("state", [""])[0]
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"<h1>LifeOS: Authenticated! You can close this tab.</h1>")

            def log_message(self, *args: Any) -> None:
                pass

        try:
            server = HTTPServer(("localhost", REDIRECT_PORT), CallbackHandler)
        except OSError as exc:
            logger.warning("Could not start callback server: %s. Use set_api_key() instead.", exc)
            return

        server_thread = Thread(target=server.handle_request, daemon=True)
        server_thread.start()

        try:
            webbrowser.open(auth_url)
        except Exception:
            logger.warning("Could not open browser. Visit: %s", auth_url)

        server_thread.join(timeout=120)

        code = received.get("code")
        if not code:
            logger.warning("No auth code received. OAuth flow timed out or was cancelled.")
            return

        if received.get("state") != state:
            logger.error("State mismatch — possible CSRF. Aborting.")
            return

        token_data = urllib.parse.urlencode({
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "client_id": self.client_id,
            "code_verifier": code_verifier,
        }).encode()

        try:
            req = urllib.request.Request(TOKEN_ENDPOINT, data=token_data, method="POST")
            req.add_header("Content-Type", "application/x-www-form-urlencoded")
            with urllib.request.urlopen(req, timeout=30) as resp:
                tokens: dict[str, Any] = json.loads(resp.read())
                tokens["expires_at"] = time.time() + tokens.get("expires_in", 3600)
                if _safe_set_password(KEYRING_SERVICE, KEYRING_TOKEN_KEY, json.dumps(tokens)):
                    logger.info("Codex authentication successful.")
        except Exception as exc:
            logger.warning(
                "Token exchange failed (%s). The Codex OAuth endpoint may not be available. "
                "Use set_api_key() to authenticate with an API key instead.",
                exc,
            )

    def refresh_if_needed(self) -> None:
        """Check token expiry and refresh if < 5 minutes remaining."""
        token_json = _safe_get_password(KEYRING_SERVICE, KEYRING_TOKEN_KEY)
        if not token_json:
            return
        try:
            tokens: dict[str, Any] = json.loads(token_json)
        except json.JSONDecodeError:
            return

        expires_at = tokens.get("expires_at", 0)
        if time.time() >= expires_at - 300:
            refresh_token = tokens.get("refresh_token")
            if not refresh_token:
                logger.warning("Token expired and no refresh_token available. Re-authenticate.")
                return
            data = urllib.parse.urlencode({
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self.client_id,
            }).encode()
            try:
                req = urllib.request.Request(TOKEN_ENDPOINT, data=data, method="POST")
                req.add_header("Content-Type", "application/x-www-form-urlencoded")
                with urllib.request.urlopen(req, timeout=30) as resp:
                    new_tokens: dict[str, Any] = json.loads(resp.read())
                    new_tokens["expires_at"] = time.time() + new_tokens.get("expires_in", 3600)
                    _safe_set_password(KEYRING_SERVICE, KEYRING_TOKEN_KEY, json.dumps(new_tokens))
            except Exception as exc:
                logger.warning("Token refresh failed: %s", exc)

    def _get_bearer_token(self) -> str | None:
        self.refresh_if_needed()
        token_json = _safe_get_password(KEYRING_SERVICE, KEYRING_TOKEN_KEY)
        if token_json:
            try:
                tokens = json.loads(token_json)
                return tokens.get("access_token")
            except json.JSONDecodeError:
                pass
        return _safe_get_password(KEYRING_SERVICE, KEYRING_APIKEY_KEY)

    def complete(self, prompt: str, context: str = "") -> str:
        """Call Codex API and return the completion string."""
        full_prompt = f"{context}\n\n{prompt}" if context else prompt
        bearer = self._get_bearer_token()
        if not bearer:
            return "[Codex not authenticated. Use the Login button or set_api_key().]"

        payload = json.dumps({
            "model": "code-davinci-002",
            "prompt": full_prompt,
            "max_tokens": 512,
        }).encode()

        req = urllib.request.Request(
            API_COMPLETIONS_ENDPOINT,
            data=payload,
            method="POST",
        )
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {bearer}")

        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                result: dict[str, Any] = json.loads(resp.read())
                choices = result.get("choices", [])
                if choices:
                    return choices[0].get("text", "")
                return "[No completion returned]"
        except urllib.error.HTTPError as exc:
            return f"[Codex API error {exc.code}: {exc.reason}]"
        except Exception as exc:
            return f"[Codex request failed: {exc}]"
