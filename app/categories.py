from storage import load, save, require


def change(path, role, action, name="", index=None):
    require(role, "admin")
    data = load(path)
    items = data["categories"]
    if action != "create" and (index is None or not 0 <= index < len(items)):
        raise ValueError("Выберите категорию.")
    if action in ("archive", "restore"):
        items[index]["active"] = action == "restore"
    elif action == "delete":
        rows = data["expenses"].values()
        if any(row["category"] == index for row in rows):
            raise ValueError("В категории есть покупки. Перенесите их в другую категорию или оставьте категорию в архиве.")
        items.pop(index)
        # После удаления категории меняются номера всех категорий за ней.
        for row in rows:
            if row["category"] > index:
                row["category"] -= 1
    else:
        name = name.strip()
        if not name:
            raise ValueError("Введите название категории.")
        for number, item in enumerate(items):
            if number != index and item["name"].casefold() == name.casefold():
                raise ValueError("Такая категория уже есть.")
        if action == "create":
            items.append({"name": name, "active": True})
        elif action == "rename":
            items[index]["name"] = name
        else:
            raise ValueError("Неизвестная команда.")
    save(path, data)
