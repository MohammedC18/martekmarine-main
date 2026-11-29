"""Backend API tests for Martek Marine Services site.
Covers: root, quote (POST/GET + validation), contact (POST/GET), status (POST/GET).
"""
import os
import uuid
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or "http://127.0.0.1:8000"
BASE_URL = BASE_URL.rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------- Root ----------
class TestRoot:
    def test_root_welcome(self, session):
        r = session.get(f"{API}/")
        assert r.status_code == 200
        data = r.json()
        assert "message" in data
        assert "Martek Marine" in data["message"]


# ---------- Quote ----------
class TestQuote:
    def test_create_quote_minimum_payload(self, session):
        payload = {
            "name": f"TEST_Capt {uuid.uuid4().hex[:6]}",
            "email": f"test_{uuid.uuid4().hex[:6]}@example.com",
            "service": "Separator Maintenance",
            "message": "Need spare parts for Alfa Laval separator.",
        }
        r = session.post(f"{API}/quote", json=payload)
        assert r.status_code == 201, r.text
        data = r.json()
        assert "id" in data and isinstance(data["id"], str) and len(data["id"]) > 0
        assert "created_at" in data
        assert data["name"] == payload["name"]
        assert data["email"] == payload["email"]
        assert data["service"] == payload["service"]
        assert data["message"] == payload["message"]
        pytest.created_quote_id = data["id"]
        pytest.created_quote_email = data["email"]

    def test_create_quote_full_payload(self, session):
        payload = {
            "name": f"TEST_Full {uuid.uuid4().hex[:6]}",
            "company": "Fleet Co",
            "email": f"test_full_{uuid.uuid4().hex[:6]}@example.com",
            "phone": "+1 555 1234",
            "vessel": "MV Test",
            "service": "Plate Heat Exchanger Service",
            "message": "Regasketing required at Singapore port.",
        }
        r = session.post(f"{API}/quote", json=payload)
        assert r.status_code == 201, r.text
        data = r.json()
        assert data["company"] == "Fleet Co"
        assert data["vessel"] == "MV Test"

    def test_get_quote_list_requires_auth(self, session):
        # Admin list is auth-gated (PII protection). Anonymous callers get 401.
        r = session.get(f"{API}/quote")
        assert r.status_code == 401

    @pytest.mark.parametrize("missing_field", ["name", "email", "service", "message"])
    def test_quote_missing_required_returns_422(self, session, missing_field):
        payload = {
            "name": "TEST_X",
            "email": "x@example.com",
            "service": "Marine Pump Services",
            "message": "needs parts",
        }
        payload.pop(missing_field)
        r = session.post(f"{API}/quote", json=payload)
        assert r.status_code == 422, f"expected 422 for missing {missing_field}, got {r.status_code}: {r.text}"

    def test_quote_invalid_email_returns_422(self, session):
        payload = {
            "name": "TEST_BadEmail",
            "email": "not-an-email",
            "service": "Marine Pump Services",
            "message": "needs parts",
        }
        r = session.post(f"{API}/quote", json=payload)
        assert r.status_code == 422


# ---------- Contact ----------
class TestContact:
    def test_create_contact(self, session):
        payload = {
            "name": f"TEST_Contact {uuid.uuid4().hex[:6]}",
            "email": f"contact_{uuid.uuid4().hex[:6]}@example.com",
            "message": "Hello, need info about ports we cover.",
        }
        r = session.post(f"{API}/contact", json=payload)
        assert r.status_code == 201, r.text
        data = r.json()
        assert "id" in data and "created_at" in data
        assert data["name"] == payload["name"]
        pytest.created_contact_id = data["id"]

    def test_get_contacts_includes_created(self, session):
        if not hasattr(pytest, "created_contact_id"):
            pytest.skip("create test did not run")
        r = session.get(f"{API}/contact")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, list)
        ids = [c.get("id") for c in data]
        assert pytest.created_contact_id in ids

    def test_contact_missing_required_returns_422(self, session):
        r = session.post(f"{API}/contact", json={"name": "TEST_X"})
        assert r.status_code == 422


# ---------- Status (regression) ----------
class TestStatus:
    def test_create_status(self, session):
        r = session.post(f"{API}/status", json={"client_name": f"TEST_{uuid.uuid4().hex[:6]}"})
        assert r.status_code == 200
        data = r.json()
        assert "id" in data and "timestamp" in data
        assert data["client_name"].startswith("TEST_")

    def test_get_status_list(self, session):
        r = session.get(f"{API}/status")
        assert r.status_code == 200
        assert isinstance(r.json(), list)
