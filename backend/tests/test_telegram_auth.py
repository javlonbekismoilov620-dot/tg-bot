from __future__ import annotations

import json
import time
from urllib.parse import urlencode

import pytest

from marifa.api.telegram_auth import InitDataError, sign_init_data, verify_init_data

TOKEN = "123456:TEST-TOKEN-for-marifa-tests"


def make_init_data(
    user_id: int = 777,
    *,
    auth_date: int | None = None,
    token: str = TOKEN,
    extra: dict[str, str] | None = None,
) -> str:
    fields = {
        "query_id": "AAH-test",
        "user": json.dumps(
            {"id": user_id, "first_name": "Javlonbek", "username": "javlon", "language_code": "uz"},
            separators=(",", ":"),
        ),
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        **(extra or {}),
    }
    fields["hash"] = sign_init_data(fields, token)
    return urlencode(fields)


def test_valid_init_data_is_accepted() -> None:
    data = verify_init_data(make_init_data(), TOKEN, max_age_seconds=3600)
    assert data.user.id == 777
    assert data.user.username == "javlon"
    assert data.query_id == "AAH-test"


def test_extra_fields_are_covered_by_signature() -> None:
    raw = make_init_data(extra={"start_param": "ref_abc", "signature": "ed25519sig"})
    assert verify_init_data(raw, TOKEN, max_age_seconds=3600).start_param == "ref_abc"


def test_tampered_user_is_rejected() -> None:
    raw = make_init_data(user_id=777).replace("777", "778")
    with pytest.raises(InitDataError, match="bad signature"):
        verify_init_data(raw, TOKEN, max_age_seconds=3600)


def test_wrong_bot_token_is_rejected() -> None:
    with pytest.raises(InitDataError):
        verify_init_data(make_init_data(token="999:OTHER"), TOKEN, max_age_seconds=3600)


def test_expired_init_data_is_rejected() -> None:
    old = int(time.time()) - 7200
    with pytest.raises(InitDataError, match="expired"):
        verify_init_data(make_init_data(auth_date=old), TOKEN, max_age_seconds=3600)


def test_future_auth_date_is_rejected() -> None:
    future = int(time.time()) + 3600
    with pytest.raises(InitDataError, match="future"):
        verify_init_data(make_init_data(auth_date=future), TOKEN, max_age_seconds=3600)


@pytest.mark.parametrize(
    "raw",
    ["", "user=%7B%7D&auth_date=1", "hash=abc&hash=def", "x" * 9000],
)
def test_malformed_init_data_is_rejected(raw: str) -> None:
    with pytest.raises(InitDataError):
        verify_init_data(raw, TOKEN, max_age_seconds=3600)
