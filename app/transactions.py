import re
from datetime import date, datetime
from storage import load, save, require


def parse_date(text):
    try:
        return datetime.strptime(text.strip(), "%d.%m.%Y").date()
    except ValueError as error:
        raise ValueError("Введите дату в формате ДД.ММ.ГГГГ.") from error


def day(text):
    return parse_date(text).isoformat()


def money(text):
    value = text.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?", value):
        raise ValueError("Введите сумму до 12 цифр и не более двух знаков после запятой.")
    whole, _, fraction = value.partition(".")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0"))
    if cents <= 0:
        raise ValueError("Сумма должна быть больше нуля.")
    return cents


def rub(cents):
    return f"{cents // 100},{cents % 100:02d}"


def display_day(iso):
    return date.fromisoformat(iso).strftime("%d.%m.%Y")


def record(path, role, when, amount, category, key=None):
    require(role, "student")
    data = load(path)
    rows = data["expenses"]
    if key is not None and key not in rows:
        raise ValueError("Запись не найдена.")
    if category is None or not 0 <= category < len(data["categories"]):
        raise ValueError("Выберите категорию. Справочник заполняет администратор.")
    active = data["categories"][category]["active"]
    same_category = key is not None and rows[key]["category"] == category
    if not active and not same_category:
        raise ValueError("Категория находится в архиве.")
    entry = {"day": day(when), "amount": money(amount), "category": category}
    if key is None:
        key = str(max(map(int, rows), default=0) + 1)
    rows[key] = entry
    save(path, data)
    return key


def remove(path, role, key):
    require(role, "student")
    data = load(path)
    if key not in data["expenses"]:
        raise ValueError("Выберите расход.")
    del data["expenses"][key]
    save(path, data)
