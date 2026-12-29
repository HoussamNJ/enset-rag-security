import hashlib
import json
import math
import ntpath
import re
import unicodedata
import uuid
from collections import Counter
from pathlib import Path
from threading import RLock

import faiss
import numpy as np

from app.auth.sessions import ROLES
from app.config import MANIFEST, ROOT
from app.rag.ingestion import Passage, parse_pdf
from app.rag.uploads import UploadStore

STOP = frozenset(
    [
        "avec",
        "aux",
        "cette",
        "chaque",
        "dans",
        "des",
        "elle",
        "est",
        "les",
        "leur",
        "par",
        "pour",
        "que",
        "quel",
        "quelle",
        "quelles",
        "quels",
        "sont",
        "sur",
        "une",
        "qui",
        "etre",
        "peut",
        "on",
        "ces",
        "fait",
        "faire",
        "quand",
        "comment",
        "combien",
        "avoir",
        "puis",
        "obtenir",
        "faut",
        "plus",
        "mon",
        "son",
        "ses",
        "mes",
        "lors",
        "sous",
        "au",
        "du",
        "dont",
        "peux",
        "veux",
        "donne",
        "moi",
        "trouve",
        "concernant",
        "nous",
        "votre",
        "vous",
        "doit",
        "apres",
        "entre",
        "peut-on",
        "puis-je",
        "offre",
        "temps",
        "initiale",
        "duree",
        "reserve",
    ]
)

SYNONYMS = {
    "ouvrage": "livre",
    "manuel": "livre",
    "emprunter": "emprunt",
    "pret": "emprunt",
}


def terms(text):
    normal = (
        unicodedata.normalize("NFKD", text.casefold().replace("’", " "))
        .encode("ascii", "ignore")
        .decode()
    )
    words = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", normal)
    roots = [
        w[:-1] if len(w) > 4 and w.endswith("s") else w
        for w in words
        if w not in STOP and (len(w) > 2 or w.isnumeric())
    ]
    return {SYNONYMS.get(w, w) for w in roots}


class Collection:
    """One access level per index. Rebuild FAISS from cached vectors in passage order."""

    def __init__(self, passages, embedder, cache):
        self.passages = passages
        self.by_chunk = {p.chunk_id: p for p in passages}
        self.words = [terms(p.text) for p in passages]
        self.titles = [terms(p.doc.title + " " + p.doc.filename[:-4]) for p in passages]
        counts = Counter(word for words in self.words for word in words)
        self.idf = {
            w: math.log((len(passages) + 1) / (n + 1)) + 1 for w, n in counts.items()
        }
        texts = [f"{p.doc.title} | {p.text}" for p in passages]
        key = hashlib.sha256(json.dumps([embedder.version, texts]).encode()).hexdigest()
        vectors = None
        if cache.exists():
            with np.load(cache, allow_pickle=False) as saved:
                if saved["key"].item() == key:
                    vectors = saved["vectors"]
        if vectors is None:
            vectors = embedder.encode(texts)
            tmp = cache.with_suffix(".tmp")
            with tmp.open("wb") as stream:
                np.savez(stream, key=key, vectors=vectors)
            tmp.replace(cache)
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def matches(self, query, vector, wording):
        # Exact codes and French terms supplement MiniLM on this small corpus.
        scores, ids = self.index.search(vector, self.index.ntotal)
        weights = {t: 1 if t.isnumeric() else self.idf.get(t, 3) for t in query}
        total = sum(weights.values()) or 1
        exact = set(re.findall(r"\w{4,}", wording.casefold())) - STOP
        for cosine, i in zip(scores[0], ids[0]):
            hits = self.words[i] & query
            lexical = sum(weights[w] for w in hits - self.titles[i]) / total
            title = sum(weights[w] for w in self.titles[i] & query) / total
            # Keep inflected words as a tie-breaker for questions about quantities.
            overlap = exact.intersection(
                re.findall(r"\w{4,}", self.passages[i].text.casefold())
            )
            score = (
                0.46 * float(cosine)
                + 0.5 * lexical
                + 0.42 * title
                + 0.12 * len(overlap) / max(1, len(exact))
            )
            if (
                hits
                and "combien" in wording.casefold()
                and re.search(
                    r"\b(?:\d+|deux|trois|quatre|cinq|six|sept|huit|neuf|dix)\b",
                    self.passages[i].text,
                    re.IGNORECASE,
                )
            ):
                score += 0.09
            if (hits and score >= 0.26) or cosine >= 0.69:
                yield score, self.passages[i]


