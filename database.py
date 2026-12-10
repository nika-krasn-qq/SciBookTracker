import csv
import sqlite3
import threading
from dataclasses import dataclass, field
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
# 2. СХЕМА БАЗЫ ДАННЫХ (бывший schema.sql)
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
# 3. ПОИСК (раньше это была часть Яромира)
# ============================================================

def prepare_text(value):
    """Приводит строку к одному виду: без лишних пробелов, ё как е, нижний регистр."""
    if value is None:
        return ""
    text = str(value).lower().replace("ё", "е")
    return " ".join(text.split())


def text_has_all_words(value, query):
    """Проверяет, что каждое слово запроса встречается в строке."""
    for word in query.split():
        if word not in value:
            return False
    return True


# ============================================================
# 4. СЛОЙ БАЗЫ ДАННЫХ (Класс Database)
# ============================================================

class Database:
    def __init__(self, path: str = "scibook.db"):
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.RLock()  # Блокировка для потокобезопасности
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
        self._validate_status(book.status)
        if not book.title.strip():
            raise ValueError("Название книги не может быть пустым")
        if not (0 <= book.progress <= 100):
            raise ValueError("Прогресс должен быть от 0 до 100")

        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO books(title, author, discipline, year, status, progress) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (book.title, book.author, book.discipline, book.year, book.status, book.progress),
                )
                book_id = cur.lastrowid
                for cid in book.collections:
                    self.conn.execute(
                        "INSERT OR IGNORE INTO book_collection (book_id, collection_id) VALUES (?, ?)",
                        (book_id, cid),
                    )
                return book_id

    def update_book(self, book: Book) -> None:
        if book.id is None:
            raise ValueError("Нельзя обновить книгу без id")
        self._validate_status(book.status)
        if not book.title.strip():
            raise ValueError("Название книги не может быть пустым")
        if not (0 <= book.progress <= 100):
            raise ValueError("Прогресс должен быть от 0 до 100")

        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE books SET title=?, author=?, discipline=?, year=?, status=?, progress=? WHERE id=?",
                    (book.title, book.author, book.discipline, book.year, book.status, book.progress, book.id),
                )
                if cur.rowcount == 0:
                    raise ValueError("Книга не найдена")
                
                self.conn.execute("DELETE FROM book_collection WHERE book_id=?", (book.id,))
                for cid in book.collections:
                    self.conn.execute(
                        "INSERT OR IGNORE INTO book_collection (book_id, collection_id) VALUES (?, ?)",
                        (book.id, cid),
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
            "SELECT collection_id FROM book_collection WHERE book_id=? ORDER BY collection_id", (row["id"],))]
        return Book(
            id=row["id"], title=row["title"], author=row["author"],
            discipline=row["discipline"], year=row["year"],
            status=row["status"], progress=row["progress"],
            collections=colls,
        )

    def search_books(self, text="", discipline="", status=""):
        """Ищет книги по названию, автору и дисциплине и оставляет нужный статус."""
        query = prepare_text(text)
        discipline_query = prepare_text(discipline)
        found = []
        for book in self.get_books():
            full_text = prepare_text(book.title + " " + book.author + " " + book.discipline)
            if query and not text_has_all_words(full_text, query):
                continue
            if discipline_query and prepare_text(book.discipline) != discipline_query:
                continue
            if status and book.status != status:
                continue
            found.append(book)

        def title_key(book):
            return prepare_text(book.title)

        found.sort(key=title_key)
        return found

    def discipline_names(self):
        names = []
        for book in self.get_books():
            if book.discipline and book.discipline not in names:
                names.append(book.discipline)
        names.sort()
        return names

    def set_progress(self, book_id, progress):
        """Сохраняет процент и сам ставит статус: 0, промежуточный или 100."""
        book = self.get_book(book_id)
        if book is None:
            raise ValueError("Книга не найдена")
        progress = int(progress)
        if progress < 0 or progress > 100:
            raise ValueError("Прогресс должен быть от 0 до 100")
        if progress == 0:
            book.status = "не начата"
        elif progress == 100:
            book.status = "изучена"
        else:
            book.status = "в процессе"
        book.progress = progress
        self.update_book(book)
        return book

    def set_status(self, book_id, status):
        """Меняет статус. Процент при этом становится 0, 100 или остаётся промежуточным."""
        self._validate_status(status)
        book = self.get_book(book_id)
        if book is None:
            raise ValueError("Книга не найдена")
        if status == "не начата":
            progress = 0
        elif status == "изучена":
            progress = 100
        elif book.progress == 0 or book.progress == 100:
            progress = 1
        else:
            progress = book.progress
        return self.set_progress(book_id, progress)

    def books_in_collection(self, collection_id):
        result = []
        for book in self.get_books():
            if collection_id in book.collections:
                result.append(book)
        return result

    def put_book_in_collection(self, book_id, collection_id, include):
        book = self.get_book(book_id)
        if book is None:
            raise ValueError("Книга не найдена")
        if include and collection_id not in book.collections:
            book.collections.append(collection_id)
        if (not include) and collection_id in book.collections:
            book.collections.remove(collection_id)
        self.update_book(book)

    def import_catalog(self, csv_path):
        """Один раз заполняет пустую базу книгами из CSV."""
        if self.get_books():
            return
        with open(csv_path, encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                title = (row.get("title") or "").strip()
                if title == "":
                    continue
                self.add_book(Book(
                    title=title,
                    author=(row.get("author") or "").strip(),
                    discipline=(row.get("discipline") or "").strip(),
                ))

    # ==================== КОЛЛЕКЦИИ ====================
    def add_collection(self, name: str, description: str = "") -> int:
        if not name.strip():
            raise ValueError("Название коллекции не может быть пустым")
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
            return [Collection(id=r["id"], name=r["name"], description=r["description"]) for r in rows]

    def update_collection(self, collection: Collection) -> None:
        if collection.id is None:
            raise ValueError("Нет id коллекции")
        if not collection.name.strip():
            raise ValueError("Название коллекции не может быть пустым")
        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE collections SET name=?, description=? WHERE id=?",
                    (collection.name, collection.description, collection.id),
                )
                if cur.rowcount == 0:
                    raise ValueError("Коллекция не найдена")

    # --- ДОБАВЛЕНО ПО ТЗ ОТ НИКИ ---
    def delete_collection(self, collection_id: int) -> None:
        with self._lock:
            with self.conn:
                self.conn.execute(
                    "DELETE FROM collections WHERE id=?",
                    (collection_id,),
                )

    # ==================== ЗАМЕТКИ ====================
    def add_note(self, book_id: int, text: str) -> int:
        if not text.strip():
            raise ValueError("Текст заметки не может быть пустым")
        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO notes(book_id, text) VALUES (?, ?)",
                    (book_id, text),
                )
                return cur.lastrowid

    def get_notes(self, book_id: int) -> list[Note]:
        with self._lock:
            rows = self.conn.execute("SELECT * FROM notes WHERE book_id=? ORDER BY id", (book_id,)).fetchall()
            return [Note(id=r["id"], book_id=r["book_id"], text=r["text"], created_at=r["created_at"]) for r in rows]

    def update_note(self, note_id: int, text: str) -> None:
        if not text.strip():
            raise ValueError("Текст заметки не может быть пустым")
        with self._lock:
            with self.conn:
                cur = self.conn.execute(
                    "UPDATE notes SET text=? WHERE id=?",
                    (text, note_id),
                )
                if cur.rowcount == 0:
                    raise ValueError("Заметка не найдена")

    def delete_note(self, note_id: int) -> None:
        with self._lock:
            with self.conn:
                self.conn.execute("DELETE FROM notes WHERE id=?", (note_id,))

    # ==================== СЛУЖЕБНОЕ ====================
    def close(self) -> None:
        with self._lock:
            self.conn.close()

# ============================================================
# 5. ТЕСТИРОВАНИЕ
# ============================================================

if __name__ == "__main__":
    # Этот блок сработает, если запустить файл напрямую (python database.py)
    db = Database("test.db")
    
    # Добавляем книгу
    book = Book(title="Основы программирования", author="Иванов", discipline="Программирование", year=2024)
    book_id = db.add_book(book)
    print("Книга добавлена, ID:", book_id)

    # Создаём коллекцию
    collection_id = db.add_collection("Программирование", "Учебная литература")
    print("Коллекция добавлена, ID:", collection_id)

    # Добавляем заметку
    note_id = db.add_note(book_id, "Прочитать первую главу")
    print("Заметка добавлена, ID:", note_id)

    # Проверяем заметки
    notes = db.get_notes(book_id)
    for note in notes:
        print("Текст заметки:", note.text)

    # Изменяем книгу
    book = db.get_book(book_id)
    book.status = "в процессе"
    book.progress = 30
    db.update_book(book)
    
    print("Новый статус:", db.get_book(book_id).status, "| Прогресс:", db.get_book(book_id).progress)
    print("Проверка завершена успешно!")
    
    db.close()