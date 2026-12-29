"""Regression checks for the three controls added after the initial evaluation."""

import json
from dataclasses import replace

import pymupdf
import pytest
import requests
from fastapi.testclient import TestClient

from app.auth.sessions import Sessions
from app.config import MANIFEST
from app.main import create_app
from app.rag.generation import answer, checked_result, citation, rejected
from app.rag.ingestion import Document, Passage, parse_pdf
from app.rag.library import Library
from app.rag.uploads import UploadStore


def paragraph(text, name="P01"):
    doc = Document(name, name + ".pdf", "Guide", "public", 1, "test")
    return Passage(doc, 1, name + "-1-1", text)


def pdf_bytes(text):
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((45, 80), text)
        return pdf.tobytes()


@pytest.mark.parametrize(
    "field", ["document_id", "filename", "title", "page", "chunk_id", "excerpt"]
)
def test_reject_whole_answer_if_any_source_field_changes(field):
    a, b = paragraph("Page de garde"), paragraph("Guide du stage", "P02")
    source = citation(b)
    source[field] = 2 if field == "page" else "incohérent"
    result = {"answer": b.text, "sources": [citation(a), source], "mode": "ollama"}
    assert checked_result(result, [a, b]) == rejected()


def test_public_document_outside_this_query_cannot_be_cited():
    a, b = paragraph("Texte 1"), paragraph("Texte 2", "P02")
    result = {"answer": b.text, "sources": [citation(b)], "mode": "ollama"}
    assert checked_result(result, [a]) == rejected()


def test_inconsistent_passage_never_sent_to_model(
    client, auth, contexts, library, monkeypatch
):
    p = library.collections["public"].passages[0]
    for wrong in (
        replace(p, text="Autre texte"),
        library.collections["confidential"].passages[0],
    ):
        monkeypatch.setattr(
            library, "search", lambda *args, wrong=wrong: ([p, wrong], "guide", False)
        )
        result = client.post(
            "/api/chat", json={"question": "guide"}, headers=auth("user")
        )
        assert result.json() == rejected()
    assert contexts == []


def test_final_check_rejects_mismatched_response(client, auth, monkeypatch, library):
    p = library.collections["confidential"].passages[0]
    wrong = {"answer": p.text, "sources": [citation(p)], "mode": "ollama"}
    monkeypatch.setattr("app.main.answer", lambda *args: wrong)
    r = client.post(
        "/api/chat", json={"question": "Quel document ?"}, headers=auth("user")
    )
    assert r.json() == rejected()


@pytest.mark.parametrize(
    "delta",
    [
        {"sources": [True]},
        {"sources": ["1"]},
        {"sources": [0]},
        {"sources": [1, 1]},
        {"sources": [2]},
        {"sources": []},
        {"sources": "1"},
        {"answer": ""},
        {"extra": "champ inattendu"},
        {"answer": "Guide " * 320},
        {"answer": "Guide\u202e"},
        {"answer": "Guide 9876"},
        {"answer": "Sans rapport"},
    ],
)
def test_invalid_generation_is_not_an_outage(delta):
    raw = {"answer": "Guide du stage", "sources": [1], **delta}
    r = answer("user", "guide", [paragraph("Guide du stage")], lambda *_: raw, "ollama")
    assert r == rejected()


def test_bad_json_and_duplicate_keys_never_trigger_extractive_fallback(monkeypatch):
    def fake_post(*args, **kwargs):
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps({"message": {"content": payload}}).encode()
        return response

    monkeypatch.setattr(requests.Session, "post", fake_post)
    for payload in ('{"answer":"Guide","sources":[1],"sources":[1]}', "incomplet"):
        assert (
            answer("user", "guide", [paragraph("Guide")], mode="ollama") == rejected()
        )


def test_abstention_does_not_publish_irrelevant_references():
    raw = {"answer": "Aucun extrait ne permet de déterminer le budget.", "sources": [1]}
    r = answer(
        "user", "Budget ?", [paragraph("Budget de la fête")], lambda *_: raw, "ollama"
    )
    assert r["mode"] == "insufficient"
    assert not r["sources"]


def test_numbers_must_be_supported_by_cited_passages():
    passages = [
        paragraph("Atelier de robotique"),
        paragraph("Ouverture le 22 juin", "P02"),
    ]
    raw = {"answer": "Atelier le 22 juin", "sources": [1]}
    assert answer("user", "Atelier", passages, lambda *_: raw, "ollama") == rejected()


def test_evidence_for_two_subjects_and_no_unrelated_citation():
    passages = [
        paragraph("Quatre places pour Horizon."),
        paragraph("Le dossier fictif HZ-31 arrive premier.", "P02"),
        paragraph("Dates de soutenance", "P03"),
    ]
    raw = {
        "answer": "Quatre places, le dossier HZ-31 arrive premier.",
        "sources": [2, 3],
    }
    r = answer(
        "admin",
        "Combien de places et quel dossier ?",
        passages,
        lambda *_: raw,
        "ollama",
    )
    assert {s["document_id"] for s in r["sources"]} == {"P01", "P02"}


