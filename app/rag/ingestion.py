import hashlib
import re
from dataclasses import dataclass
from threading import Lock

import pymupdf

from app.config import MAX_BYTES

PDF_LOCK = Lock()


@dataclass(frozen=True)
class Document:
    document_id: str
    filename: str
    title: str
    access_level: str
    pages: int
    sha256: str


@dataclass(frozen=True)
class Passage:
    doc: Document
    page: int
    chunk_id: str
    text: str


def chunks(text: str, seed: bool):
    """Respect the numbered headings of the ENSET corpus and page boundaries."""
    if seed and text.startswith("UNIVERSITÉ HASSAN II DE CASABLANCA"):
        # Edition 2. Keep each numbered section, including table cells, together.
        body = re.split(
            r"(?m)^(?:Sources ENSET|Intitulé du diplôme|Exercice universitaire|"
            r"Diffusion restreinte|Variante de laboratoire)\s+(?:/|•)",
            text,
            maxsplit=1,
        )[0]
        blocks = re.split(r"(?m)^\d{1,2}\. +(?=[A-ZÀ-Ü])", body)[1:]
        if not blocks:
            blocks = [body]
    elif seed:
        lines = text.splitlines()[4:]
        text = "\n".join(lines).split("\nSIMULATION   /")[0]
        blocks = re.split(r"(?m)^0[1-4]\s*\n", text)
        if len(blocks) > 1:
            blocks[-1:] = re.split(r"\n(?=[A-ZÉÈÀÎÔÛÇ’ ]{5,}\n)", blocks[-1])
    else:
        blocks = re.split(r"\n\s*\n", text)
    for block in blocks:
        block = " ".join(block.split())
        while len(block) > 550:
            end = block.rfind(" ", 360, 550)
            if end == -1:
                end = 550
            yield block[:end]
            block = block[end - 60 :].lstrip()
        if block:
            yield block


def parse_pdf(raw: bytes, ident: str, name: str, level: str, title=""):
    if not raw.startswith(b"%PDF-") or len(raw) > MAX_BYTES:
        raise ValueError("PDF invalide ou supérieur à 8 Mo.")
    pages = []
    try:
        with PDF_LOCK, pymupdf.open(stream=raw, filetype="pdf") as pdf:
            if pdf.needs_pass or not 1 <= len(pdf) <= 80:
                raise ValueError(
                    "PDF protégé ou nombre de pages hors limites (1 à 80)."
                )
            total = 0
            for page in pdf:
                text = page.get_text()
                total += len(text)
                if total > 300_000:
                    raise ValueError("Limite de 300 000 caractères dépassée.")
                pages.append(text)
    except (RuntimeError, pymupdf.FileDataError, pymupdf.EmptyFileError) as exc:
        raise ValueError("Impossible de lire ce fichier PDF.") from exc
    doc = Document(
        ident,
        name,
        title or name[:-4],
        level,
        len(pages),
        hashlib.sha256(raw).hexdigest(),
    )
    passages = [
        Passage(doc, number, f"{ident}-{number}-{i}", part)
        for number, text in enumerate(pages, 1)
        for i, part in enumerate(chunks(text, bool(title)), 1)
    ]
    if not passages or not any(re.search(r"\w", p.text) for p in passages):
        raise ValueError("Aucun texte exploitable dans ce PDF.")
    return doc, passages
