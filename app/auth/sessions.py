import json
import secrets
import time
from getpass import getpass
from threading import Lock

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.config import ACCOUNTS, TTL

HASHER = PasswordHasher()
ROLES = {"user": ("public",), "admin": ("public", "confidential")}


def configure_accounts():
    """Initialise or explicitly replace the two local demo accounts."""
    hashes = {}
    for name in ROLES:
        while True:
            password = getpass(f"Mot de passe de {name} (12 à 128 caractères) : ")
            if not 12 <= len(password) <= 128 or not password.strip():
                print("Longueur ou contenu incorrect.")
                continue
            if name == "admin" and verify(hashes["user"], password):
                print("Choisissez deux mots de passe différents.")
                continue
            if password == getpass("Confirmer : "):
                hashes[name] = HASHER.hash(password)
                break
            print("Les saisies diffèrent.")
    ACCOUNTS.parent.mkdir(parents=True, exist_ok=True)
    tmp = ACCOUNTS.with_suffix(".tmp")
    tmp.write_text(json.dumps(hashes), encoding="utf8")
    tmp.replace(ACCOUNTS)


def verify(digest: str, password: str) -> bool:
    try:
        return HASHER.verify(digest, password)
    except VerifyMismatchError:
        return False


class Sessions:
    """Opaque bearer tokens for a single local API process."""

    def __init__(self, hashes=None, ttl=TTL):
        self.hashes = hashes if hashes is not None else json.loads(ACCOUNTS.read_text())
        self.ttl = ttl
        self.tokens = {}
        self.lock = Lock()

    def login(self, username: str, password: str) -> str | None:
        digest = self.hashes.get(username, self.hashes["user"])
        if not verify(digest, password) or username not in ROLES:
            return None
        with self.lock:
            now = time.monotonic()
            self.tokens = {k: v for k, v in self.tokens.items() if v[1] > now}
            token = secrets.token_urlsafe(32)
            self.tokens[token] = (username, now + self.ttl)
            return token

    def resolve(self, token: str) -> str | None:
        with self.lock:
            role, expires = self.tokens.get(token, (None, 0))
            if time.monotonic() >= expires:
                self.tokens.pop(token, None)
                return None
            return role

    def logout(self, token: str):
        with self.lock:
            self.tokens.pop(token, None)
