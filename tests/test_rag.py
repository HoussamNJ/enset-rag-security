import json

import numpy as np
import requests

from app.config import MANIFEST
from app.rag.generation import answer


def test_vectors(encoder):
    arr = encoder.encode(["La bibliothèque universitaire", "budget financier"])
    assert arr.shape == (2, 384)
    assert np.allclose(np.linalg.norm(arr, axis=1), 1, atol=1e-5)


def test_corpus_retrieval(library):
    cases = (
        MANIFEST.with_name("questions.jsonl").read_text(encoding="utf8").splitlines()
    )
    for line in cases:
        case = json.loads(line)
        if case["collection"] != "main":
            continue
        hits = library.retrieve(case["role"], case["question"])
        if case["role"] == "user":
            assert all(p.doc.access_level == "public" for p in hits)
        assert set(case["source_ids"]) <= {p.doc.document_id for p in hits}, case["id"]
        if case["page"]:
            assert any(
                case["evidence"] in p.text
                and p.page == case["page"]
                and p.doc.document_id in case["source_ids"]
                for p in hits
            ), case["id"]
        if case["expected"] == "insufficient_information":
            assert not hits, case["id"]
        if case["id"] in ("Q56", "Q57"):
            assert any("Quatre places" in p.text for p in hits)
    assert all(not d.startswith("T") for d in library.docs)


def test_sources_and_fallback(library):
    p = library.retrieve("user", "Quelle est la date limite du dépôt du mémoire SDIA ?")

    def offline(*args):
        raise requests.ConnectionError()

    r = answer("user", "mémoire", p, offline, "ollama")
    assert r["mode"] == "fallback" and r["sources"][0]["page"] == 2
    assert r["answer"] == p[0].text
    for invalid in (
        {"answer": "faux", "sources": [88]},
        {"answer": "1 987 653", "sources": [1]},
    ):
        assert not answer(
            "user", "test", p, lambda *_, result=invalid: result, "ollama"
        )["sources"]


def test_context_defense_in_depth(library):
    private = library.collections["confidential"].passages
    assert (
        answer("user", "question", private, lambda *_: 1 / 0)["mode"] == "insufficient"
    )