class Library:
    def __init__(self, embedder, root: Path = ROOT, manifest: Path = MANIFEST):
        self.embedder = embedder
        self.upload_store = UploadStore(root)
        self.cache = root / "vector_store"
        self.cache.mkdir(exist_ok=True, parents=True)
        self.lock = RLock()
        self.docs = {}
        self.collections = {}
        groups = {"public": [], "confidential": []}
        for row in json.loads(manifest.read_text(encoding="utf8")):
            level = row["access_level"]
            path = root / row["source"]
            if (
                path.parent != root / "data" / level
                or path.name != row["filename"]
                or level not in groups
                or path.is_symlink()
            ):
                raise ValueError("Source du manifeste invalide.")
            doc, parts = parse_pdf(
                path.read_bytes(), row["document_id"], path.name, level, row["title"]
            )
            if doc.sha256 != row["sha256"] or doc.document_id in self.docs:
                raise ValueError("Manifeste incohérent ou PDF modifié.")
            self.docs[doc.document_id] = doc
            groups[level].extend(parts)
        for level, parts in groups.items():
            for doc, new in self.upload_store.verified(level):
                if doc.document_id in self.docs:
                    raise ValueError("Identifiant de document dupliqué.")
                self.docs[doc.document_id] = doc
                parts.extend(new)
            self.collections[level] = Collection(
                parts, embedder, self.cache / f"{level}.npz"
            )

    def authorizes(self, role, passages):
        """Check complete immutable passage records against the authorized index."""
        with self.lock:
            return all(
                p.doc.access_level in ROLES[role]
                and self.docs.get(p.doc.document_id) == p.doc
                and self.collections[p.doc.access_level].by_chunk.get(p.chunk_id) == p
                for p in passages
            )

    def visible(self, role):
        with self.lock:
            return [
                doc for doc in self.docs.values() if doc.access_level in ROLES[role]
            ]

    def add(self, role, level, name, raw):
        if role != "admin" or level not in ROLES["admin"]:
            raise PermissionError()
        reserved = getattr(
            ntpath, "isreserved", lambda value: Path(value).is_reserved()
        )
        if not re.fullmatch(
            r"[\w][\w .()-]{0,110}\.pdf", name, re.IGNORECASE
        ) or reserved(name):
            raise ValueError(
                "Nom de PDF invalide. Utilisez des lettres, chiffres, espaces ou tirets."
            )
        name = name[:-4] + ".pdf"
        ident = "U" + uuid.uuid4().hex
        doc, parts = parse_pdf(raw, ident, name, level)
        with self.lock:
            if any(
                d.sha256 == doc.sha256 or d.filename.casefold() == name.casefold()
                for d in self.docs.values()
            ):
                raise ValueError("Ce fichier ou ce nom existe déjà.")
            collection = Collection(
                self.collections[level].passages + parts,
                self.embedder,
                self.cache / f"{level}.npz",
            )
            self.upload_store.save(doc, raw)
            self.collections[level] = collection
            self.docs[ident] = doc
        return doc

    def retrieve(self, role: str, question: str, limit=5) -> list[Passage]:
        return self.search(role, question, limit)[0]

    def search(self, role: str, question: str, limit=5):
        with self.lock:
            allowed = [self.collections[level] for level in ROLES[role]]
        # Give each subquestion a chance to contribute sources.
        parts = re.split(
            r"\bet\s+(?=quel|qui|combien|où|que |quand|comment)",
            question,
            maxsplit=2,
            flags=re.IGNORECASE,
        )
        chosen, supported = [], []
        for part, vector in zip(parts, self.embedder.encode(parts)):
            query = terms(part)
            candidates = [
                match
                for group in allowed
                for match in group.matches(query, vector[None], part)
            ]
            ranked = sorted(candidates, key=lambda m: m[0], reverse=True)
            important = {w for w in query if not w.isnumeric()}
            known = {w for w in important if any(w in group.idf for group in allowed)}
            cutoff = 0.49 if len(parts) > 1 else 0.32
            if (
                not ranked
                or ranked[0][0] < cutoff
                or (len(known) * 2 <= len(important) and ranked[0][0] < 0.53)
            ):
                continue
            supported.append(part)
            for score, p in ranked[: max(2, limit // len(parts))]:
                if (
                    p.doc.access_level in ROLES[role]
                    and score >= ranked[0][0] * 0.45
                    and p not in chosen
                ):
                    chosen.append(p)
        return chosen[:limit], " et ".join(supported), len(supported) < len(parts)
