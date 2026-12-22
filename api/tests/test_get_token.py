"""Test the command that signs in, with a simulated connection."""

import json

import httpx
import pytest

import get_token
from get_token import SignInError, main, request_token

URL = "https://project.example/"
KEY = "private-key"
PASSWORD = "private-password"


def sign_in(handler: httpx.MockTransport) -> str:
    return request_token(URL, KEY, "dev@example.com", PASSWORD, handler)


def test_token_is_requested_with_the_password_only_in_the_body() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"access_token": "token", "other": "x"})

    assert sign_in(httpx.MockTransport(handler)) == "token"
    [request] = requests
    assert str(request.url) == (
        "https://project.example/auth/v1/token?grant_type=password"
    )
    assert request.headers["apikey"] == KEY
    assert json.loads(request.content) == {
        "email": "dev@example.com",
        "password": PASSWORD,
    }


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (400, "Wrong email or password"),
        (401, "Supabase rejected the request: 401"),
        (429, "Supabase rejected the request: 429"),
    ],
)
def test_rejection_reveals_nothing(status: int, message: str) -> None:
    body = {"msg": f"{KEY} {PASSWORD}"}

    with pytest.raises(SignInError) as error:
        sign_in(httpx.MockTransport(lambda _: httpx.Response(status, json=body)))

    assert str(error.value) == message


def test_no_connection_reveals_nothing() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"{KEY} {PASSWORD}")

    with pytest.raises(SignInError, match="does not respond"):
        sign_in(httpx.MockTransport(handler))


@pytest.mark.parametrize("works", [True, False])
def test_command_shows_only_the_token_or_the_error(
    works: bool, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    class FakeSettings:
        supabase_url = URL

        class supabase_secret_key:
            @staticmethod
            def get_secret_value() -> str:
                return KEY

    def fake_request(url: str, key: str, email: str, password: str) -> str:
        assert (url, key, email, password) == (URL, KEY, "dev@example.com", PASSWORD)
        if not works:
            raise SignInError("Wrong email or password")
        return "token"

    monkeypatch.setattr(get_token, "Settings", FakeSettings)
    monkeypatch.setattr(get_token, "request_token", fake_request)
    monkeypatch.setattr(get_token, "getpass", lambda prompt: PASSWORD)
    monkeypatch.setattr("builtins.input", lambda: " dev@example.com ")

    code = main()

    output = capsys.readouterr()
    assert code == (0 if works else 1)
    assert output.out == ("token\n" if works else "")
    assert PASSWORD not in output.err
    assert KEY not in output.err
