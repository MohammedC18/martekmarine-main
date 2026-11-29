"""Auth + /quotes/me tests for Martek Marine.

We bypass /api/auth/session (which requires a real Emergent session_id) by
seeding a user + user_session directly in Mongo, then sending
`Authorization: Bearer <token>`.
"""
import os
import uuid
import time
from datetime import datetime, timezone, timedelta

import pytest
import requests
from pymongo import MongoClient


BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or "http://127.0.0.1:8000").rstrip("/")
API = f"{BASE_URL}/api"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")


@pytest.fixture(scope="module")
def db():
    c = MongoClient(MONGO_URL)
    return c[DB_NAME]


@pytest.fixture(scope="module")
def seeded(db):
    user_id = f"user_TEST_{uuid.uuid4().hex[:8]}"
    email = f"test.owner+{uuid.uuid4().hex[:6]}@example.com"
    token = f"test_session_TEST_{uuid.uuid4().hex}"
    db.users.insert_one({
        "user_id": user_id,
        "email": email,
        "name": "Test Owner",
        "picture": "https://via.placeholder.com/64",
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    db.user_sessions.insert_one({
        "session_token": token,
        "user_id": user_id,
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    yield {"user_id": user_id, "email": email, "token": token}
    # cleanup
    db.user_sessions.delete_many({"user_id": user_id})
    db.users.delete_many({"user_id": user_id})
    db.quote_requests.delete_many({"$or": [{"user_id": user_id}, {"email": email}]})


@pytest.fixture
def s():
    sess = requests.Session()
    sess.headers.update({"Content-Type": "application/json"})
    return sess


# ---------- Unauthenticated ----------
class TestUnauth:
    def test_auth_me_no_header_401(self, s):
        r = s.get(f"{API}/auth/me")
        assert r.status_code == 401

    def test_quotes_me_no_header_401(self, s):
        r = s.get(f"{API}/quotes/me")
        assert r.status_code == 401

    def test_auth_me_invalid_token_401(self, s):
        r = s.get(f"{API}/auth/me", headers={"Authorization": "Bearer definitely-not-real"})
        assert r.status_code == 401


# ---------- Seeded Bearer auth ----------
class TestSeededAuth:
    def test_auth_me_with_bearer(self, s, seeded):
        r = s.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {seeded['token']}"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["user_id"] == seeded["user_id"]
        assert data["email"] == seeded["email"]
        assert data["name"] == "Test Owner"
        assert data["picture"] == "https://via.placeholder.com/64"

    def test_quotes_me_empty_initially(self, s, seeded):
        r = s.get(f"{API}/quotes/me", headers={"Authorization": f"Bearer {seeded['token']}"})
        assert r.status_code == 200
        assert r.json() == []


# ---------- Quote POST anonymous vs authed ----------
class TestQuoteAttribution:
    def test_post_quote_anon_has_null_user(self, s, seeded):
        payload = {
            "name": "TEST_Anon",
            "email": f"anon_{uuid.uuid4().hex[:6]}@example.com",
            "service": "Separator Maintenance",
            "message": "Anon submission",
        }
        r = s.post(f"{API}/quote", json=payload)
        assert r.status_code == 201, r.text
        data = r.json()
        assert data["user_id"] is None
        assert data["user_email"] is None
        pytest.anon_quote_id = data["id"]

    def test_post_quote_with_bearer_attaches_user(self, s, seeded):
        payload = {
            "name": "TEST_Authed",
            "email": seeded["email"],
            "service": "Marine Pump Services",
            "message": "Authed submission",
        }
        r = s.post(f"{API}/quote", json=payload,
                   headers={"Authorization": f"Bearer {seeded['token']}"})
        assert r.status_code == 201, r.text
        data = r.json()
        assert data["user_id"] == seeded["user_id"]
        assert data["user_email"] == seeded["email"]
        pytest.authed_quote_id = data["id"]

    def test_quotes_me_returns_only_own(self, s, seeded):
        r = s.get(f"{API}/quotes/me",
                  headers={"Authorization": f"Bearer {seeded['token']}"})
        assert r.status_code == 200
        items = r.json()
        ids = {q["id"] for q in items}
        assert getattr(pytest, "authed_quote_id", None) in ids
        # anon quote (different email) MUST NOT be in list
        assert getattr(pytest, "anon_quote_id", None) not in ids
        for q in items:
            assert (q.get("user_id") == seeded["user_id"]) or (q.get("email") == seeded["email"])


# ---------- Legacy anonymous quote linking by email ----------
class TestLegacyLinking:
    def test_legacy_anon_quote_visible_via_email_match(self, s, db, seeded):
        # Insert a legacy anon quote with matching email but no user_id
        legacy_id = str(uuid.uuid4())
        db.quote_requests.insert_one({
            "id": legacy_id,
            "name": "TEST_Legacy",
            "email": seeded["email"],  # matches seeded user email
            "service": "Plate Heat Exchanger Service",
            "message": "Legacy anon quote",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": "new",
            "reply": None,
            "user_id": None,
            "user_email": None,
        })
        r = s.get(f"{API}/quotes/me",
                  headers={"Authorization": f"Bearer {seeded['token']}"})
        assert r.status_code == 200
        ids = {q["id"] for q in r.json()}
        assert legacy_id in ids, "Legacy anon quote with matching email should appear via $or email match"


# ---------- Invalid /auth/session ----------
class TestInvalidSessionExchange:
    def test_post_auth_session_invalid_returns_401(self, s):
        r = s.post(f"{API}/auth/session", json={"session_id": "definitely-not-a-real-session-id-xyz"})
        # backend calls emergent auth which will reject → 401 (or 502 if provider down)
        assert r.status_code in (401, 502), r.text


# ---------- Logout ----------
class TestLogout:
    def test_logout_deletes_session(self, s, db):
        # seed a fresh throwaway session
        user_id = f"user_TEST_LO_{uuid.uuid4().hex[:6]}"
        email = f"lo_{uuid.uuid4().hex[:6]}@example.com"
        token = f"test_session_LO_{uuid.uuid4().hex}"
        db.users.insert_one({
            "user_id": user_id, "email": email, "name": "LO", "picture": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        db.user_sessions.insert_one({
            "session_token": token, "user_id": user_id,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        try:
            # confirm authed
            r = s.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert r.status_code == 200
            # logout
            r = s.post(f"{API}/auth/logout", headers={"Authorization": f"Bearer {token}"})
            assert r.status_code == 200
            # session should be gone
            r = s.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert r.status_code == 401
            assert db.user_sessions.find_one({"session_token": token}) is None
        finally:
            db.users.delete_many({"user_id": user_id})
            db.user_sessions.delete_many({"session_token": token})
