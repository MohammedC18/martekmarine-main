"""Tests for Resend email integration (fire-and-forget from quote + forgot-password flows).

Strategy:
- Unit tests: call `emailer.send_*` directly with a monkeypatched `resend.Emails.send`
  so we capture the params dict and simulate both success and failure paths.
- Integration smoke: POST /api/quote and /api/auth/forgot-password over HTTP to confirm
  they STILL return the expected quick status codes (201/200) even when Resend fails —
  we can't monkeypatch the running server process from the client, so we only assert
  the API contract (latency + status).
"""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pytest
import requests
from pymongo import MongoClient

# Make backend package importable so we can unit-test emailer.py in-process.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import emailer  # noqa: E402
import resend  # noqa: E402


BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or "http://127.0.0.1:8000").rstrip("/")
API = f"{BASE_URL}/api"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")


# ---------------------- Unit tests: monkeypatched Resend ----------------------

class FakeSend:
    """Callable that records params and returns a canned Resend-like response."""

    def __init__(self, response=None, exc=None):
        self.calls = []
        self.response = response or {"id": "re_fake_" + uuid.uuid4().hex[:10]}
        self.exc = exc

    def __call__(self, params):
        self.calls.append(params)
        if self.exc:
            raise self.exc
        return self.response


@pytest.fixture(autouse=True)
def _ensure_api_key(monkeypatch):
    # Ensure emailer._configured() returns True for these tests unless overridden.
    monkeypatch.setenv("RESEND_API_KEY", os.environ.get("RESEND_API_KEY") or "re_test_dummy")
    yield


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if False else asyncio.run(coro)


class TestEmailerUnit:
    def test_send_quote_notification_params(self, monkeypatch):
        fake = FakeSend()
        monkeypatch.setattr(resend.Emails, "send", fake)
        monkeypatch.setenv("QUOTE_NOTIFICATIONS_TO", "info@martekmarineservices.com")
        monkeypatch.setenv("RESEND_FROM_ADDRESS", "onboarding@resend.dev")

        quote = {
            "id": "abcd1234-uuid",
            "name": "Alice",
            "company": "Acme Ships",
            "email": "alice@example.com",
            "phone": "+91 9999",
            "vessel": "MV TEST",
            "service": "Marine Pump Services",
            "message": "Need a quote for pump overhaul.",
        }
        asyncio.run(emailer.send_quote_notification(quote))

        assert len(fake.calls) == 1
        params = fake.calls[0]
        assert params["from"] == "onboarding@resend.dev"
        assert params["to"] == ["info@martekmarineservices.com"]
        assert params["reply_to"] == "alice@example.com"
        assert "New quote request" in params["subject"]
        assert "Marine Pump Services" in params["subject"]
        # HTML content should include the quote id (truncated), service, name/email/phone/vessel, message
        html = params["html"]
        assert quote["id"][:8] in html
        assert "Marine Pump Services" in html
        assert "Alice" in html
        assert "Acme Ships" in html
        assert "MV TEST" in html
        assert "alice@example.com" in html
        assert "+91 9999" in html
        assert "Need a quote for pump overhaul." in html
        # text alternative
        assert "alice@example.com" in params["text"]
        assert "Need a quote for pump overhaul." in params["text"]

    def test_send_quote_acknowledgement_params(self, monkeypatch):
        fake = FakeSend()
        monkeypatch.setattr(resend.Emails, "send", fake)
        monkeypatch.setenv("QUOTE_NOTIFICATIONS_TO", "info@martekmarineservices.com")
        monkeypatch.setenv("RESEND_FROM_ADDRESS", "onboarding@resend.dev")

        quote = {"id": "xyz9876-uuid", "name": "Bob", "email": "bob@example.com",
                 "service": "Separator Maintenance", "message": "Hi"}
        asyncio.run(emailer.send_quote_acknowledgement(quote))

        assert len(fake.calls) == 1
        p = fake.calls[0]
        assert p["to"] == ["bob@example.com"]
        assert p["reply_to"] == "info@martekmarineservices.com"
        assert "Martek Marine" in p["subject"]
        assert "Bob" in p["html"]
        assert "Separator Maintenance" in p["html"]

    def test_send_quote_acknowledgement_no_email_is_noop(self, monkeypatch):
        fake = FakeSend()
        monkeypatch.setattr(resend.Emails, "send", fake)
        asyncio.run(emailer.send_quote_acknowledgement({"id": "x", "name": "n"}))
        assert fake.calls == []

    def test_send_password_reset_params(self, monkeypatch):
        fake = FakeSend()
        monkeypatch.setattr(resend.Emails, "send", fake)
        monkeypatch.setenv("APP_PUBLIC_URL", "https://example.com")
        monkeypatch.setenv("RESEND_FROM_ADDRESS", "onboarding@resend.dev")

        asyncio.run(emailer.send_password_reset(email="user@example.com", token="TOK123", name="User X"))
        assert len(fake.calls) == 1
        p = fake.calls[0]
        assert p["to"] == ["user@example.com"]
        assert "Reset your Martek Marine password" == p["subject"]
        assert "https://example.com/reset-password?token=TOK123" in p["html"]
        assert "TOK123" in p["text"]
        assert "User X" in p["html"]

    def test_resend_exception_is_swallowed(self, monkeypatch, caplog):
        fake = FakeSend(exc=Exception("422 sandbox restriction"))
        monkeypatch.setattr(resend.Emails, "send", fake)
        # Should NOT raise
        with caplog.at_level("ERROR"):
            asyncio.run(emailer.send_quote_notification({
                "id": "i", "name": "n", "email": "x@y.com",
                "service": "s", "message": "m",
            }))
        assert any("Resend send failed" in rec.message for rec in caplog.records)

    def test_missing_api_key_skips_send(self, monkeypatch, caplog):
        fake = FakeSend()
        monkeypatch.setattr(resend.Emails, "send", fake)
        monkeypatch.setenv("RESEND_API_KEY", "")  # bogus / empty
        with caplog.at_level("WARNING"):
            result = asyncio.run(emailer.send_quote_notification({
                "id": "i", "name": "n", "email": "x@y.com",
                "service": "s", "message": "m",
            }))
        assert result is None
        assert fake.calls == []  # never called
        assert any("Email send skipped" in rec.message for rec in caplog.records)

    def test_password_reset_relative_link_when_no_public_url(self, monkeypatch):
        fake = FakeSend()
        monkeypatch.setattr(resend.Emails, "send", fake)
        monkeypatch.setenv("APP_PUBLIC_URL", "")
        asyncio.run(emailer.send_password_reset(email="u@example.com", token="ABC"))
        assert "/reset-password?token=ABC" in fake.calls[0]["html"]


