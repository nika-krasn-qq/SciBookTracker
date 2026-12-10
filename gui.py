# Ника Краснопольская
# Графический интерфейс на PySide6.
# Статистика и кнопки статуса изучения тоже здесь:
# раньше это входило в часть Яромира.

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPushButton, QSlider, QTabWidget, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)
from qasync import asyncSlot

from async_functions import run_db
from database import STATUSES, Book
from statistics import statistics_text

ROOT = Path(__file__).resolve().parent
DB_FILE = ROOT / "scibook.db"
CATALOG_FILE = ROOT / "data" / "catalog_ru.csv"

STYLE = """
QMainWindow, QDialog, QWidget { background: #1e2228; color: #e6e8eb; font-size: 13px; }
QLabel { background: transparent; }
QTabWidget::pane { border: 1px solid #343a42; background: #262b32; }
QTabBar::tab { background: #2c323a; color: #c5cad1; padding: 10px 18px; margin-right: 3px; }
QTabBar::tab:selected { background: #262b32; color: white; border-bottom: 2px solid #8f98a3; }
QLineEdit, QComboBox, QTextEdit, QListWidget {
    background: #1a1e24; color: #e6e8eb; border: 1px solid #3a414b; padding: 7px; border-radius: 4px;
}
QSlider::groove:horizontal { height: 6px; background: #3a414b; border-radius: 3px; }
QSlider::handle:horizontal { background: #d0d4d8; width: 14px; margin: -5px 0; border-radius: 7px; }
QComboBox QAbstractItemView { background: #262b32; color: #e6e8eb; selection-background-color: #3d5a80; }
QPushButton { background: #3a4450; color: white; border: 0; border-radius: 4px; padding: 8px 13px; }
QPushButton:hover { background: #4a5664; }
QPushButton#add { background: #2f7d4a; }
QPushButton#add:hover { background: #276640; }
QPushButton#delete { background: #a94444; }
QPushButton#delete:hover { background: #8d3535; }
QTableWidget {
    background: #262b32; color: #e6e8eb; border: 1px solid #343a42; gridline-color: #323840;
    selection-background-color: #3d5a80; selection-color: white;
}
QHeaderView::section { background: #2a3038; color: #d0d4d8; padding: 8px; border: 0; font-weight: bold; }
"""


class BookDialog(QDialog):
    """Окно добавления и изменения книги."""

    def __init__(self, parent=None, book=None):
        super().__init__(parent)
        self.setStyleSheet(STYLE)
        if book is None:
            self.setWindowTitle("Новая книга")
        else:
            self.setWindowTitle("Изменение книги")

        self.title_edit = QLineEdit()
        self.author_edit = QLineEdit()
        self.discipline_edit = QLineEdit()
        self.year_edit = QLineEdit()
        self.year_edit.setPlaceholderText("Можно не заполнять")

        if book is not None:
            self.title_edit.setText(book.title)
            self.author_edit.setText(book.author)
            self.discipline_edit.setText(book.discipline)
            if book.year is not None:
                self.year_edit.setText(str(book.year))

        form = QFormLayout(self)
        form.addRow("Название:", self.title_edit)
        form.addRow("Автор:", self.author_edit)
        form.addRow("Дисциплина:", self.discipline_edit)
        form.addRow("Год:", self.year_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self):
        title = self.title_edit.text().strip()
        author = self.author_edit.text().strip()
        discipline = self.discipline_edit.text().strip()
        year_text = self.year_edit.text().strip()
        if year_text == "":
            year = None
        else:
            try:
                year = int(year_text)
            except ValueError:
                raise ValueError("Год должен быть числом")
            if year < 1000 or year > 2100:
                raise ValueError("Проверьте год издания")
        return title, author, discipline, year


class CollectionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(STYLE)
        self.setWindowTitle("Новая коллекция")
        self.name_edit = QLineEdit()
        self.description_edit = QTextEdit()
        form = QFormLayout(self)
        form.addRow("Название:", self.name_edit)
        form.addRow("Описание:", self.description_edit)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)


