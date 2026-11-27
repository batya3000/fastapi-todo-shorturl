import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, StringConstraints


DB_PATH = Path(__file__).resolve().parent / "data" / "todo.sqlite3"


class ItemInput(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str | None = None
    completed: bool = False


class Item(ItemInput):
    id: int


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


@asynccontextmanager
async def lifespan(app: FastAPI):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1))
            )
        """)
    yield


app = FastAPI(title="ToDo", lifespan=lifespan)


@app.post("/items", status_code=status.HTTP_201_CREATED)
def create_item(item: ItemInput) -> Item:
    with closing(connect()) as db, db:
        cursor = db.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, item.completed),
        )
        return Item(id=cursor.lastrowid, **item.model_dump())


@app.get("/items")
def list_items() -> list[Item]:
    with closing(connect()) as db:
        rows = db.execute("SELECT * FROM items ORDER BY id")
        return [Item(**row) for row in rows]


@app.get("/items/{item_id}")
def get_item(item_id: int) -> Item:
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return Item(**row)


@app.put("/items/{item_id}")
def update_item(item_id: int, item: ItemInput) -> Item:
    with closing(connect()) as db, db:
        cursor = db.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (item.title, item.description, item.completed, item_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Задача не найдена")
    return Item(id=item_id, **item.model_dump())


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int) -> Response:
    with closing(connect()) as db, db:
        cursor = db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Задача не найдена")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
