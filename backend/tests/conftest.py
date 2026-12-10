"""Shared fixtures for the backend test suite.

Two things matter here:

* ``DATABASE_URL`` is redirected to a throwaway SQLite file *before* anything
  imports ``backend.database`` -- the engine is built at import time, so a
  later override would have no effect.  The suite therefore never touches the
  development ``ayucare.db``.
* No fixture talks to OpenRouter.  Anything that would call the model is
  monkeypatched, so the suite is deterministic and offline.
"""
from __future__ import annotations

import json
import os
import tempfile
import uuid

# --- must run before any backend import -------------------------------------
_TEST_DB = os.path.join(tempfile.gettempdir(), f"ayucare_pytest_{os.getpid()}.db")
for _suffix in ("", "-journal", "-wal", "-shm"):
    try:
        os.remove(_TEST_DB + _suffix)
    except OSError:
        pass
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
# Keep the model offline and quiet: a non-empty placeholder key lets the SDK
# client construct itself, while every test that would reach the network
# monkeypatches llm_call.  An empty string is rejected by the SDK at import.
os.environ.setdefault("OPENROUTER_API_KEY", "test-key-offline")
os.environ.setdefault("LLM_TIMEOUT", "5")
# ---------------------------------------------------------------------------

import pytest  # noqa: E402

from backend.main import app  # noqa: E402  (engine already bound to the test DB)


class ApiClient:
    """Thin wrapper that attaches the bearer token to every request."""

    def __init__(self, client, token: str | None = None):
        self._client = client
        self.token = token

    def _headers(self, extra: dict | None = None) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if extra:
            headers.update(extra)
        return headers

    def get(self, path: str, **kwargs):
        return self._client.get(path, headers=self._headers(), **kwargs)

    def post(self, path: str, body=None, **kwargs):
        data = None if body is None else json.dumps(body)
        return self._client.post(
            path, data=data, headers=self._headers(), **kwargs
        )

    def patch(self, path: str, body=None, **kwargs):
        data = None if body is None else json.dumps(body)
        return self._client.patch(
            path, data=data, headers=self._headers(), **kwargs
        )

    def delete(self, path: str, body=None, **kwargs):
        data = None if body is None else json.dumps(body)
        return self._client.delete(
            path, data=data, headers=self._headers(), **kwargs
        )

    @staticmethod
    def json(response) -> dict:
        return json.loads(response.data.decode("utf-8") or "{}")


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as raw:
        yield raw


@pytest.fixture()
def api(client) -> ApiClient:
    """An unauthenticated API client."""
    return ApiClient(client)


@pytest.fixture()
def user_api(client) -> ApiClient:
    """A freshly registered, logged-in client (new user every time)."""
    token = register_and_login(ApiClient(client))
    return ApiClient(client, token)


@pytest.fixture()
def other_user_api(client) -> ApiClient:
    """A second, unrelated user -- used for isolation checks."""
    token = register_and_login(ApiClient(client))
    return ApiClient(client, token)


def register_and_login(api: ApiClient) -> str:
    """Create a unique account and return its access token."""
    stamp = uuid.uuid4().hex[:10]
    email = f"pytest.{stamp}@example.com"
    password = "TestPass123!"

    res = api.post("/api/auth/register", {
        "name": f"PyTest {stamp}",
        "email": email,
        "password": password,
        "password_confirm": password,
        "consent_terms": True,
        "consent_privacy": True,
        "consent_medical": True,
        "consent_data_processing": True,
    })
    if res.status_code not in (200, 201):
        raise AssertionError(
            f"register failed ({res.status_code}): {res.data[:300]!r}"
        )

    res = api.post("/api/auth/login", {"email": email, "password": password})
    if res.status_code != 200:
        raise AssertionError(
            f"login failed ({res.status_code}): {res.data[:300]!r}"
        )
    token = api.json(res).get("tokens", {}).get("access_token")
    if not token:
        raise AssertionError(f"no access token: {res.data[:300]!r}")
    return token


# --- answer builders ---------------------------------------------------------

def prakriti_answers(choice: str = "a") -> dict:
    """All 12 Prakriti questions answered with the same option.

    ``a`` = Vata trait, ``b`` = Pitta, ``c`` = Kapha, ``d`` = balanced/mixed.
    """
    return {str(qid): choice for qid in range(1, 13)}


def vikriti_answers(yes_ids=()) -> dict:
    """All 30 Vikriti questions answered ``no`` except the ids in ``yes_ids``."""
    yes = set(yes_ids)
    return {
        str(qid): ("yes" if qid in yes else "no")
        for qid in range(101, 131)
    }


def full_answers(prakriti_choice: str = "a", yes_ids=()) -> dict:
    """A complete 42-answer set."""
    answers = prakriti_answers(prakriti_choice)
    answers.update(vikriti_answers(yes_ids))
    return answers
