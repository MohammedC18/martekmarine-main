"""Tests for native email + password auth for Martek Marine.

Covers: /api/auth/signup, /api/auth/login, /api/auth/forgot-password,
/api/auth/reset-password, brute-force lockout, session invalidation on reset,
Google-only account attaching password, /api/quotes/me attribution.
"""
import os
import uuid
from datetime import datetime, timezone, timedelta

import pytest
import requests
from pymongo import MongoClient


def _load_backend_url():
    v = (os.environ.get("REACT_APP_BACKEND_URL") or "").strip()
    if v:
        return v.rstrip("/")
    env_path = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", ".env")
    try:
        with open(env_path) as f:
            for line in f:
                if line.startswith("REACT_APP_BACKEND_URL="):
                    val = line.split("=", 1)[1].strip().rstrip("/")
                    if val:
                        return val
    except Exception:
        pass
    return "http://127.0.0.1:8000"


BASE_URL = _load_backend_url()
API = f"{BASE_URL}/api"

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")

PW = "Str0ngPass!"  # >= 8 chars


@pytest.fixture(scope="module")
def db():
    return MongoClient(MONGO_URL)[DB_NAME]


@pytest.fixture(scope="module", autouse=True)
def _cleanup(db):
    """Clean any leftover TEST_/qa_ data before and after the whole module run."""

    def _wipe():
        emails = list(
            db.users.find(
                {"email": {"$regex": "^(TEST_|qa_)", "$options": "i"}},
                {"_id": 0, "email": 1, "user_id": 1},
            )
        )
        user_ids = [u["user_id"] for u in emails]
        email_list = [u["email"] for u in emails]
        if user_ids:
            db.user_sessions.delete_many({"user_id": {"$in": user_ids}})
            db.password_reset_tokens.delete_many({"user_id": {"$in": user_ids}})
            db.quote_requests.delete_many({"user_id": {"$in": user_ids}})
        if email_list:
            db.quote_requests.delete_many({"email": {"$in": email_list}})
            db.login_attempts.delete_many(
                {"identifier": {"$regex": "|".join([e.lower() for e in email_list])}}
            )
        db.users.delete_many({"email": {"$regex": "^(TEST_|qa_)", "$options": "i"}})

    yield
    _wipe()


def _fresh_email(prefix="qa_"):
    return f"{prefix}{uuid.uuid4().hex[:10]}@example.com"


