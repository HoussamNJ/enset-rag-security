import secrets
import shutil

import pytest
from fastapi.testclient import TestClient

from app.auth.sessions import HASHER, Sessions
from app.config import MANIFEST, ROOT
from app.main import create_app
from app.rag.embeddings import MiniLM
from app.rag.library import Library


@pytest.fixture(scope="session")
def encoder():
    return MiniLM()


@pytest.fixture(scope="session")
def library(tmp_path_factory, encoder):
    root = tmp_path_factory.mktemp("enset")
    for level in ("public", "confidential"):
        shutil.copytree(ROOT / "data" / level, root / "data" / level)
    return Library(encoder, root, MANIFEST)


@pytest.fixture(scope="session")
def passwords():
    return {role: secrets.token_urlsafe() for role in ("user", "admin")}


@pytest.fixture(scope="session")
def hashes(passwords):
    return {role: HASHER.hash(p) for role, p in passwords.items()}


@pytest.fixture
def contexts():
    return []


@pytest.fixture
def client(library, hashes, contexts, monkeypatch):
    def generate(question, passages):
        contexts.append(passages)
        return {"answer": passages[0].text, "sources": [1]}

    monkeypatch.setattr("app.main.MODE", "ollama")
    with TestClient(create_app(library, Sessions(hashes), generate)) as c:
        yield c


@pytest.fixture
def auth(client, passwords):
    def headers(role):
        res = client.post(
            "/api/login", json={"username": role, "password": passwords[role]}
        )
        assert res.status_code == 200
        return {"Authorization": "Bearer " + res.json()["access_token"]}

    return headers
