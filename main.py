import sqlite3
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# ============================================================
# 1. МОДЕЛИ ДАННЫХ (бывший models/entities.py)
# ============================================================

STATUSES: list[str] = ["не начата", "в процессе", "изучена"]


@dataclass
class Book:
    id: Optional[int] = None
    title: str = ""
    author: str = ""
    discipline: str = ""
    year: Optional[int] = None
    status: str = "не начата"
    progress: int = 0
    collections: list[int] = field(default_factory=list)

    def __post_init__(self):
        if self.status not in STATUSES:
            raise ValueError(f"Недопустимый статус: {self.status!r}")
        if not (0 <= self.progress <= 100):
            raise ValueError("Прогресс должен быть от 0 до 100")


@dataclass
class Collection:
    id: Optional[int] = None
    name: str = ""
    description: str = ""


@dataclass
class Note:
    id: Optional[int] = None
    book_id: int = 0
    text: str = ""
    created_at: str = ""


# ============================================================
# 2. СХЕМА БАЗЫ (бывший db/schema.sql — встроена строкой,
#    чтобы не нужен был отдельный файл рядом)
# ============================================================

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS books (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  title       TEXT    NOT NULL,
  author      TEXT    DEFAULT '',
  discipline  TEXT    DEFAULT '',
  year        INTEGER,
  status      TEXT    NOT NULL DEFAULT 'не начата'
              CHECK (status IN ('не начата', 'в процессе', 'изучена')),
  progress    INTEGER NOT NULL DEFAULT 0,
  created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS collections (
  id          INTEGER PRIMARY KEY AUTOINCREMENT,
  name        TEXT    NOT NULL UNIQUE,
  description TEXT    DEFAULT ''
);

CREATE TABLE IF NOT EXISTS book_collection (
  book_id       INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
  PRIMARY KEY (book_id, collection_id)
);

CREATE TABLE IF NOT EXISTS notes (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  book_id    INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  text       TEXT    NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_books_title      ON books(title);
CREATE INDEX IF NOT EXISTS idx_books_author     ON books(author);
CREATE INDEX IF NOT EXISTS idx_books_discipline ON books(discipline);
CREATE INDEX IF NOT EXISTS idx_books_status     ON books(status);
CREATE INDEX IF NOT EXISTS idx_notes_book       ON notes(book_id);
CREATE INDEX IF NOT EXISTS idx_bc_collection    ON book_collection(collection_id);
"""


# ============================================================
# 3. СЛОЙ БАЗЫ ДАННЫХ (бывший db/database.py)
# ============================================================

class Database:
    def __init__(self, path: str = "scibook.db"):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.RLock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self.conn.executescript(SCHEMA)
            self.conn.commit()

    def _validate_status(self, status: str) -> None:
        if status not in STATUSES:
            raise ValueError(f"Недопустимый статус: {status!r}")

    # ==================== КНИГИ ====================
    def add_book(self, book: Book) -> int:
        with self._lock:
            cur = self.conn.execute(
                "INSERT INTO books(title, author, discipline, year, status, progress) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (book.title, book.author, book.discipline,
                 book.year, book.status, book.progress),
            )
            book_id = cur.lastrowid
            for cid in book.collections:
                self.conn.execute(
                    "INSERT OR IGNORE INTO book_collection"
                    "(book_id, collection_id) VALUES (?, ?)",
                    (book_id, cid),
                )
            self.conn.commit()
            return book_id

    def update_book(self, book: Book) -> None:
        if book.id is None:
            raise ValueError("Нельзя обновить книгу без id")
        self._validate_status(book.status)
        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE books SET title=?, author=?, discipline=?, year=?, status=?, progress=? WHERE id=?",
                    (book.title, book.author, book.discipline, book.year, book.status, book.progress, book.id),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Книга с id={book.id} не найдена")
                self.conn.execute("DELETE FROM book_collection WHERE book_id=?", (book.id,))
                for collection_id in book.collections:
                    self.conn.execute(
                        "INSERT OR IGNORE INTO book_collection (book_id, collection_id) VALUES (?, ?)",
                        (book.id, collection_id),
                    )

    def delete_book(self, book_id: int) -> None:
        with self._lock:
            with self.conn:
                self.conn.execute("DELETE FROM books WHERE id=?", (book_id,))

    def get_book(self, book_id: int) -> Optional[Book]:
        with self._lock:
            row = self.conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            return self._row_to_book(row) if row is not None else None

    def get_books(self) -> list[Book]:
        with self._lock:
            rows = self.conn.execute("SELECT * FROM books ORDER BY id").fetchall()
            return [self._row_to_book(row) for row in rows]

    def _row_to_book(self, row: sqlite3.Row) -> Book:
        colls = [r["collection_id"] for r in self.conn.execute(
            "SELECT collection_id FROM book_collection WHERE book_id=? "
            "ORDER BY collection_id", (row["id"],))]
        return Book(
            id=row["id"], title=row["title"], author=row["author"],
            discipline=row["discipline"], year=row["year"],
            status=row["status"], progress=row["progress"],
            collections=colls,
        )

    # ==================== КОЛЛЕКЦИИ ====================
    def add_collection(self, name: str, description: str = "") -> int:
        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO collections(name, description) VALUES (?, ?)",
                    (name, description),
                )
                return cur.lastrowid

    def get_collection(self, collection_id: int) -> Optional[Collection]:
        with self._lock:
            row = self.conn.execute("SELECT * FROM collections WHERE id=?", (collection_id,)).fetchone()
            if row is None:
                return None
            return Collection(id=row["id"], name=row["name"], description=row["description"])

    def get_collections(self) -> list[Collection]:
        with self._lock:
            rows = self.conn.execute("SELECT * FROM collections ORDER BY id").fetchall()
            return [Collection(id=r["id"], name=r["name"], description=r["description"])
                    for r in rows]

    # ==================== ЗАМЕТКИ ====================
    def add_note(self, book_id: int, text: str) -> int:
        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO notes(book_id, text) VALUES (?, ?)",
                    (book_id, text),
                )
                return cur.lastrowid

    def get_notes(self, book_id: int) -> list[Note]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM notes WHERE book_id=? ORDER BY id", (book_id,)
            ).fetchall()
            return [Note(id=r["id"], book_id=r["book_id"], text=r["text"],
                         created_at=r["created_at"]) for r in rows]

    def delete_note(self, note_id: int) -> None:
        with self._lock:
            with self.conn:
                self.conn.execute("DELETE FROM notes WHERE id=?", (note_id,))

    def close(self) -> None:
        with self._lock:
            self.conn.close()


# ============================================================
# 4. РЕПОЗИТОРИЙ (бывший db/repository.py)
# ============================================================

class SQLiteRepository:
    def __init__(self, path: str):
        self.db = Database(str(path))

    def initialize(self, csv_path: str):
        pass

    def list_books(self) -> list[Book]:
        return self.db.get_books()

    def get_book(self, book_id: int) -> Book:
        b = self.db.get_book(book_id)
        if not b:
            raise KeyError(f"Книга {book_id} не найдена")
        return b

    def update_reading(self, book_id: int, status: str, progress: int) -> None:
        b = self.db.get_book(book_id)
        if not b:
            raise KeyError(f"Книга {book_id} не найдена")
        b.status = status
        b.progress = progress
        self.db.update_book(b)


# ============================================================
# 5. ТОЧКА ВХОДА (бывший main.py)
# ============================================================

def main():
    db = Database("test.db")
    print("DB connected!")
    b = Book(title="Test Book", author="Plyako")
    db.add_book(b)
    print("Book added!")
    db.close()


if __name__ == "__main__":
    main()
