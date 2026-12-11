import json

import pytest

from core.auth import authenticate, create_user, ensure_demo_accounts, load_users, users_path


def test_demo_accounts_created_once(tmp_path):
    assert ensure_demo_accounts(tmp_path) is True
    assert ensure_demo_accounts(tmp_path) is False
    assert {u.username for u in load_users(tmp_path)} == {"admin", "demo"}


def test_login_and_wrong_password(tmp_path):
    ensure_demo_accounts(tmp_path)
    assert authenticate(tmp_path, "Demo", "Demo@2026").display_name == "Demo Reviewer"
    assert authenticate(tmp_path, "demo", "wrong") is None
    assert authenticate(tmp_path, "nobody", "Demo@2026") is None


def test_password_is_not_stored_in_clear(tmp_path):
    create_user(tmp_path, "kiran", "S3cret-pass")
    text = users_path(tmp_path).read_text()
    assert "S3cret-pass" not in text
    assert json.loads(text)["users"][0]["salt"]


def test_validation(tmp_path):
    create_user(tmp_path, "kiran", "S3cret-pass")
    with pytest.raises(ValueError):
        create_user(tmp_path, "kiran", "another-pass")
    with pytest.raises(ValueError):
        create_user(tmp_path, "k", "S3cret-pass")
    with pytest.raises(ValueError):
        create_user(tmp_path, "newuser", "short")
