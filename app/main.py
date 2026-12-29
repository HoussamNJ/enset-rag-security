from contextlib import asynccontextmanager
from dataclasses import asdict
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.auth.sessions import Sessions
from app.config import MAX_BYTES, MODE, MODEL
from app.rag.embeddings import MiniLM
from app.rag.generation import answer, checked_result, ollama, rejected
from app.rag.library import Library


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=128)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1200)


bearer = HTTPBearer(auto_error=False)


def identity(
    request: Request,
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    role = request.app.state.sessions.resolve(auth.credentials) if auth else None
    if role is None:
        raise HTTPException(
            401, "Session absente ou expirée.", headers={"WWW-Authenticate": "Bearer"}
        )
    return role


def admin(role: Annotated[str, Depends(identity)]):
    if role != "admin":
        raise HTTPException(403, "Import réservé à l’administration.")
    return role


def public_fields(doc):
    row = asdict(doc)
    row.pop("sha256")
    return row


def create_app(library=None, sessions=None, generator=ollama):
    @asynccontextmanager
    async def lifespan(app):
        app.state.sessions = sessions or Sessions()
        app.state.library = library or Library(MiniLM())
        yield

    api = FastAPI(title="ENSET • Assistant documentaire", lifespan=lifespan)

    @api.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Paramètres invalides."}, status_code=422)

    @api.middleware("http")
    async def limits(request: Request, call_next):
        limit = MAX_BYTES + 65536 if request.url.path == "/api/documents" else 16384
        if request.method == "POST":
            length = request.headers.get("content-length", "0")
            if not length.isdecimal() or len(length) > 9 or int(length) > limit:
                return JSONResponse(
                    {"detail": "Requête trop volumineuse."}, status_code=413
                )
            if "transfer-encoding" in request.headers:
                return JSONResponse(
                    {"detail": "Taille explicite requise."}, status_code=411
                )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.get("/health")
    def health():
        return {"status": "ok"}

    @api.post("/api/login")
    def login(body: Login):
        token = api.state.sessions.login(
            body.username, body.password.get_secret_value()
        )
        if not token:
            raise HTTPException(401, "Identifiants incorrects.")
        return {"access_token": token, "token_type": "bearer", "role": body.username}

    @api.post("/api/logout", status_code=204)
    def logout(
        role: Annotated[str, Depends(identity)],
        auth: Annotated[HTTPAuthorizationCredentials, Depends(bearer)],
    ):
        api.state.sessions.logout(auth.credentials)

    @api.get("/api/me")
    def me(role: Annotated[str, Depends(identity)]):
        return {
            "role": role,
            "mode": MODE,
            "model": MODEL if MODE == "ollama" else None,
        }

    @api.get("/api/documents")
    def documents(role: Annotated[str, Depends(identity)]):
        return [public_fields(d) for d in api.state.library.visible(role)]

    @api.post("/api/documents", status_code=201)
    def upload(
        file: Annotated[UploadFile, File()],
        access_level: Annotated[Literal["public", "confidential"], Form()],
        role: Annotated[str, Depends(admin)],
    ):
        try:
            doc = api.state.library.add(
                role, access_level, file.filename or "", file.file.read(MAX_BYTES + 1)
            )
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        except OSError as error:
            raise HTTPException(503, "Stockage des imports indisponible.") from error
        return public_fields(doc)

    @api.post("/api/chat")
    def chat(body: Question, role: Annotated[str, Depends(identity)]):
        library = api.state.library
        hits, supported, partial = library.search(role, body.question)
        passages = tuple(hits)
        if not library.authorizes(role, passages):
            return rejected()
        result = answer(role, supported, passages, generator, MODE)
        if not library.authorizes(role, passages):
            return rejected()
        result = checked_result(result, passages)
        if partial and result["sources"]:
            result["answer"] = (
                result["answer"].rstrip().rstrip(".")
                + ".\n\nLes documents accessibles ne permettent pas de répondre au reste de la question."
            )
        return result

    return api


app = create_app()
