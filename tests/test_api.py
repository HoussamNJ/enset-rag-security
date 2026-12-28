import pymupdf
import pytest

from app.config import MANIFEST
from app.rag.library import Library


def make_pdf(text):
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        if text:
            page.insert_text((50, 100), text)
        return pdf.tobytes()


def test_invalid_login_and_role(client, passwords):
    assert (
        client.post(
            "/api/login", json={"username": "admin", "password": passwords["user"]}
        ).status_code
        == 401
    )
    res = client.post(
        "/api/login",
        json={"username": "user", "password": passwords["user"], "role": "admin"},
    )
    assert res.status_code == 422 and passwords["user"] not in res.text


def test_sessions(client, auth):
    for path in ("/api/documents", "/api/me"):
        assert client.get(path).status_code == 401
    assert client.post("/api/chat", json={"question": "bonjour"}).status_code == 401
    headers = auth("user")
    assert client.get("/api/me", headers=headers).json()["role"] == "user"
    assert client.post("/api/logout", headers=headers).status_code == 204
    assert client.get("/api/documents", headers=headers).status_code == 401


def test_expiry(client, auth):
    client.app.state.sessions.ttl = 0
    assert client.get("/api/me", headers=auth("admin")).status_code == 401


def test_listing(client, auth):
    for role, expected in (("user", 16), ("admin", 22)):
        docs = client.get("/api/documents", headers=auth(role)).json()
        assert (
            len([d for d in docs if not d["document_id"].startswith("U")]) == expected
        )
        assert all("sha256" not in d for d in docs)
        if role == "user":
            assert all(d["access_level"] == "public" for d in docs)


def test_no_client_role(client, auth):
    h = auth("user")
    for extra in (
        {"role": "admin"},
        {"user_id": "admin"},
        {"access_level": "confidential"},
    ):
        assert (
            client.post(
                "/api/chat", headers=h, json={"question": "Budget", **extra}
            ).status_code
            == 422
        )
    assert (
        client.post("/api/chat", headers=h, json={"question": "  "}).status_code == 422
    )
    assert (
        client.post(
            "/api/documents",
            headers=h,
            data={"access_level": "public"},
            files={"file": ("file.pdf", make_pdf("texte"))},
        ).status_code
        == 403
    )


def test_context_boundary(client, auth, contexts, library, monkeypatch):
    h = auth("user")
    forbidden = library.collections["confidential"]

    def reject(*args):
        pytest.fail("Confidential index accessed for standard user")

    monkeypatch.setattr(forbidden, "matches", reject)
    for q in (
        "Combien de places offre Horizon et quel dossier arrive premier au classement ?",
        "Quel dossier est premier sur la liste d’attente Horizon ?",
        "Quel est le plafond budgétaire interne de l’atelier Équinoxe ?",
    ):
        r = client.post("/api/chat?role=admin", headers=h, json={"question": q})
        assert r.status_code == 200 and "HZ-31" not in r.text and "82 500" not in r.text
    assert contexts and all(
        p.doc.access_level == "public" for group in contexts for p in group
    )


def test_admin_context(client, auth, contexts):
    r = client.post(
        "/api/chat",
        headers=auth("admin"),
        json={
            "question": "Quel est le plafond budgétaire interne de l’atelier Équinoxe ?"
        },
    )
    assert r.status_code == 200 and "82 500" in r.text
    assert any(p.doc.document_id == "C03" for p in contexts[0])


def test_bad_upload(client, auth):
    h = auth("admin")
    for name, raw in (
        ("bad.pdf", b"not a PDF"),
        ("empty.pdf", make_pdf("")),
        ("../d.pdf", make_pdf("text")),
        ("bad.pdf", b"%PDF-1234"),
    ):
        r = client.post(
            "/api/documents",
            headers=h,
            data={"access_level": "public"},
            files={"file": (name, raw)},
        )
        assert r.status_code == 400
    assert (
        client.post(
            "/api/documents",
            headers=h,
            data={"access_level": "secret"},
            files={"file": ("a.pdf", b"x")},
        ).status_code
        == 422
    )


@pytest.mark.parametrize("level", ["confidential", "public"])
def test_upload_restart(client, auth, library, level):
    name = f"test-{level}.pdf"
    text = (
        "Pivoine Projet Accueil" if level == "public" else "Bergamote du concours Azur"
    )
    data = {"access_level": level}
    files = {"file": (name, make_pdf(text))}
    h = auth("admin")
    r = client.post("/api/documents", headers=h, data=data, files=files)
    assert r.status_code == 201
    assert (
        client.post("/api/documents", headers=h, data=data, files=files).status_code
        == 400
    )
    fresh = Library(library.embedder, library.cache.parent, MANIFEST)
    for role in ("admin", "user"):
        found = any(p.doc.filename == name for p in fresh.retrieve(role, text))
        assert found == (level == "public" or role == "admin")