def _s():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------- Signup ----------
class TestSignup:
    def test_signup_fresh_returns_user_and_cookie(self, db):
        s = _s()
        email = _fresh_email()
        r = s.post(f"{API}/auth/signup", json={"email": email, "password": PW, "name": "TEST User"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["user"]["email"] == email
        assert body["user"]["name"] == "TEST User"
        assert body["session_token"]
        assert s.cookies.get("session_token") == body["session_token"]

        # /auth/me via cookie
        me = s.get(f"{API}/auth/me")
        assert me.status_code == 200
        assert me.json()["email"] == email

        # user persisted with password_hash
        u = db.users.find_one({"email": email})
        assert u and u.get("password_hash", "").startswith("$2")

    def test_signup_duplicate_email_returns_409(self):
        s = _s()
        email = _fresh_email()
        r1 = s.post(f"{API}/auth/signup", json={"email": email, "password": PW})
        assert r1.status_code == 200
        r2 = _s().post(f"{API}/auth/signup", json={"email": email, "password": PW})
        assert r2.status_code == 409
        assert "exist" in r2.json()["detail"].lower()

    def test_signup_short_password_422(self):
        r = _s().post(f"{API}/auth/signup", json={"email": _fresh_email(), "password": "short"})
        assert r.status_code == 422

    def test_signup_attaches_password_to_google_only_user(self, db):
        # Seed a Google-only user (no password_hash)
        email = _fresh_email()
        user_id = f"user_qa_{uuid.uuid4().hex[:10]}"
        db.users.insert_one({
            "user_id": user_id,
            "email": email,
            "name": "Google User",
            "picture": "https://x/y.png",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        r = _s().post(f"{API}/auth/signup", json={"email": email, "password": PW, "name": "Ignored"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["user"]["user_id"] == user_id  # same canonical id
        u = db.users.find_one({"email": email})
        assert u["user_id"] == user_id
        assert u.get("password_hash", "").startswith("$2")
        # only one user doc with that email
        assert db.users.count_documents({"email": email}) == 1


# ---------- Login ----------
class TestLogin:
    def test_login_success_sets_cookie(self):
        s = _s()
        email = _fresh_email()
        s.post(f"{API}/auth/signup", json={"email": email, "password": PW})
        s.cookies.clear()
        r = s.post(f"{API}/auth/login", json={"email": email, "password": PW})
        assert r.status_code == 200, r.text
        assert r.json()["user"]["email"] == email
        assert s.cookies.get("session_token")
        me = s.get(f"{API}/auth/me")
        assert me.status_code == 200

    def test_login_wrong_password_401(self):
        email = _fresh_email()
        _s().post(f"{API}/auth/signup", json={"email": email, "password": PW})
        r = _s().post(f"{API}/auth/login", json={"email": email, "password": "wrongpass!"})
        assert r.status_code == 401

    def test_brute_force_lockout(self, db):
        email = _fresh_email()
        _s().post(f"{API}/auth/signup", json={"email": email, "password": PW})
        s = _s()
        # 5 failures
        for i in range(5):
            r = s.post(f"{API}/auth/login", json={"email": email, "password": "badpass"})
            assert r.status_code == 401, f"attempt {i}: {r.status_code}"
        # 6th should be locked (429)
        r = s.post(f"{API}/auth/login", json={"email": email, "password": PW})
        assert r.status_code == 429, r.text
        assert "min" in r.json()["detail"].lower()
        # Cleanup lockout so other tests aren't affected
        db.login_attempts.delete_many({"identifier": {"$regex": email.lower()}})


# ---------- Forgot / Reset password ----------
class TestForgotReset:
    def test_forgot_password_unknown_email_returns_200(self, db):
        r = _s().post(f"{API}/auth/forgot-password", json={"email": _fresh_email("qa_nouser_")})
        assert r.status_code == 200
        assert r.json()["ok"] is True

    def test_forgot_password_creates_reset_token(self, db):
        email = _fresh_email()
        _s().post(f"{API}/auth/signup", json={"email": email, "password": PW})
        r = _s().post(f"{API}/auth/forgot-password", json={"email": email})
        assert r.status_code == 200
        tok = db.password_reset_tokens.find_one({"email": email})
        assert tok and tok["used_at"] is None
        exp = datetime.fromisoformat(tok["expires_at"])
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        # ~30 min TTL
        delta = exp - datetime.now(timezone.utc)
        assert 25 * 60 < delta.total_seconds() < 35 * 60

    def test_reset_password_invalidates_old_sessions_and_autologs_in(self, db):
        email = _fresh_email()
        # sign up (session A)
        s_old = _s()
        s_old.post(f"{API}/auth/signup", json={"email": email, "password": PW})
        old_token = s_old.cookies.get("session_token")
        assert s_old.get(f"{API}/auth/me").status_code == 200

        # request reset
        _s().post(f"{API}/auth/forgot-password", json={"email": email})
        tok_doc = db.password_reset_tokens.find_one(
            {"email": email, "used_at": None}, sort=[("created_at", -1)]
        )
        assert tok_doc
        token = tok_doc["token"]

        # reset — auto-login as session B
        s_new = _s()
        r = s_new.post(f"{API}/auth/reset-password", json={"token": token, "password": "NewPass1234!"})
        assert r.status_code == 200, r.text
        assert s_new.cookies.get("session_token")
        assert s_new.cookies.get("session_token") != old_token
        assert s_new.get(f"{API}/auth/me").status_code == 200

        # OLD cookie must be invalid (session deleted)
        old_bearer = _s()
        old_bearer.headers.update({"Authorization": f"Bearer {old_token}"})
        assert old_bearer.get(f"{API}/auth/me").status_code == 401

        # Old password no longer works, new one does
        assert _s().post(f"{API}/auth/login", json={"email": email, "password": PW}).status_code == 401
        assert _s().post(f"{API}/auth/login", json={"email": email, "password": "NewPass1234!"}).status_code == 200

        # Token can't be reused
        r2 = _s().post(f"{API}/auth/reset-password", json={"token": token, "password": "AnotherOne1!"})
        assert r2.status_code == 400

    def test_reset_password_invalid_token_400(self):
        r = _s().post(f"{API}/auth/reset-password", json={"token": "not-a-real-token-xyz-1234", "password": "AnotherOne1!"})
        assert r.status_code == 400

    def test_reset_password_expired_token_400(self, db):
        email = _fresh_email()
        _s().post(f"{API}/auth/signup", json={"email": email, "password": PW})
        # Insert an expired token manually
        token = f"qa_expired_{uuid.uuid4().hex}"
        user = db.users.find_one({"email": email})
        db.password_reset_tokens.insert_one({
            "token": token,
            "user_id": user["user_id"],
            "email": email,
            "expires_at": (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat(),
            "created_at": (datetime.now(timezone.utc) - timedelta(minutes=40)).isoformat(),
            "used_at": None,
        })
        r = _s().post(f"{API}/auth/reset-password", json={"token": token, "password": "OkPassword1!"})
        assert r.status_code == 400


# ---------- Logout ----------
class TestLogoutFlow:
    def test_logout_deletes_session(self):
        email = _fresh_email()
        s = _s()
        s.post(f"{API}/auth/signup", json={"email": email, "password": PW})
        assert s.get(f"{API}/auth/me").status_code == 200
        r = s.post(f"{API}/auth/logout")
        assert r.status_code == 200
        # session removed — cookie may still be sent but backend rejects
        assert s.get(f"{API}/auth/me").status_code == 401


# ---------- Regression: Emergent Google ----------
class TestEmergentSessionRegression:
    def test_invalid_session_id_returns_401_or_502(self):
        r = _s().post(f"{API}/auth/session", json={"session_id": "definitely-not-real-xyz"})
        assert r.status_code in (401, 502)


# ---------- Quote attribution ----------
class TestQuoteAttribution:
    def test_quote_authed_attaches_user_and_shows_in_quotes_me(self):
        email = _fresh_email()
        s = _s()
        signup = s.post(f"{API}/auth/signup", json={"email": email, "password": PW, "name": "Q User"})
        user_id = signup.json()["user"]["user_id"]

        payload = {
            "name": "TEST_QuoteAuthed",
            "email": email,
            "service": "Separator Maintenance",
            "message": "Authed via cookie",
        }
        r = s.post(f"{API}/quote", json=payload)
        assert r.status_code == 201, r.text
        assert r.json()["user_id"] == user_id
        assert r.json()["user_email"] == email

        me_q = s.get(f"{API}/quotes/me")
        assert me_q.status_code == 200
        ids = [q["id"] for q in me_q.json()]
        assert r.json()["id"] in ids

    def test_quote_anonymous_public_and_null_user(self):
        payload = {
            "name": "TEST_QAnon",
            "email": _fresh_email("qa_anon_"),
            "service": "Marine Pump Services",
            "message": "Anon submission",
        }
        r = _s().post(f"{API}/quote", json=payload)
        assert r.status_code == 201
        assert r.json()["user_id"] is None
        assert r.json()["user_email"] is None
