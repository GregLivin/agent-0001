"""Founder-controlled Gmail integration for Buddy HQ.

The integration is deliberately disconnected by default. It requests the single
Gmail scope needed for message reading and label changes. Because that scope
also permits sending, every send path is hard-restricted to the founder address.
"""
from __future__ import annotations

import base64
import json
import secrets
import time
from email.message import EmailMessage
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from agent.config import settings
from agent.database import get_connection
from agent.activity import record_activity

router = APIRouter(prefix="/api/integrations/gmail", tags=["Gmail"])

GMAIL_MODIFY_SCOPE = "https://www.googleapis.com/auth/gmail.modify"
IDENTITY_SCOPES = ("openid", "email")
SERVICE_NAME = "agent-0001-gmail"
TOKEN_USERNAME = "refresh-token"
STATE_TTL_SECONDS = 600
_PENDING_FLOWS: dict[str, tuple[Any, float]] = {}


class TestSendRequest(BaseModel):
    subject: str = Field(default="Buddy Gmail connection test", min_length=1, max_length=180)


def initialize_gmail_schema() -> None:
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS gmail_integration (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                connected_email TEXT NOT NULL DEFAULT '',
                connected_at TEXT,
                last_test_at TEXT,
                last_test_status TEXT NOT NULL DEFAULT 'not_tested',
                delivery_enabled INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            INSERT OR IGNORE INTO gmail_integration (id) VALUES (1)
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS gmail_delivery_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_key TEXT NOT NULL UNIQUE,
                recipient_masked TEXT NOT NULL,
                status TEXT NOT NULL,
                gmail_message_id TEXT NOT NULL DEFAULT '',
                error_code TEXT NOT NULL DEFAULT '',
                attempted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


def _client_file() -> Path:
    value = getattr(settings, "gmail_oauth_client_file", "")
    if not value:
        raise HTTPException(status_code=503, detail="Gmail OAuth client file is not configured.")
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.is_file():
        raise HTTPException(status_code=503, detail="Gmail OAuth client file was not found.")
    return path


def _founder_email() -> str:
    value = getattr(settings, "gmail_founder_email", "").strip().lower()
    if not value or "@" not in value:
        raise HTTPException(status_code=503, detail="Founder Gmail address is not configured.")
    return value


def _keyring_backend():
    try:
        import keyring
        from keyring.backends.Windows import WinVaultKeyring
        backend = keyring.get_keyring()
        if not isinstance(backend, WinVaultKeyring):
            raise RuntimeError("Windows Credential Manager is not the active credential store.")
        return keyring
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Windows Credential Manager is unavailable; Gmail remains disconnected.") from exc


def _load_credentials():
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request as GoogleRequest
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Gmail dependencies are not installed yet.") from exc

    keyring = _keyring_backend()
    refresh_token = keyring.get_password(SERVICE_NAME, TOKEN_USERNAME)
    if not refresh_token:
        raise HTTPException(status_code=409, detail="Gmail is not connected.")
    try:
        client_data = json.loads(_client_file().read_text(encoding="utf-8"))
        client = client_data.get("web") or client_data.get("installed") or {}
        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client.get("client_id"),
            client_secret=client.get("client_secret"),
            scopes=[*IDENTITY_SCOPES, GMAIL_MODIFY_SCOPE],
        )
        credentials.refresh(GoogleRequest())
        return credentials
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Gmail credential refresh failed. Reconnect the account.") from exc


def _gmail_service():
    try:
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Gmail dependencies are not installed yet.") from exc
    return build("gmail", "v1", credentials=_load_credentials(), cache_discovery=False)


def _integration_row() -> dict[str, Any]:
    initialize_gmail_schema()
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM gmail_integration WHERE id = 1").fetchone()
        return dict(row)


def _extract_headers(payload: dict[str, Any]) -> dict[str, str]:
    return {item.get("name", "").lower(): item.get("value", "") for item in payload.get("headers", [])}


def _decode_body(payload: dict[str, Any]) -> str:
    chunks: list[str] = []
    mime = payload.get("mimeType", "")
    data = payload.get("body", {}).get("data")
    if data and (mime.startswith("text/plain") or not mime):
        try:
            chunks.append(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)).decode("utf-8", errors="replace"))
        except Exception:
            pass
    for part in payload.get("parts", []) or []:
        if part.get("mimeType") == "text/plain":
            part_data = part.get("body", {}).get("data")
            if part_data:
                try:
                    chunks.append(base64.urlsafe_b64decode(part_data + "=" * (-len(part_data) % 4)).decode("utf-8", errors="replace"))
                except Exception:
                    pass
        elif part.get("parts"):
            nested = _decode_body(part)
            if nested:
                chunks.append(nested)
    return "\n\n".join(chunks)[:100000]


