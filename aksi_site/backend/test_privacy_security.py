import re

from fastapi.testclient import TestClient

from aksi_site.backend import app as app_module


def test_public_identity_and_prompt_do_not_embed_personal_profile_data(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "DB_PATH", tmp_path / "aksi-test.sqlite3")
    with TestClient(app_module.app) as client:
        response = client.get("/api/identity")
        assert response.status_code == 200
        body = response.json()
        assert body["manifest"]["configured_identity"] == "AKSI local instance."
        assert not re.search(r"\b\d{2}\.\d{2}\.\d{4}\b", app_module.build_system_prompt())
        assert "Профиль владельца:" not in app_module.build_system_prompt()
        purpose = client.get("/api/purpose")
        assert purpose.status_code == 200
        assert purpose.json()["owner"] == {"profile": "not configured"}
        assert purpose.json()["life_path"] is None


def test_cors_is_configured_with_an_allowlist_and_without_credentials():
    middleware = next(
        item for item in app_module.app.user_middleware
        if item.cls.__name__ == "CORSMiddleware"
    )
    assert middleware.kwargs["allow_origins"] == app_module.CORS_ORIGINS
    assert middleware.kwargs["allow_credentials"] is False
    assert "*" not in middleware.kwargs["allow_origins"]


def test_public_purpose_ui_handles_unconfigured_owner_profile(tmp_path, monkeypatch):
    frontend = app_module.FRONTEND_DIR / "index.html"
    source = frontend.read_text(encoding="utf-8")
    assert "Профиль владельца не настроен." in source
    assert "data.owner.full_name" not in source
    assert "data.owner.birth_date" not in source
    assert "data.life_path != null" in source
