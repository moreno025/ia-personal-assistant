"""Test the verification of tokens with invented keys: no Supabase, no network."""

import base64
import io
import json
import logging
import time
import urllib.request
from typing import Any
from urllib.error import URLError
from uuid import UUID

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

from adapters.outbound.supabase_sessions import SupabaseSessions
from application.access import InvalidSessionError, SessionsUnavailableError

URL = "https://project.example"
USER = "00000000-0000-4000-8000-00000000000a"
OTHER_USER = "00000000-0000-4000-8000-00000000000b"
PRIVATE_KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_KEY = ec.generate_private_key(ec.SECP256R1())


def public_keys(**keys: ec.EllipticCurvePrivateKey) -> bytes:
    """Return the document that Supabase publishes, with one key per name."""
    return json.dumps(
        {
            "keys": [
                ECAlgorithm.to_jwk(key.public_key(), as_dict=True)
                | {"kid": name, "alg": "ES256", "use": "sig"}
                for name, key in keys.items()
            ]
        }
    ).encode()


def create_token(
    key: Any = PRIVATE_KEY,
    algorithm: str = "ES256",
    key_id: str | None = "first",
    without: str | None = None,
    **changes: object,
) -> str:
    """Create a token that is accepted, except for the changes received."""
    now = int(time.time())
    claims: dict[str, object] = {
        "iss": f"{URL}/auth/v1",
        "aud": "authenticated",
        "sub": USER,
        "iat": now,
        "exp": now + 3600,
    }
    claims |= changes
    claims.pop(without or "", None)
    headers = {"kid": key_id} if key_id else None
    return jwt.encode(claims, key, algorithm=algorithm, headers=headers)


def replace_user(token: str) -> str:
    """Change the content of a token and keep its signature."""
    header, content, signature = token.split(".")
    claims = json.loads(base64.urlsafe_b64decode(content + "=="))
    changed = json.dumps(claims | {"sub": OTHER_USER}).encode()
    content = base64.urlsafe_b64encode(changed).rstrip(b"=").decode()
    return f"{header}.{content}.{signature}"


class FakeSupabase:
    """Publish keys or fail, count the downloads and control the clock."""

    def __init__(self) -> None:
        self.answer: bytes | Exception = public_keys(first=PRIVATE_KEY)
        self.addresses: list[str] = []
        self.now = 1000.0

    def open(
        self, opener: object, request: urllib.request.Request, timeout: float
    ) -> io.BytesIO:
        self.addresses.append(request.full_url)
        if isinstance(self.answer, Exception):
            raise self.answer
        return io.BytesIO(self.answer)


@pytest.fixture
def supabase(monkeypatch: pytest.MonkeyPatch) -> FakeSupabase:
    fake = FakeSupabase()
    monkeypatch.setattr(
        urllib.request.OpenerDirector,
        "open",
        lambda opener, request, timeout: fake.open(opener, request, timeout),
    )
    monkeypatch.setattr(time, "monotonic", lambda: fake.now)
    return fake


@pytest.mark.parametrize("url", [URL, f"{URL}/"])
def test_valid_token_returns_its_user(url: str, supabase: FakeSupabase) -> None:
    assert SupabaseSessions(url).user_of(create_token()) == UUID(USER)
    assert supabase.addresses == [f"{URL}/auth/v1/.well-known/jwks.json"]


def test_small_difference_between_clocks_is_accepted(supabase: FakeSupabase) -> None:
    now = int(time.time())
    sessions = SupabaseSessions(URL)

    assert sessions.user_of(create_token(exp=now - 5)) == UUID(USER)
    assert sessions.user_of(create_token(iat=now + 5)) == UUID(USER)


