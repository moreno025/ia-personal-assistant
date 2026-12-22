"""Show an access token of the configured Supabase project, to use it in /docs.

Usage, from the root of the repository:
    uv run --directory api python get_token.py
"""

import sys
from getpass import getpass

import httpx

from config import Settings

TIMEOUT_SECONDS = 10.0


class SignInError(Exception):
    """There is no token. Its message can be shown."""


def request_token(
    url: str,
    key: str,
    email: str,
    password: str,
    transport: httpx.BaseTransport | None = None,
) -> str:
    """Sign in and return the access token."""
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS, transport=transport) as client:
            response = client.post(
                f"{url.rstrip('/')}/auth/v1/token",
                params={"grant_type": "password"},
                headers={"apikey": key},
                json={"email": email, "password": password},
            )
    except httpx.HTTPError:
        raise SignInError("Supabase does not respond. Is it running?") from None
    if response.status_code == 400:
        raise SignInError("Wrong email or password")
    if response.status_code != 200:
        raise SignInError(f"Supabase rejected the request: {response.status_code}")
    return str(response.json()["access_token"])


def main() -> int:
    """Ask for the credentials and show the token."""
    settings = Settings()
    print("Email: ", end="", file=sys.stderr, flush=True)
    email = input().strip()
    password = getpass("Password: ")
    try:
        token = request_token(
            settings.supabase_url,
            settings.supabase_secret_key.get_secret_value(),
            email,
            password,
        )
    except SignInError as error:
        print(error, file=sys.stderr)
        return 1
    print(token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
