# Ника Краснопольская
# Статистика по материалам. Раньше это входило в часть Яромира.

def make_statistics(books):
    """Считает, сколько книг в каждом статусе, и средний процент изучения."""
    total = len(books)
    not_started = 0
    in_progress = 0
    done = 0
    progress_sum = 0
    by_discipline = {}

    for book in books:
        progress_sum = progress_sum + book.progress
        if book.status == "не начата":
            not_started = not_started + 1
        elif book.status == "изучена":
            done = done + 1
        else:
            in_progress = in_progress + 1

        name = book.discipline
        if name not in by_discipline:
            by_discipline[name] = {"count": 0, "done": 0, "progress_sum": 0}
        by_discipline[name]["count"] = by_discipline[name]["count"] + 1
        by_discipline[name]["progress_sum"] = by_discipline[name]["progress_sum"] + book.progress
        if book.status == "изучена":
            by_discipline[name]["done"] = by_discipline[name]["done"] + 1

    if total == 0:
        average = 0
        done_percent = 0
    else:
        average = round(progress_sum / total, 2)
        done_percent = round(100 * done / total, 2)

    return {
        "total": total,
        "not_started": not_started,
        "in_progress": in_progress,
        "done": done,
        "average": average,
        "done_percent": done_percent,
        "by_discipline": by_discipline,
    }


def statistics_text(books):
    """Собирает текст для вкладки «Статистика»."""
    data = make_statistics(books)
    lines = [
        "Всего материалов: " + str(data["total"]),
        "Не начата: " + str(data["not_started"]),
        "В процессе: " + str(data["in_progress"]),
        "Изучена: " + str(data["done"]),
        "Доля изученных: " + str(data["done_percent"]) + "%",
        "Средний прогресс: " + str(data["average"]) + "%",
        "",
        "По дисциплинам:",
    ]
    names = list(data["by_discipline"].keys())
    names.sort()
    for name in names:
        item = data["by_discipline"][name]
        if item["count"] == 0:
            average = 0
        else:
            average = round(item["progress_sum"] / item["count"], 2)
        lines.append(
            name + ": " + str(item["count"]) + " всего, "
            + str(item["done"]) + " изучено, средний прогресс " + str(average) + "%"
        )
    return "\n".join(lines)
