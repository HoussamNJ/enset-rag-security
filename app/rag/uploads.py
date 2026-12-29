"""Local upload receipts. The key must stay outside the upload tree."""

import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import stat
import tempfile
from pathlib import Path

from app.config import MAX_BYTES
from app.rag.ingestion import Document, parse_pdf

log = logging.getLogger(__name__)


def _check_path(path: Path, *, directory=False):
    info = path.lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if (
        not expected(info.st_mode)
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("Chemin local non autorisé.")


def _read(path, limit):
    _check_path(path)
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Fichier trop volumineux.")
    return data


def _receipt(key, ident, level, name, digest):
    record = json.dumps(["enset-upload-v1", ident, level, name, digest]).encode()
    return hmac.digest(key, record, "sha256")


class UploadStore:
    def __init__(self, root: Path):
        self.local = root / ".local"
        self.directory = self.local / "uploads"
        self.key_path = self.local / "upload-integrity.key"

    def _key(self, *, create=False):
        if create and not self.key_path.exists():
            key = secrets.token_bytes(32)
            fd = os.open(self.key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(key)
        key = _read(self.key_path, 32)
        if len(key) != 32:
            raise ValueError("Clé d’intégrité indisponible.")
        return key

    def _level_dir(self, level, *, create=False):
        if level not in ("public", "confidential"):
            raise ValueError("Niveau inconnu.")
        parent = self.directory / level
        for path in (self.local, self.directory, parent):
            if create:
                path.mkdir(exist_ok=True)
            _check_path(path, directory=True)
        return parent

    def save(self, doc: Document, raw: bytes):
        parent = self._level_dir(doc.access_level, create=True)
        receipt = _receipt(
            self._key(create=True),
            doc.document_id,
            doc.access_level,
            doc.filename,
            doc.sha256,
        )
        # Only the final rename makes the file and its receipt visible together.
        with tempfile.TemporaryDirectory(dir=parent, prefix=".pending-") as temp:
            folder = Path(temp)
            (folder / doc.filename).write_bytes(raw)
            (folder / ".receipt").write_bytes(receipt)
            folder.rename(parent / doc.document_id)

    def verified(self, level):
        try:
            parent = self._level_dir(level)
            folders = sorted(parent.glob("U*"))
        except FileNotFoundError:
            return
        except (ValueError, OSError):
            log.warning("Répertoire des imports inaccessible ou non autorisé.")
            return
        for folder in folders:
            try:
                _check_path(folder, directory=True)
                if not re.fullmatch(r"U[0-9a-f]{32}", folder.name):
                    raise ValueError("Identifiant invalide.")
                (pdf,) = [path for path in folder.iterdir() if path.name != ".receipt"]
                if pdf.suffix != ".pdf":
                    raise ValueError("Fichier inattendu.")
                tag = _read(folder / ".receipt", 32)
                raw = _read(pdf, MAX_BYTES)
                expected = _receipt(
                    self._key(),
                    folder.name,
                    level,
                    pdf.name,
                    hashlib.sha256(raw).hexdigest(),
                )
                if not hmac.compare_digest(tag, expected):
                    raise ValueError("Empreinte invalide.")
                yield parse_pdf(raw, folder.name, pdf.name, level)
            except (OSError, ValueError):
                # Keep the original on disk for administrative review, never index it.
                log.warning("Import ignoré : fichier non vérifiable ou ancien format.")