# ---------------------- HTTP contract regression ----------------------

@pytest.fixture(scope="module")
def db():
    return MongoClient(MONGO_URL)[DB_NAME]


class TestQuoteApiContract:
    """POST /api/quote must return 201 fast even though it schedules 2 email tasks."""

    def test_post_quote_returns_201_immediately(self, db):
        import time
        payload = {
            "name": "TEST_EmailRegress",
            "email": f"test_email_{uuid.uuid4().hex[:6]}@example.com",
            "service": "Marine Pump Services",
            "message": "Test quote for email regression",
        }
        t0 = time.perf_counter()
        r = requests.post(f"{API}/quote", json=payload, timeout=10)
        elapsed = time.perf_counter() - t0
        assert r.status_code == 201, r.text
        assert elapsed < 5.0, f"Quote POST took {elapsed:.2f}s — email should be fire-and-forget"
        qid = r.json()["id"]
        # cleanup
        db.quote_requests.delete_one({"id": qid})


class TestForgotPasswordApiContract:
    """/api/auth/forgot-password is always 200; email is scheduled only when user exists."""

    def test_nonexistent_user_returns_200(self):
        r = requests.post(
            f"{API}/auth/forgot-password",
            json={"email": f"nope_{uuid.uuid4().hex[:6]}@example.com"},
            timeout=10,
        )
        assert r.status_code == 200
        assert r.json().get("ok") is True

    def test_existing_user_returns_200_and_stores_token(self, db):
        # seed a throwaway user (no password_hash needed — forgot-password only reads by email)
        user_id = f"user_TEST_FP_{uuid.uuid4().hex[:8]}"
        email = f"fp_{uuid.uuid4().hex[:6]}@example.com"
        db.users.insert_one({
            "user_id": user_id, "email": email, "name": "FP Test",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        try:
            r = requests.post(f"{API}/auth/forgot-password", json={"email": email}, timeout=10)
            assert r.status_code == 200
            # a reset token row should exist
            tok = db.password_reset_tokens.find_one({"email": email})
            assert tok is not None
            assert tok["user_id"] == user_id
            assert tok.get("used_at") is None
        finally:
            db.users.delete_many({"user_id": user_id})
            db.password_reset_tokens.delete_many({"email": email})
