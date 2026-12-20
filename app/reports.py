from storage import require, load
from datetime import date
from transactions import parse_date, rub


def period(role, start, finish):
    require(role, "student")
    first, last = parse_date(start), parse_date(finish)
    if first > last:
        raise ValueError("Начальная дата позже конечной.")
    return first, last


def totals(data, first=None, last=None):
    """За один проход считаем расходы для таблицы и графика."""
    groups, days = {}, {}
    for row in data["expenses"].values():
        when = date.fromisoformat(row["day"])
        if (first and when < first) or (last and when > last):
            continue
        name = data["categories"][row["category"]]["name"]
        groups[name] = groups.get(name, 0) + row["amount"]
        days[when] = days.get(when, 0) + row["amount"]
    return groups, days


def summary(path, role, start, finish):
    first, last = period(role, start, finish)
    return totals(load(path), first, last)[0]


def daily(path, role, start=None, finish=None):
    require(role, "student")
    return totals(load(path), start, finish)[1]


def write_csv(path, period, groups):
    import csv
    with open(path, "w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(["Период", period])
        writer.writerow(["Категория", "Сумма, руб."])
        for name, amount in sorted(groups.items(), key=lambda pair: -pair[1]):
            if name.lstrip().startswith(("=", "+", "-", "@")):
                name = "'" + name
            writer.writerow([name, rub(amount)])
        writer.writerow(["Итого", rub(sum(groups.values()))])
