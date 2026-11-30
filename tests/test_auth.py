"""Bearer-token authentication on the HTTP API (offline: fake pipeline)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.auth import AuthConfigError, _parse, hash_token
from app.api.main import app, get_pipeline
from tests.test_api import FakePipeline

TOK = {"analyst": "tok-analyst-0001", "manager": "tok-manager-0002", "admin": "tok-admin-0003"}


def _entries() -> str:
    return ",".join([
        f"{hash_token(TOK['analyst'])}:analyst",
        f"{hash_token(TOK['manager'])}:manager:south",
        f"{hash_token(TOK['admin'])}:admin",
    ])


@pytest.fixture
def secured(monkeypatch):
    monkeypatch.setenv("T2S_AUTH_TOKENS", _entries())
    fake = FakePipeline()
    app.dependency_overrides[get_pipeline] = lambda: fake
    with TestClient(app) as c:
        c.fake = fake
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def open_client(monkeypatch):
    monkeypatch.delenv("T2S_AUTH_TOKENS", raising=False)
    monkeypatch.delenv("T2S_AUTH_TOKENS_FILE", raising=False)
    fake = FakePipeline()
    app.dependency_overrides[get_pipeline] = lambda: fake
    with TestClient(app) as c:
        c.fake = fake
        yield c
    app.dependency_overrides.clear()


def hdr(role):
    return {"Authorization": f"Bearer {TOK[role]}"}


def test_disabled_by_default_keeps_demo_behaviour(open_client):
    r = open_client.post("/query", json={"role": "admin", "question": "q"})
    assert r.status_code == 200
    assert open_client.get("/health").json()["auth"] is False


def test_health_reports_auth_on_and_stays_public(secured):
    r = secured.get("/health")
    assert r.status_code == 200 and r.json()["auth"] is True


def test_query_requires_a_token(secured):
    r = secured.post("/query", json={"role": "analyst", "question": "q"})
    assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"
    assert secured.fake.calls == []


@pytest.mark.parametrize("header", ["Bearer nope", "Basic abc", "Bearer ", "bearer"])
def test_bad_credentials_rejected(secured, header):
    r = secured.post("/query", json={"role": "analyst", "question": "q"}, headers={"Authorization": header})
    assert r.status_code == 401 and secured.fake.calls == []


def test_valid_token_runs_as_its_own_role(secured):
    r = secured.post("/query", json={"role": "analyst", "question": "q"}, headers=hdr("analyst"))
    assert r.status_code == 200
    assert secured.fake.calls[-1][1:3] == ("analyst", None)


def test_manager_region_comes_from_the_token(secured):
    r = secured.post("/query", json={"role": "manager", "question": "q"}, headers=hdr("manager"))
    assert r.status_code == 200
    assert secured.fake.calls[-1][1:3] == ("manager", "south")


def test_cannot_claim_a_higher_role(secured):
    r = secured.post("/query", json={"role": "admin", "question": "q"}, headers=hdr("analyst"))
    assert r.status_code == 403 and secured.fake.calls == []


def test_cannot_claim_another_region(secured):
    r = secured.post("/query", json={"role": "manager", "region": "north", "question": "q"}, headers=hdr("manager"))
    assert r.status_code == 403 and secured.fake.calls == []


def test_stating_the_same_region_is_fine(secured):
    r = secured.post("/query", json={"role": "manager", "region": "south", "question": "q"}, headers=hdr("manager"))
    assert r.status_code == 200


def test_audit_is_admin_only(secured):
    assert secured.get("/audit").status_code == 401
    assert secured.get("/audit", headers=hdr("analyst")).status_code == 403
    assert secured.get("/audit", headers=hdr("manager")).status_code == 403
    assert secured.get("/audit", headers=hdr("admin")).status_code == 200


def test_layer_override_still_gated_when_authenticated(secured):
    r = secured.post("/query", json={"role": "admin", "question": "q", "layers": ["sandbox"]}, headers=hdr("admin"))
    assert r.status_code == 403


def test_broken_config_fails_closed(monkeypatch):
    monkeypatch.setenv("T2S_AUTH_TOKENS", "not-a-valid-entry")
    fake = FakePipeline()
    app.dependency_overrides[get_pipeline] = lambda: fake
    try:
        with TestClient(app) as c:
            r = c.post("/query", json={"role": "admin", "question": "q"})
            assert r.status_code == 503 and fake.calls == []
            assert c.get("/health").json()["auth"] is True
    finally:
        app.dependency_overrides.clear()


def test_tokens_file(monkeypatch, tmp_path):
    f = tmp_path / "tokens.txt"
    f.write_text(f"# comment\n{hash_token(TOK['admin'])}:admin\n\n", encoding="utf-8")
    monkeypatch.delenv("T2S_AUTH_TOKENS", raising=False)
    monkeypatch.setenv("T2S_AUTH_TOKENS_FILE", str(f))
    fake = FakePipeline()
    app.dependency_overrides[get_pipeline] = lambda: fake
    try:
        with TestClient(app) as c:
            assert c.post("/query", json={"role": "admin", "question": "q"}, headers=hdr("admin")).status_code == 200
    finally:
        app.dependency_overrides.clear()


D = "a" * 64


@pytest.mark.parametrize("entry", [
    "x", f"{D}", f"{D}:root", f"{D}:manager", f"{D}:manager:mars", f"{D}:analyst:north",
    "zz" + "a" * 62 + ":analyst", "a" * 63 + ":analyst", f"{D}:analyst:north:extra",
])
def test_invalid_entries_rejected(entry):
    with pytest.raises(AuthConfigError):
        _parse([entry])


def test_valid_entries_parse():
    got = _parse([f"{D}:analyst", f"{'b' * 64}:manager:east", "# c", ""])
    assert got[D].role == "analyst" and got["b" * 64].region == "east"