@pytest.mark.parametrize(
    ("token", "reason"),
    [
        (create_token(exp=int(time.time()) - 60), "ExpiredSignatureError"),
        (replace_user(create_token()), "InvalidSignatureError"),
        (create_token(key=OTHER_KEY), "InvalidSignatureError"),
        (create_token(iss="https://other.example/auth/v1"), "InvalidIssuerError"),
        (create_token(without="iss"), "MissingRequiredClaimError"),
        (create_token(aud="anon"), "InvalidAudienceError"),
        (create_token(without="aud"), "MissingRequiredClaimError"),
        (create_token(without="sub"), "MissingRequiredClaimError"),
        (create_token(without="exp"), "MissingRequiredClaimError"),
        (create_token(sub="someone"), "ValueError"),
        (create_token(key=None, algorithm="none"), "InvalidAlgorithmError"),
        (create_token(key="s" * 32, algorithm="HS256"), "InvalidAlgorithmError"),
        (create_token(key_id=None), "InvalidTokenError"),
        (create_token(key_id="unknown"), "PyJWKClientError"),
        ("not-a-token", "DecodeError"),
        ("", "DecodeError"),
    ],
)
def test_token_that_is_not_valid_is_rejected_for_its_reason(
    token: str,
    reason: str,
    supabase: FakeSupabase,
    caplog: pytest.LogCaptureFixture,
) -> None:
    with pytest.raises(InvalidSessionError) as error:
        SupabaseSessions(URL).user_of(token)

    assert str(error.value) == ""
    assert caplog.messages == [f"Session rejected: {reason}"]


@pytest.mark.parametrize(
    "answer",
    [
        URLError("private cause"),
        TimeoutError("private cause"),
        b"<html>private cause</html>",
        b"[]",
        b'{"keys": []}',
    ],
)
def test_no_public_keys_is_not_the_fault_of_the_token(
    answer: bytes | Exception,
    supabase: FakeSupabase,
    caplog: pytest.LogCaptureFixture,
) -> None:
    supabase.answer = answer

    with pytest.raises(SessionsUnavailableError):
        SupabaseSessions(URL).user_of(create_token())

    assert "Public keys not available" in caplog.text
    assert "private cause" not in caplog.text


def test_keys_are_reused_during_a_short_interruption(supabase: FakeSupabase) -> None:
    sessions = SupabaseSessions(URL)
    sessions.user_of(create_token())
    supabase.answer = URLError("stopped")

    supabase.now += 60
    assert sessions.user_of(create_token()) == UUID(USER)
    assert len(supabase.addresses) == 1

    supabase.now += 300
    with pytest.raises(SessionsUnavailableError):
        sessions.user_of(create_token())


def test_new_signing_key_is_accepted_without_restarting(supabase: FakeSupabase) -> None:
    sessions = SupabaseSessions(URL)
    sessions.user_of(create_token())
    supabase.answer = public_keys(first=PRIVATE_KEY, second=OTHER_KEY)
    supabase.now += 60

    token = create_token(key=OTHER_KEY, key_id="second")

    assert sessions.user_of(token) == UUID(USER)


def test_new_key_that_cannot_be_downloaded_is_not_the_fault_of_the_token(
    supabase: FakeSupabase,
) -> None:
    sessions = SupabaseSessions(URL)
    sessions.user_of(create_token())
    supabase.answer = URLError("stopped")
    supabase.now += 60

    with pytest.raises(SessionsUnavailableError):
        sessions.user_of(create_token(key=OTHER_KEY, key_id="second"))


def test_invented_keys_do_not_cause_a_download_each(supabase: FakeSupabase) -> None:
    sessions = SupabaseSessions(URL)
    sessions.user_of(create_token())
    supabase.now += 60

    for number in range(5):
        with pytest.raises(InvalidSessionError):
            sessions.user_of(create_token(key_id=f"invented-{number}"))

    assert len(supabase.addresses) == 2


def test_log_has_nothing_private(
    supabase: FakeSupabase, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    sessions = SupabaseSessions(URL)
    tokens = [
        create_token(),
        create_token(exp=1),
        create_token(key_id="private-key-id"),
        create_token(iss="https://other.example"),
        create_token(sub="private-user"),
    ]

    for token in tokens:
        try:
            sessions.user_of(token)
        except InvalidSessionError:
            pass

    assert len(caplog.messages) == 4
    for private in (*tokens, USER, "private", ".example"):
        assert private not in caplog.text
