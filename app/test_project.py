"""Проверяем модули на временном журнале."""
from pathlib import Path
import tempfile
import unittest

import categories as cat
import transactions as tx
from reports import summary
from storage import load, admin_login


class Scenarios(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "expenses.json"

    def seed(self):
        cat.change(self.path, "admin", "create", "Транспорт")
        cat.change(self.path, "admin", "create", "Еда")
        tx.record(self.path, "student", "23.11.2026", "42", 0)
        tx.record(self.path, "student", "24.11.2026", "185,50", 1)

    def totals(self):
        return summary(self.path, "student", "23.11.2026", "24.11.2026")

    def test_01_save_reopen(self):
        self.seed()
        self.assertEqual(self.totals(), {"Транспорт": 4200, "Еда": 18550})
        self.assertEqual(len(load(self.path)["expenses"]), 2)

    def test_02_invalid_amount(self):
        self.seed()
        before = self.path.read_bytes()
        for value in ["0", "1,999"]:
            with self.assertRaises(ValueError):
                tx.record(self.path, "student", "24.11.2026", value, 1)
        self.assertEqual(before, self.path.read_bytes())

    def test_03_archived_category(self):
        self.seed()
        cat.change(self.path, "admin", "rename", "Питание", 1)
        cat.change(self.path, "admin", "archive", index=1)
        self.assertEqual(self.totals()["Питание"], 18550)
        with self.assertRaises(ValueError):
            tx.record(self.path, "student", "24.11.2026", "10", 1)
        tx.record(self.path, "student", "24.11.2026", "165,50", 1, "2")

    def test_04_edit_delete(self):
        self.seed()
        tx.record(self.path, "student", "24.11.2026", "165,50", 1, "2")
        self.assertEqual(sum(self.totals().values()), 20750)
        tx.remove(self.path, "student", "1")
        self.assertEqual(self.totals(), {"Еда": 16550})

    def test_05_period(self):
        self.seed()
        for when, value in [("22.11.2026", "63"), ("25.11.2026", "71")]:
            tx.record(self.path, "student", when, value, 0)
        self.assertEqual(sum(self.totals().values()), 22750)
        self.assertEqual(summary(self.path, "student", "26.11.2026", "26.11.2026"), {})
        with self.assertRaises(ValueError):
            summary(self.path, "student", "24.11.2026", "23.11.2026")

    def test_06_roles(self):
        self.seed()
        admin_login(self.path, "пример")
        with self.assertRaises(ValueError):
            admin_login(self.path, "другой")
        before = self.path.read_bytes()
        for action in ("create", "archive", "rename"):
            with self.assertRaises(ValueError):
                cat.change(self.path, "student", action, "Х", 0)
        for call, args in [(tx.remove, ("1",)), (tx.record, ("24.11.2026", "1", 0)),
                           (tx.record, ("24.11.2026", "1", 0, "1")),
                           (summary, ("23.11.2026", "24.11.2026"))]:
            with self.assertRaises(ValueError):
                call(self.path, "admin", *args)
        self.assertEqual(before, self.path.read_bytes())
