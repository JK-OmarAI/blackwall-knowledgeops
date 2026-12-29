"""Local API boundary. Resolve identity from the bearer token, never a request field."""

import base64
import binascii
import os
import secrets
import sqlite3
import zipfile
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
NAMES = ("TEAM_A_KEY", "TEAM_B_KEY")
LIMIT = 5 * 1024**2


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Upload(Strict):
    name: str = Field(pattern=r"^[A-Za-z0-9ء-ي][A-Za-z0-9ء-ي _.-]{0,75}\.[A-Za-z0-9]{3,4}$")
    content: str

    def decode(self):
        try:
            raw = base64.b64decode(self.content, validate=True)
        except (ValueError, binascii.Error):
            raise HTTPException(422, "Invalid encoding") from None
        if not 0 < len(raw) <= 3 * 1024**2:
            raise HTTPException(413, "Expected 1 byte to 3 MiB")
        return raw


def validate_zip(stream):
    with zipfile.ZipFile(stream) as z:
        files = z.infolist()
        if (
            len(files) > 400
            or sum(f.file_size for f in files) > 16 * 1024**2
            or len({f.filename for f in files}) != len(files)
        ):
            raise ValueError("Unsupported archive")
        for f in files:
            name = f.filename.lower()
            if f.flag_bits & 1 or "vbaproject" in name or "externallinks" in name or "../" in name:
                raise ValueError("Unsupported package")
    stream.seek(0)


def data_dir():
    return Path(os.getenv("DATA_DIR", "data"))


def keys():
    values = [os.getenv(name, "") for name in NAMES]
    if len(set(values)) != len(values) or any(
        len(v) < 32 or not v.isascii() or not v.isalnum() for v in values
    ):
        raise RuntimeError("Configure distinct random alphanumeric access keys of 32+ characters")
    return [v.encode() for v in values]


class Boundary:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def secured(msg):
            if msg["type"] == "http.response.start":
                msg.setdefault("headers", []).extend(
                    [
                        (b"cache-control", b"no-store"),
                        (b"x-content-type-options", b"nosniff"),
                        (b"referrer-policy", b"no-referrer"),
                        (
                            b"content-security-policy",
                            b"default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'",
                        ),
                    ]
                )
            await send(msg)

        async def deny(msg, status):
            return await JSONResponse({"detail": msg}, status)(scope, receive, secured)

        if scope["path"].startswith("/api"):
            headers = dict(scope["headers"])
            token = headers.get(b"authorization", b"")
            users = [
                i
                for i, key in enumerate(scope["app"].state.keys)
                if secrets.compare_digest(token, b"Bearer " + key)
            ]
            if len(users) != 1:
                return await deny("Invalid access key", 401)
            scope["identity"] = users[0]
            if scope["method"] == "POST":
                if headers.get(b"content-type", b"").split(b";")[0] != b"application/json":
                    return await deny("Send JSON", 415)
                body = bytearray()
                while True:
                    msg = await receive()
                    if msg["type"] == "http.disconnect":
                        return
                    if len(body) + len(msg["body"]) > LIMIT:
                        return await deny("Payload too large", 413)
                    body.extend(msg["body"])
                    if not msg.get("more_body"):
                        break
                used = False

                async def replay():
                    nonlocal used
                    if used:
                        return await receive()
                    used = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}

                return await self.app(scope, replay, secured)
        await self.app(scope, receive, secured)


def install(app):
    app.add_middleware(Boundary)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc):
        return JSONResponse({"detail": "Invalid request fields"}, 422)

    @app.exception_handler(sqlite3.Error)
    async def db_error(request: Request, exc):
        return JSONResponse({"detail": "Storage unavailable. Retry later."}, 503)

    @app.get("/")
    def home():
        return FileResponse(ROOT / "web/index.html")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.mount("/web", StaticFiles(directory=ROOT / "web"))