@router.get("/status")
def gmail_status() -> dict[str, Any]:
    row = _integration_row()
    return {
        "connected": bool(row["connected_email"]),
        "connected_email": row["connected_email"],
        "connected_at": row["connected_at"],
        "last_test_at": row["last_test_at"],
        "last_test_status": row["last_test_status"],
        "delivery_enabled": bool(row["delivery_enabled"]),
        "delivery_supported": False,
        "delivery_note": "Automatic delivery remains disabled until the scheduler and test workflow are implemented and verified.",
    }


@router.post("/connect")
def gmail_connect() -> dict[str, str]:
    try:
        from google_auth_oauthlib.flow import Flow
    except ImportError as exc:
        raise HTTPException(status_code=503, detail="Gmail dependencies are not installed yet.") from exc

    redirect_uri = getattr(settings, "gmail_oauth_redirect_uri", "").strip()
    if not redirect_uri:
        raise HTTPException(status_code=503, detail="Gmail OAuth redirect URI is not configured.")
    try:
        flow = Flow.from_client_secrets_file(
            str(_client_file()),
            scopes=[*IDENTITY_SCOPES, GMAIL_MODIFY_SCOPE],
            redirect_uri=redirect_uri,
        )
        authorization_url, state = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            include_granted_scopes="false",
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Could not initialize Google OAuth.") from exc

    now = time.time()
    for old_state, (_, expiry) in list(_PENDING_FLOWS.items()):
        if expiry < now:
            _PENDING_FLOWS.pop(old_state, None)
    _PENDING_FLOWS[state] = (flow, now + STATE_TTL_SECONDS)
    return {"authorization_url": authorization_url}


@router.get("/callback")
def gmail_callback(request: Request, state: str = Query(...), error: str | None = None):
    pending = _PENDING_FLOWS.pop(state, None)
    if not pending or pending[1] < time.time():
        raise HTTPException(status_code=400, detail="OAuth state is invalid, expired, or already used.")
    if error:
        raise HTTPException(status_code=400, detail="Google authorization was not completed.")
    flow = pending[0]
    try:
        flow.fetch_token(authorization_response=str(request.url))
        credentials = flow.credentials
        granted = set(credentials.scopes or [])
        if GMAIL_MODIFY_SCOPE not in granted or any(
            scope.startswith("https://www.googleapis.com/auth/gmail.")
            and scope != GMAIL_MODIFY_SCOPE
            for scope in granted
        ):
            raise HTTPException(status_code=403, detail="Google granted an unexpected Gmail permission.")
        if not credentials.refresh_token:
            raise HTTPException(status_code=400, detail="Google did not return offline access. Reconnect and approve access.")
        from google.oauth2 import id_token
        from google.auth.transport.requests import Request as GoogleRequest
        client_data = json.loads(_client_file().read_text(encoding="utf-8"))
        client = client_data.get("web") or client_data.get("installed") or {}
        identity = id_token.verify_oauth2_token(credentials.id_token, GoogleRequest(), client.get("client_id"))
        account_email = str(identity.get("email", "")).strip().lower()
        if not identity.get("email_verified") or account_email != _founder_email():
            raise HTTPException(status_code=403, detail="The connected Google account does not match the configured founder email.")
        _keyring_backend().set_password(SERVICE_NAME, TOKEN_USERNAME, credentials.refresh_token)
        initialize_gmail_schema()
        with get_connection() as connection:
            connection.execute(
                """UPDATE gmail_integration SET connected_email = ?, connected_at = CURRENT_TIMESTAMP,
                   last_test_status = 'not_tested', delivery_enabled = 0, updated_at = CURRENT_TIMESTAMP WHERE id = 1""",
                (account_email,),
            )
        record_activity("gmail_connected", "Founder connected Gmail to Buddy HQ.", {"account": account_email, "scope": "gmail.modify"})
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Gmail authorization could not be verified. Check OAuth configuration and retry.") from exc
    return RedirectResponse(url="http://localhost:3000/gmail?gmail=connected", status_code=303)


@router.post("/disconnect")
def gmail_disconnect() -> dict[str, bool]:
    _keyring_backend().delete_password(SERVICE_NAME, TOKEN_USERNAME)
    with get_connection() as connection:
        connection.execute(
            """UPDATE gmail_integration SET connected_email = '', connected_at = NULL,
               delivery_enabled = 0, last_test_status = 'not_tested', updated_at = CURRENT_TIMESTAMP WHERE id = 1"""
        )
    record_activity("gmail_disconnected", "Founder disconnected Gmail from Buddy HQ.")
    return {"connected": False}


