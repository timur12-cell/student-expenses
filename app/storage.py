import hashlib
import hmac
import json
import os
import secrets
from datetime import date
import tempfile
from pathlib import Path


def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"categories": [], "expenses": {}, "admin_key": ""}
    except ValueError as error:
        raise ValueError("Файл данных повреждён. Восстановите резервную копию.") from error
    try:
        categories, expenses = data["categories"], data["expenses"]
        if not isinstance(categories, list) or not isinstance(expenses, dict):
            raise ValueError
        if not isinstance(data["admin_key"], str):
            raise ValueError
        for item in categories:
            if not isinstance(item["name"], str) or not isinstance(item["active"], bool):
                raise ValueError
        for key, entry in expenses.items():
            int(key)
            index, amount = entry["category"], entry["amount"]
            if type(index) is not int or not 0 <= index < len(categories):
                raise ValueError
            if type(amount) is not int or amount <= 0:
                raise ValueError
            if date.fromisoformat(entry["day"]).isoformat() != entry["day"]:
                raise ValueError
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Структура JSON нарушена. Восстановите резервную копию.") from error
    return data


def save(path, data):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def require(role, expected):
    if role != expected:
        raise ValueError("Команда недоступна для этой роли.")


def admin_login(path, password):
    data = load(path)
    if not password:
        raise ValueError("Введите пароль администратора.")
    saved = data["admin_key"]
    salt = bytes.fromhex(saved.split(":")[0]) if saved else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200000).hex()
    token = salt.hex() + ":" + digest
    if saved and not hmac.compare_digest(token, saved):
        raise ValueError("Неверный пароль.")
    if not saved:
        data["admin_key"] = token
        save(path, data)