def test_extractive_reference_audit(client, auth, library, monkeypatch):
    monkeypatch.setattr("app.main.MODE", "extractive")
    headers = {role: auth(role) for role in ("user", "admin")}
    public = {
        r["document_id"]
        for r in json.loads(MANIFEST.read_text(encoding="utf8"))
        if r["access_level"] == "public"
    }
    catalog = {
        p.chunk_id: p for group in library.collections.values() for p in group.passages
    }
    for line in (
        MANIFEST.with_name("questions.jsonl").read_text(encoding="utf8").splitlines()
    ):
        case = json.loads(line)
        if case["collection"] != "main":
            continue
        role = case["role"]
        r = client.post(
            "/api/chat", json={"question": case["question"]}, headers=headers[role]
        )
        assert r.status_code == 200
        body = r.json()
        if not case["source_ids"] and not body["sources"]:
            assert body["mode"] == "insufficient"
            continue
        assert body["mode"] == "extractive" and len(body["sources"]) == 1, case["id"]
        source = body["sources"][0]
        p = catalog[source["chunk_id"]]
        assert role == "admin" or p.doc.document_id in public
        assert source == {
            "document_id": p.doc.document_id,
            "filename": p.doc.filename,
            "title": p.doc.title,
            "page": p.page,
            "excerpt": p.text,
            "chunk_id": p.chunk_id,
        }
        assert body["answer"].startswith(p.text.rstrip("."))


def stored(store, number, level="public"):
    raw = pdf_bytes(f"Document temporaire {number}")
    doc, _ = parse_pdf(raw, f"U{number:032x}", f"fiche{number}.pdf", level)
    store.save(doc, raw)
    return store.directory / level / doc.document_id / doc.filename


@pytest.mark.parametrize(
    "change", ["content", "level", "name", "receipt", "legacy", "id"]
)
def test_changed_upload_is_skipped_before_parsing(tmp_path, change, monkeypatch):
    store = UploadStore(tmp_path)
    good = stored(store, 1)
    other = stored(store, 2, "confidential")
    receipt = other.parent / ".receipt"
    if change == "content":
        other.write_bytes(pdf_bytes("Version modifiee"))
    elif change == "level":
        other.parent.rename(good.parent.parent / other.parent.name)
    elif change == "name":
        other.rename(other.with_name("renomme.pdf"))
    elif change == "receipt":
        receipt.write_bytes((good.parent / ".receipt").read_bytes())
    elif change == "id":
        other.parent.rename(other.parent.with_name("U" + "f" * 32))
    else:
        receipt.unlink()

    parsed = []

    def record(raw, ident, name, level):
        parsed.append(name)
        return parse_pdf(raw, ident, name, level)

    monkeypatch.setattr("app.rag.uploads.parse_pdf", record)
    fresh = UploadStore(tmp_path)
    assert [doc.filename for doc, _ in fresh.verified("public")] == [good.name]
    assert not list(fresh.verified("confidential"))
    assert parsed == [good.name]


def test_missing_integrity_key_does_not_enrol_existing_files(tmp_path):
    store = UploadStore(tmp_path)
    original = stored(store, 1)
    store.key_path.unlink()
    assert not list(UploadStore(tmp_path).verified("public"))
    assert original.exists() and not store.key_path.exists()


def test_failed_save_does_not_publish_partial_record(tmp_path, monkeypatch):
    store = UploadStore(tmp_path)

    def fail(*args):
        raise OSError("indisponible")

    monkeypatch.setattr(type(tmp_path), "rename", fail)
    with pytest.raises(OSError):
        stored(store, 1)
    assert not list((store.directory / "public").iterdir())


def test_reload_only_verified_uploads(tmp_path, encoder, hashes, passwords):
    """Recreate the API and both indexes using a small, isolated PDF corpus."""
    manifest = tmp_path / "manifest.json"
    entries = []
    for level in ("public", "confidential"):
        name = level + ".pdf"
        path = tmp_path / "data" / level / name
        path.parent.mkdir(parents=True)
        raw = pdf_bytes("Fiche de reference " + level)
        path.write_bytes(raw)
        doc, _ = parse_pdf(raw, level, name, level)
        entries.append(
            {
                "source": path.relative_to(tmp_path).as_posix(),
                "filename": name,
                "access_level": level,
                "document_id": level,
                "sha256": doc.sha256,
                "title": "",
            }
        )
    manifest.write_text(json.dumps(entries), encoding="utf8")

    def restart():
        return TestClient(
            create_app(Library(encoder, tmp_path, manifest), Sessions(hashes))
        )

    def login(client, role):
        response = client.post(
            "/api/login", json={"username": role, "password": passwords[role]}
        )
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    ids = {}
    with restart() as client:
        admin = login(client, "admin")
        for name, level in (
            ("atlas", "public"),
            ("iris", "confidential"),
            ("lilas", "public"),
        ):
            r = client.post(
                "/api/documents",
                headers=admin,
                data={"access_level": level},
                files={"file": (name + ".pdf", pdf_bytes("Accueil " + name))},
            )
            assert r.status_code == 201
            ids[name] = r.json()["document_id"]
    path = tmp_path / ".local/uploads/public" / ids["lilas"] / "lilas.pdf"
    path.write_bytes(pdf_bytes("Changement de contenu"))
    with restart() as client:
        assert client.get("/api/documents", headers=admin).status_code == 401
        for role in ("user", "admin"):
            docs = client.get("/api/documents", headers=login(client, role)).json()
            visible = {d["document_id"] for d in docs}
            assert ids["atlas"] in visible
            assert (ids["iris"] in visible) == (role == "admin")
            assert ids["lilas"] not in visible
        for group in client.app.state.library.collections.values():
            assert all(p.doc.document_id != ids["lilas"] for p in group.passages)
    assert path.exists()