@router.get("/messages")
def gmail_messages(
    q: str = Query(default="in:inbox", max_length=500),
    page_token: str | None = Query(default=None, max_length=2000),
    max_results: int = Query(default=30, ge=1, le=50),
) -> dict[str, Any]:
    try:
        response = _gmail_service().users().messages().list(
            userId="me", q=q, pageToken=page_token, maxResults=max_results
        ).execute()
        items = []
        service = _gmail_service()
        for item in response.get("messages", []):
            msg = service.users().messages().get(
                userId="me", id=item["id"], format="metadata",
                metadataHeaders=["From", "To", "Subject", "Date"]
            ).execute()
            headers = _extract_headers(msg.get("payload", {}))
            labels = msg.get("labelIds", [])
            items.append({
                "id": msg["id"], "thread_id": msg.get("threadId", ""),
                "sender": headers.get("from", ""), "recipient": headers.get("to", ""),
                "subject": headers.get("subject", "(no subject)"), "date": headers.get("date", ""),
                "snippet": msg.get("snippet", ""), "unread": "UNREAD" in labels,
                "starred": "STARRED" in labels,
            })
        return {"messages": items, "next_page_token": response.get("nextPageToken")}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Gmail message list request failed.") from exc


@router.get("/messages/{message_id}")
def gmail_message(message_id: str) -> dict[str, Any]:
    try:
        msg = _gmail_service().users().messages().get(userId="me", id=message_id, format="full").execute()
        headers = _extract_headers(msg.get("payload", {}))
        return {
            "id": msg["id"], "thread_id": msg.get("threadId", ""),
            "sender": headers.get("from", ""), "recipient": headers.get("to", ""),
            "subject": headers.get("subject", "(no subject)"), "date": headers.get("date", ""),
            "body": _decode_body(msg.get("payload", {})),
            "labels": msg.get("labelIds", []),
        }
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Gmail message could not be opened.") from exc


class LabelAction(BaseModel):
    action: str = Field(pattern="^(mark_read|mark_unread|star|unstar|archive)$")


@router.post("/messages/{message_id}/action")
def gmail_message_action(message_id: str, payload: LabelAction) -> dict[str, bool]:
    add_labels: list[str] = []
    remove_labels: list[str] = []
    if payload.action == "mark_read":
        remove_labels = ["UNREAD"]
    elif payload.action == "mark_unread":
        add_labels = ["UNREAD"]
    elif payload.action == "star":
        add_labels = ["STARRED"]
    elif payload.action == "unstar":
        remove_labels = ["STARRED"]
    elif payload.action == "archive":
        remove_labels = ["INBOX"]
    try:
        _gmail_service().users().messages().modify(
            userId="me", id=message_id,
            body={"addLabelIds": add_labels, "removeLabelIds": remove_labels},
        ).execute()
        record_activity("gmail_message_action", "Founder changed a Gmail message label.", {"action": payload.action, "message_id": message_id})
        return {"success": True}
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Gmail message action failed.") from exc


class FounderOnlySend(BaseModel):
    subject: str = Field(min_length=1, max_length=180)
    body: str = Field(min_length=1, max_length=50000)


@router.post("/send-founder-test")
def gmail_send_founder_test(payload: FounderOnlySend) -> dict[str, Any]:
    """Manual founder-triggered test; no arbitrary recipient is accepted."""
    account = _integration_row()["connected_email"].strip().lower()
    recipient = _founder_email()
    if not account or account != recipient:
        raise HTTPException(status_code=403, detail="Connected Gmail account must match the founder address.")
    try:
        service = _gmail_service()
        message = EmailMessage()
        message["To"] = recipient
        message["Subject"] = payload.subject
        message.set_content(payload.body)
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
        sent = service.users().messages().send(userId="me", body={"raw": raw}).execute()
        with get_connection() as connection:
            connection.execute(
                """UPDATE gmail_integration SET last_test_at = CURRENT_TIMESTAMP,
                   last_test_status = 'sent', updated_at = CURRENT_TIMESTAMP WHERE id = 1"""
            )
        record_activity("gmail_test_sent", "Founder-triggered Gmail test was sent to the founder address.", {"message_id": sent.get("id", "")})
        return {"sent": True, "recipient": recipient, "message_id": sent.get("id", "")}
    except HTTPException:
        raise
    except Exception as exc:
        with get_connection() as connection:
            connection.execute(
                """UPDATE gmail_integration SET last_test_at = CURRENT_TIMESTAMP,
                   last_test_status = 'failed', updated_at = CURRENT_TIMESTAMP WHERE id = 1"""
            )
        raise HTTPException(status_code=502, detail="Gmail test email failed.") from exc
