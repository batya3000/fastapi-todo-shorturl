import secrets
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import AnyHttpUrl, BaseModel


DB_PATH = Path(__file__).resolve().parent / "data" / "links.sqlite3"


class UrlInput(BaseModel):
    url: AnyHttpUrl


class ShortLink(BaseModel):
    short_id: str
    short_url: str


class LinkInfo(BaseModel):
    short_id: str
    full_url: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH)) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL
            )
        """)
    yield


app = FastAPI(title="Short URL", lifespan=lifespan)


def get_full_url(short_id: str) -> str:
    with closing(sqlite3.connect(DB_PATH)) as db:
        row = db.execute(
            "SELECT full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Ссылка не найдена")
    return row[0]


@app.post("/shorten", status_code=status.HTTP_201_CREATED)
def shorten(link: UrlInput, request: Request) -> ShortLink:
    with closing(sqlite3.connect(DB_PATH)) as db, db:
        while True:
            short_id = secrets.token_urlsafe(6)
            cursor = db.execute(
                "INSERT INTO links (short_id, full_url) VALUES (?, ?) "
                "ON CONFLICT(short_id) DO NOTHING",
                (short_id, str(link.url)),
            )
            if cursor.rowcount == 1:
                break
    short_url = request.url_for("redirect_to_url", short_id=short_id)
    return ShortLink(short_id=short_id, short_url=str(short_url))


@app.get("/stats/{short_id}")
def link_stats(short_id: str) -> LinkInfo:
    return LinkInfo(short_id=short_id, full_url=get_full_url(short_id))


@app.get("/{short_id}", status_code=status.HTTP_302_FOUND, response_class=RedirectResponse)
def redirect_to_url(short_id: str) -> RedirectResponse:
    return RedirectResponse(url=get_full_url(short_id), status_code=status.HTTP_302_FOUND)
