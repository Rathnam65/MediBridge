import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.main import app
from scripts.provision_account import provision_account


def test_provisioned_account_can_sign_in_and_password_is_hashed(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "provisioned-account.sqlite")
    monkeypatch.setattr(database, "DATABASE_URL", None)
    monkeypatch.setattr(database, "REQUIRE_POSTGRES", False)
    database.init_db()

    user_id = provision_account(
        "Coder.Example@Example.org",
        "  Authorized Coder  ",
        "secure-test-password",
    )

    connection = database.conn()
    stored = connection.execute(
        "SELECT id,email,full_name,password_hash FROM users WHERE id=?",
        (user_id,),
    ).fetchone()
    connection.close()
    assert stored["email"] == "coder.example@example.org"
    assert stored["full_name"] == "Authorized Coder"
    assert stored["password_hash"].startswith("pbkdf2_sha256$600000$")
    assert stored["password_hash"] != "secure-test-password"

    with TestClient(app) as client:
        response = client.post("/api/auth/login", json={
            "email": "CODER.EXAMPLE@example.org",
            "password": "secure-test-password",
        })
    assert response.status_code == 200
    assert response.json()["user"]["id"] == user_id


def test_provisioning_rejects_duplicate_and_invalid_accounts(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB", tmp_path / "provisioning-validation.sqlite")
    monkeypatch.setattr(database, "DATABASE_URL", None)
    monkeypatch.setattr(database, "REQUIRE_POSTGRES", False)
    database.init_db()
    provision_account("coder@example.org", "Authorized Coder", "valid-password")

    with pytest.raises(ValueError, match="already exists"):
        provision_account("CODER@example.org", "Another Coder", "valid-password")
    with pytest.raises(ValueError, match="valid email"):
        provision_account("invalid-email", "Authorized Coder", "valid-password")
    with pytest.raises(ValueError, match="Password must"):
        provision_account("another@example.org", "Authorized Coder", "short")