class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.search_number = 0
        self.setWindowTitle("SciBookTracker")
        self.setStyleSheet(STYLE)
        self.resize(1100, 700)

        root = QWidget()
        layout = QVBoxLayout(root)
        title = QLabel("SciBookTracker")
        title.setStyleSheet("font-size: 22px; font-weight: bold; background: transparent;")
        subtitle = QLabel("Каталог учебной и научной литературы")
        subtitle.setStyleSheet("color: #9aa3ad; background: transparent;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.setCentralWidget(root)

        self._build_books_tab()
        self._build_collections_tab()
        self._build_notes_tab()
        self._build_stats_tab()

    def _build_books_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        filters = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Название, автор или дисциплина")
        self.discipline_box = QComboBox()
        self.discipline_box.addItem("Все дисциплины")
        self.status_filter_box = QComboBox()
        self.status_filter_box.addItem("Все статусы")
        self.status_filter_box.addItems(STATUSES)
        # Поиск запускается сразу, без отдельной кнопки.
        self.search_edit.textChanged.connect(self.load_books)
        self.discipline_box.currentTextChanged.connect(self.load_books)
        self.status_filter_box.currentTextChanged.connect(self.load_books)
        filters.addWidget(self.search_edit, 3)
        filters.addWidget(self.discipline_box, 1)
        filters.addWidget(self.status_filter_box, 1)
        layout.addLayout(filters)

        self.book_table = QTableWidget(0, 7)
        self.book_table.setHorizontalHeaderLabels(
            ["ID", "Название", "Автор", "Дисциплина", "Год", "Статус", "Прогресс"]
        )
        self.book_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.book_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.book_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.book_table.setColumnHidden(0, True)
        self.book_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.book_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.book_table.itemSelectionChanged.connect(self.on_book_selected)
        layout.addWidget(self.book_table)

        buttons = QHBoxLayout()
        add_button = QPushButton("Добавить")
        add_button.setObjectName("add")
        edit_button = QPushButton("Изменить")
        delete_button = QPushButton("Удалить")
        delete_button.setObjectName("delete")
        notes_button = QPushButton("Открыть заметки")
        add_button.clicked.connect(self.add_book)
        edit_button.clicked.connect(self.edit_book)
        delete_button.clicked.connect(self.delete_book)
        notes_button.clicked.connect(self.open_notes)
        buttons.addWidget(add_button)
        buttons.addWidget(edit_button)
        buttons.addWidget(delete_button)
        buttons.addWidget(notes_button)
        buttons.addStretch()
        buttons.addWidget(QLabel("Прогресс:"))
        self.progress_box = QSlider(Qt.Horizontal)
        self.progress_box.setRange(0, 100)
        self.progress_box.setFixedWidth(160)
        self.progress_label = QLabel("0%")
        self.progress_box.valueChanged.connect(self.update_progress_label)
        buttons.addWidget(self.progress_box)
        buttons.addWidget(self.progress_label)
        progress_button = QPushButton("Сохранить прогресс")
        progress_button.setObjectName("add")
        progress_button.clicked.connect(self.save_progress)
        buttons.addWidget(progress_button)
        self.status_box = QComboBox()
        self.status_box.addItems(STATUSES)
        buttons.addWidget(self.status_box)
        status_button = QPushButton("Изменить статус")
        status_button.clicked.connect(self.save_status)
        buttons.addWidget(status_button)
        layout.addLayout(buttons)

        self.tabs.addTab(page, "Библиотека")

    def _build_collections_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        row = QHBoxLayout()
        self.collection_list = QListWidget()
        self.collection_list.currentItemChanged.connect(self.load_collection_books)
        self.collection_table = QTableWidget(0, 4)
        self.collection_table.setHorizontalHeaderLabels(["ID", "Название", "Автор", "Дисциплина"])
        self.collection_table.setColumnHidden(0, True)
        self.collection_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        row.addWidget(self.collection_list, 1)
        row.addWidget(self.collection_table, 3)
        layout.addLayout(row)

        buttons = QHBoxLayout()
        add_button = QPushButton("Создать коллекцию")
        add_button.setObjectName("add")
        delete_button = QPushButton("Удалить коллекцию")
        delete_button.setObjectName("delete")
        put_button = QPushButton("Добавить выбранную книгу")
        put_button.setObjectName("add")
        remove_button = QPushButton("Убрать книгу из коллекции")
        remove_button.setObjectName("delete")
        add_button.clicked.connect(self.add_collection)
        delete_button.clicked.connect(self.delete_collection)
        put_button.clicked.connect(self.add_book_to_collection)
        remove_button.clicked.connect(self.remove_book_from_collection)
        buttons.addWidget(add_button)
        buttons.addWidget(delete_button)
        buttons.addWidget(put_button)
        buttons.addWidget(remove_button)
        layout.addLayout(buttons)
        hint = QLabel("Сначала выберите книгу на вкладке «Библиотека», затем коллекцию здесь.")
        hint.setStyleSheet("color: #9aa3ad; background: transparent;")
        layout.addWidget(hint)
        self.tabs.addTab(page, "Коллекции")

    def _build_notes_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.notes_book_box = QComboBox()
        self.notes_book_box.currentIndexChanged.connect(self.load_notes)
        self.notes_list = QListWidget()
        self.note_edit = QTextEdit()
        self.note_edit.setPlaceholderText("Текст заметки")
        self.note_edit.setMaximumHeight(100)
        add_button = QPushButton("Добавить заметку")
        add_button.setObjectName("add")
        delete_button = QPushButton("Удалить заметку")
        delete_button.setObjectName("delete")
        add_button.clicked.connect(self.add_note)
        delete_button.clicked.connect(self.delete_note)
        layout.addWidget(QLabel("Книга:"))
        layout.addWidget(self.notes_book_box)
        layout.addWidget(self.notes_list)
        layout.addWidget(self.note_edit)
        row = QHBoxLayout()
        row.addWidget(add_button)
        row.addWidget(delete_button)
        layout.addLayout(row)
        self.tabs.addTab(page, "Заметки")

    def _build_stats_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        self.stats_label = QLabel("Статистика ещё не загружена")
        self.stats_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.stats_label.setWordWrap(True)
        refresh_button = QPushButton("Обновить статистику")
        refresh_button.clicked.connect(self.load_statistics)
        layout.addWidget(self.stats_label)
        layout.addWidget(refresh_button)
        self.tabs.addTab(page, "Статистика")

    def show_error(self, error):
        QMessageBox.critical(self, "Ошибка", str(error))

    def selected_book_id(self):
        rows = self.book_table.selectionModel().selectedRows()
        if len(rows) == 0:
            return None
        item = self.book_table.item(rows[0].row(), 0)
        if item is None:
            return None
        return int(item.text())

    def selected_collection_id(self):
        item = self.collection_list.currentItem()
        if item is None:
            return None
        return int(item.data(Qt.UserRole))

    def chosen_discipline(self):
        text = self.discipline_box.currentText()
        if text == "Все дисциплины":
            return ""
        return text

    def chosen_status_filter(self):
        text = self.status_filter_box.currentText()
        if text == "Все статусы":
            return ""
        return text

    def fill_book_table(self, table, books, with_status):
        table.setRowCount(len(books))
        for row, book in enumerate(books):
            if book.year is None:
                year = ""
            else:
                year = str(book.year)
            if with_status:
                values = [
                    str(book.id), book.title, book.author, book.discipline,
                    year, book.status, str(book.progress) + "%",
                ]
            else:
                values = [str(book.id), book.title, book.author, book.discipline]
            for col, value in enumerate(values):
                table.setItem(row, col, QTableWidgetItem(value))

    def update_progress_label(self, value):
        self.progress_label.setText(str(value) + "%")

    def on_book_selected(self):
        row = self.book_table.currentRow()
        if row < 0:
            return
        status_item = self.book_table.item(row, 5)
        progress_item = self.book_table.item(row, 6)
        if status_item is None or progress_item is None:
            return
        self.status_box.setCurrentText(status_item.text())
        progress = int(progress_item.text().replace("%", ""))
        self.progress_box.setValue(progress)
        self.progress_label.setText(str(progress) + "%")

    async def refresh_all(self):
        await self.load_disciplines()
        await self.load_books()
        await self.load_collections()
        await self.load_statistics()

    @asyncSlot()
    async def load_disciplines(self):
        current = self.discipline_box.currentText()
        names = await run_db(self.db.discipline_names)
        self.discipline_box.blockSignals(True)
        self.discipline_box.clear()
        self.discipline_box.addItem("Все дисциплины")
        self.discipline_box.addItems(names)
        index = self.discipline_box.findText(current)
        if index < 0:
            index = 0
        self.discipline_box.setCurrentIndex(index)
        self.discipline_box.blockSignals(False)

    @asyncSlot()
    async def load_books(self):
        # Если человек уже ввёл следующую букву, старый ответ не показываем.
        self.search_number = self.search_number + 1
        number = self.search_number
        try:
            selected_id = self.selected_book_id()
            books = await run_db(
                self.db.search_books,
                self.search_edit.text().strip(),
                self.chosen_discipline(),
                self.chosen_status_filter(),
            )
            if number != self.search_number:
                return
            self.book_table.blockSignals(True)
            self.fill_book_table(self.book_table, books, True)
            self.book_table.blockSignals(False)

            selected_row = -1
            row = 0
            while row < self.book_table.rowCount():
                if int(self.book_table.item(row, 0).text()) == selected_id:
                    selected_row = row
                row = row + 1
            if selected_row >= 0:
                self.book_table.selectRow(selected_row)
                self.on_book_selected()
            else:
                self.book_table.clearSelection()

            await self.fill_notes_books()
        except Exception as error:
            self.book_table.blockSignals(False)
            if number == self.search_number:
                self.show_error(error)

    async def fill_notes_books(self):
        current_id = self.notes_book_box.currentData()
        books = await run_db(self.db.get_books)
        self.notes_book_box.blockSignals(True)
        self.notes_book_box.clear()
        for book in books:
            self.notes_book_box.addItem(book.title + " — " + book.author, book.id)
        index = self.notes_book_box.findData(current_id)
        if index < 0:
            index = 0
        self.notes_book_box.setCurrentIndex(index)
        self.notes_book_box.blockSignals(False)
        await self.load_notes()

    @asyncSlot()
    async def add_book(self):
        dialog = BookDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            title, author, discipline, year = dialog.values()
            await run_db(self.db.add_book, Book(
                title=title, author=author, discipline=discipline, year=year,
            ))
            await self.load_disciplines()
            await self.load_books()
            await self.load_statistics()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def edit_book(self):
        book_id = self.selected_book_id()
        if book_id is None:
            self.show_error("Сначала выберите книгу в таблице")
            return
        try:
            book = await run_db(self.db.get_book, book_id)
            dialog = BookDialog(self, book)
            if dialog.exec() != QDialog.Accepted:
                return
            title, author, discipline, year = dialog.values()
            book.title = title
            book.author = author
            book.discipline = discipline
            book.year = year
            await run_db(self.db.update_book, book)
            await self.load_disciplines()
            await self.load_books()
            await self.load_statistics()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def delete_book(self):
        book_id = self.selected_book_id()
        if book_id is None:
            self.show_error("Сначала выберите книгу в таблице")
            return
        answer = QMessageBox.question(self, "Удаление", "Удалить выбранную книгу и её заметки?")
        if answer != QMessageBox.Yes:
            return
        try:
            await run_db(self.db.delete_book, book_id)
            await self.load_disciplines()
            await self.load_books()
            await self.load_collections()
            await self.load_statistics()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def save_progress(self):
        book_id = self.selected_book_id()
        if book_id is None:
            self.show_error("Сначала выберите книгу в таблице")
            return
        try:
            await run_db(self.db.set_progress, book_id, self.progress_box.value())
            await self.load_books()
            await self.load_statistics()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def save_status(self):
        book_id = self.selected_book_id()
        if book_id is None:
            self.show_error("Сначала выберите книгу в таблице")
            return
        try:
            await run_db(self.db.set_status, book_id, self.status_box.currentText())
            await self.load_books()
            await self.load_statistics()
        except Exception as error:
            self.show_error(error)

    def open_notes(self):
        book_id = self.selected_book_id()
        if book_id is None:
            self.show_error("Сначала выберите книгу в таблице")
            return
        index = self.notes_book_box.findData(book_id)
        if index >= 0:
            self.tabs.setCurrentIndex(2)
            self.notes_book_box.setCurrentIndex(index)

    @asyncSlot()
    async def load_collections(self):
        try:
            selected_id = self.selected_collection_id()
            collections = await run_db(self.db.get_collections)
            books = await run_db(self.db.get_books)
            self.collection_list.blockSignals(True)
            self.collection_list.clear()
            chosen = 0
            index = 0
            for collection in collections:
                amount = 0
                for book in books:
                    if collection.id in book.collections:
                        amount = amount + 1
                item = QListWidgetItem(collection.name + " (" + str(amount) + ")")
                item.setData(Qt.UserRole, collection.id)
                item.setToolTip(collection.description)
                self.collection_list.addItem(item)
                if collection.id == selected_id:
                    chosen = index
                index = index + 1
            if self.collection_list.count() > 0:
                self.collection_list.setCurrentRow(chosen)
            self.collection_list.blockSignals(False)
            await self.load_collection_books()
        except Exception as error:
            self.collection_list.blockSignals(False)
            self.show_error(error)

    @asyncSlot()
    async def load_collection_books(self):
        collection_id = self.selected_collection_id()
        if collection_id is None:
            self.collection_table.setRowCount(0)
            return
        try:
            books = await run_db(self.db.books_in_collection, collection_id)
            self.fill_book_table(self.collection_table, books, False)
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def add_collection(self):
        dialog = CollectionDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return
        try:
            await run_db(
                self.db.add_collection,
                dialog.name_edit.text(),
                dialog.description_edit.toPlainText(),
            )
            await self.load_collections()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def delete_collection(self):
        collection_id = self.selected_collection_id()
        if collection_id is None:
            self.show_error("Сначала выберите коллекцию")
            return
        answer = QMessageBox.question(self, "Удаление", "Удалить выбранную коллекцию?")
        if answer != QMessageBox.Yes:
            return
        try:
            await run_db(self.db.delete_collection, collection_id)
            await self.load_collections()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def add_book_to_collection(self):
        book_id = self.selected_book_id()
        collection_id = self.selected_collection_id()
        if book_id is None:
            self.show_error("Сначала выберите книгу на вкладке «Библиотека»")
            return
        if collection_id is None:
            self.show_error("Сначала выберите коллекцию")
            return
        try:
            await run_db(self.db.put_book_in_collection, book_id, collection_id, True)
            await self.load_collections()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def remove_book_from_collection(self):
        collection_id = self.selected_collection_id()
        row = self.collection_table.currentRow()
        if collection_id is None or row < 0:
            self.show_error("Выберите книгу внутри коллекции")
            return
        book_id = int(self.collection_table.item(row, 0).text())
        try:
            await run_db(self.db.put_book_in_collection, book_id, collection_id, False)
            await self.load_collections()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def load_notes(self):
        book_id = self.notes_book_box.currentData()
        self.notes_list.clear()
        if book_id is None:
            return
        try:
            notes = await run_db(self.db.get_notes, int(book_id))
            for note in notes:
                item = QListWidgetItem(str(note.created_at) + "\n" + note.text)
                item.setData(Qt.UserRole, note.id)
                self.notes_list.addItem(item)
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def add_note(self):
        book_id = self.notes_book_box.currentData()
        if book_id is None:
            self.show_error("Сначала выберите книгу")
            return
        try:
            await run_db(self.db.add_note, int(book_id), self.note_edit.toPlainText())
            self.note_edit.clear()
            await self.load_notes()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def delete_note(self):
        item = self.notes_list.currentItem()
        if item is None:
            self.show_error("Сначала выберите заметку")
            return
        try:
            await run_db(self.db.delete_note, int(item.data(Qt.UserRole)))
            await self.load_notes()
        except Exception as error:
            self.show_error(error)

    @asyncSlot()
    async def load_statistics(self):
        try:
            books = await run_db(self.db.get_books)
            self.stats_label.setText(statistics_text(books))
        except Exception as error:
            self.show_error(error)
