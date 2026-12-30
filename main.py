"""Single local deployment with separate, pre-provisioned identity stores."""

import hashlib
import sqlite3
import threading
from contextlib import asynccontextmanager, contextmanager

from fastapi import FastAPI, HTTPException, Request
from pydantic import Field

import engine
import guard
from parse import ScanReview, read

WRITER = threading.BoundedSemaphore(2)


@contextmanager
def db(identity, write=False):
    conn = sqlite3.connect(guard.data_dir() / f"index-{identity}.sqlite", timeout=8)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            if write:
                conn.execute("BEGIN IMMEDIATE")
            yield conn
    finally:
        conn.close()


@asynccontextmanager
async def startup(app):
    app.state.keys = guard.keys()
    engine.encoder()
    guard.data_dir().mkdir(exist_ok=True, parents=True, mode=0o700)
    for user in range(len(guard.keys())):
        with db(user) as c:
            c.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS versions(
              name TEXT COLLATE NOCASE, version INTEGER, hash TEXT, pages INTEGER, count INTEGER,
              active INTEGER, created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(name,version));
            CREATE UNIQUE INDEX IF NOT EXISTS one_live ON versions(name) WHERE active=1;
            CREATE TABLE IF NOT EXISTS scanned_pages(
              name TEXT COLLATE NOCASE, version INTEGER, page INTEGER, PRIMARY KEY(name,version,page));
            CREATE TABLE IF NOT EXISTS chunks(
              name TEXT COLLATE NOCASE, version INTEGER, position INTEGER, page INTEGER, text TEXT,
              vector BLOB, PRIMARY KEY(name,version,position));
            """)
    yield


app = FastAPI(lifespan=startup, docs_url=None, redoc_url=None, openapi_url=None)
guard.install(app)


class Source(guard.Upload):
    expected: int = Field(ge=0)


class Selection(guard.Strict):
    name: str = Field(max_length=80)
    expected: int = Field(ge=0)
    version: int = Field(ge=0)


class Query(guard.Strict):
    question: str = Field(min_length=3, max_length=350)


def check(c, name, expected):
    row = c.execute(
        "SELECT * FROM versions WHERE name=? ORDER BY version DESC LIMIT 1", (name,)
    ).fetchone()
    if (row["version"] if row else 0) != expected:
        raise HTTPException(409, "Source changed. Reload before updating.")


@app.get("/api/sources")
def sources(request: Request):
    with db(request.scope["identity"]) as c:
        return [dict(r) for r in c.execute("SELECT * FROM versions ORDER BY name,version DESC")]


@app.post("/api/sources")
def index(body: Source, request: Request):
    user = request.scope["identity"]
    name = body.name.lower()
    raw = body.decode()
    digest = hashlib.sha256(raw).hexdigest()
    with db(user) as c:
        match = c.execute(
            "SELECT name,version FROM versions WHERE active AND hash=?", (digest,)
        ).fetchone()
        if match:
            return dict(**dict(match), replayed=True)
        check(c, name, body.expected)
    if not WRITER.acquire(blocking=False):
        raise HTTPException(429, "Index busy")
    try:
        try:
            scanned = []
            pages, parts = read(name, raw, scanned=scanned)
        except ScanReview as exc:
            pages = ", ".join(map(str, exc.pages))
            detail = (
                "Scan requires manual review on pages " + pages + ". Index unchanged."
                if pages
                else "PDF requires manual review. Check the file and the eight-scan limit. Index unchanged."
            )
            raise HTTPException(422, detail) from None
        except Exception:
            raise HTTPException(422, "Unsupported, oversized or unreadable source") from None
        if engine.suspicious(name + " " + " ".join(t for _, t in parts)):
            raise HTTPException(422, "Potential instruction injection. Review source offline.")
        try:
            vectors = engine.index_vectors([t for _, t in parts])
        except Exception:
            raise HTTPException(503, "Encoder unavailable. Index unchanged.") from None
        rev = body.expected + 1
        with db(user, True) as c:
            match = c.execute(
                "SELECT name,version FROM versions WHERE active AND hash=?", (digest,)
            ).fetchone()
            if match:
                return dict(**dict(match), replayed=True)
            check(c, name, body.expected)
            if c.execute("SELECT count(*) FROM chunks").fetchone()[0] + len(parts) > 15000:
                raise HTTPException(409, "Index capacity reached")
            c.execute("UPDATE versions SET active=0 WHERE name=?", (name,))
            c.execute(
                "INSERT INTO versions(name,version,hash,pages,count,active) VALUES (?,?,?,?,?,1)",
                (name, rev, digest, pages, len(parts)),
            )
            c.executemany(
                "INSERT INTO scanned_pages VALUES(?,?,?)", [(name, rev, no) for no in scanned]
            )
            c.executemany(
                "INSERT INTO chunks VALUES(?,?,?,?,?,?)",
                [
                    (name, rev, i, page, text, vec)
                    for i, ((page, text), vec) in enumerate(zip(parts, vectors, strict=True), 1)
                ],
            )
        return dict(name=name, version=rev, replayed=False)
    finally:
        WRITER.release()


@app.post("/api/select")
def select(body: Selection, request: Request):
    with db(request.scope["identity"], True) as c:
        current = c.execute(
            "SELECT version FROM versions WHERE active AND name=?", (body.name,)
        ).fetchone()
        if (current["version"] if current else 0) != body.expected:
            raise HTTPException(409, "Active revision changed")
        c.execute("UPDATE versions SET active=0 WHERE name=?", (body.name,))
        if (
            body.version
            and c.execute(
                """SELECT 1 FROM versions
             WHERE active AND hash=(SELECT hash FROM versions WHERE name=? AND version=?)""",
                (body.name, body.version),
            ).fetchone()
        ):
            raise HTTPException(409, "Content already active under a different source")
        if (
            body.version
            and not c.execute(
                "UPDATE versions SET active=1 WHERE name=? AND version=?", (body.name, body.version)
            ).rowcount
        ):
            raise HTTPException(404, "Unknown version")
    return dict(version=body.version)


@app.get("/api/page")
def page(request: Request, name: str, version: int, page: int):
    with db(request.scope["identity"]) as c:
        lines = [
            dict(r)
            for r in c.execute(
                "SELECT position,text FROM chunks WHERE name=? AND version=? AND page=? ORDER BY position",
                (name, version, page),
            )
        ]
    if not lines:
        raise HTTPException(404, "Unknown page")
    return lines


def retrieve(user, question, mode="hybrid"):
    with db(user) as c:
        rows = c.execute(
            """SELECT chunks.*,s.page IS NOT NULL AS ocr FROM chunks JOIN versions USING(name,version)
            LEFT JOIN scanned_pages s USING(name,version,page) WHERE active=1 ORDER BY name,position"""
        ).fetchall()
    try:
        return engine.search(question, rows, mode)
    except Exception:
        raise HTTPException(503, "Search unavailable") from None


@app.post("/api/ask")
def ask(body: Query, request: Request):
    return retrieve(request.scope["identity"], body.question)
