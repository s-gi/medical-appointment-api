import pytest
from pydantic import ValidationError

from app.config import Settings

STRONG = "a" * 64


def make(**values):
    # _env_file=None: ignore any local .env so the test only sees what it passes
    return Settings(_env_file=None, **values)


def test_strong_secrets_accepted():
    settings = make(secret_key=STRONG, encryption_key=STRONG)
    assert settings.secret_key.get_secret_value() == STRONG


@pytest.mark.parametrize("missing", ["SECRET_KEY", "ENCRYPTION_KEY"])
def test_missing_secret_refused(monkeypatch, missing):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("ENCRYPTION_KEY", raising=False)
    values = {"secret_key": STRONG, "encryption_key": STRONG}
    values.pop(missing.lower())
    with pytest.raises(ValidationError):
        make(**values)


@pytest.mark.parametrize("weak", [
    "",
    "short",
    "change-me-in-production-use-long-random-string",
    "change-me-32-byte-key-for-prod!",
    "<secret key>",
])
def test_weak_or_placeholder_secret_refused(weak):
    with pytest.raises(ValidationError):
        make(secret_key=weak, encryption_key=STRONG)
    with pytest.raises(ValidationError):
        make(secret_key=STRONG, encryption_key=weak)


def test_admin_password_optional_and_placeholder_refused():
    assert make(secret_key=STRONG, encryption_key=STRONG).admin_password is None
    with pytest.raises(ValidationError):
        make(secret_key=STRONG, encryption_key=STRONG, admin_password="ChangeThisPassword123!")


def test_secrets_not_leaked_in_repr():
    settings = make(secret_key=STRONG, encryption_key=STRONG)
    assert STRONG not in repr(settings)


def test_admin_email_has_no_default():
    assert make(secret_key=STRONG, encryption_key=STRONG).admin_email is None


def test_admin_password_requires_admin_email():
    with pytest.raises(ValidationError):
        make(secret_key=STRONG, encryption_key=STRONG, admin_password="a-real-Passw0rd!-for-tests")
    settings = make(secret_key=STRONG, encryption_key=STRONG,
                    admin_password="a-real-Passw0rd!-for-tests", admin_email="owner@example.com")
    assert settings.admin_email == "owner@example.com"
