import json
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from menu_rules import SECTIONS, age_months, menu_for_date, dinner_options
import send_reminder as local
import send_reminder_cloud as cloud


class AgeMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.menu = json.loads((ROOT / "menu.json").read_text())

    def test_birthday_boundaries(self):
        for day, months, count in [
            ("2026-11-13", 17, 19), ("2026-11-14", 18, 41),
            ("2027-02-13", 20, 41), ("2027-02-14", 21, 44),
            ("2027-05-13", 23, 44), ("2027-05-14", 24, 48),
            ("2028-02-29", 33, 48),
        ]:
            with self.subTest(day=day):
                target = date.fromisoformat(day)
                self.assertEqual(age_months(self.menu["birth_date"], target), months)
                filtered = menu_for_date(self.menu, target)
                self.assertEqual(sum(len(filtered[key]) for key in SECTIONS), count)
                self.assertTrue(all(meal["min_months"] <= months
                                    for key in SECTIONS for meal in filtered[key]))
        self.assertEqual(sum(len(self.menu[key]) for key in SECTIONS), 48)

    def test_current_menu_contains_rice_and_future_menu_is_excluded(self):
        current = menu_for_date(self.menu, date(2026, 11, 30))
        self.assertGreaterEqual(sum("饭" in meal["name"] for meal in current["lunch"]), 10)
        self.assertNotIn("白菜牛肉软饺子", [meal["name"] for meal in current["lunch"]])

    def test_python_senders_pick_same_eligible_meals(self):
        for months, day in [(18, date(2026, 11, 30)), (21, date(2027, 2, 14)), (24, date(2027, 5, 14))]:
            current = menu_for_date(self.menu, day)
            start = date.fromisoformat(self.menu["start_date"])
            used = set()
            for section in SECTIONS:
                a, err = local.pick_balanced(current[section], start, day, used)
                b, cloud_err = cloud.pick_balanced(current[section], start, day, used)
                self.assertIsNone(err)
                self.assertIsNone(cloud_err)
                self.assertEqual(a, b)
                self.assertLessEqual(a["min_months"], months)
                used.add(a["protein"])

    def test_legacy_menu_without_birth_date_stays_compatible(self):
        legacy = {"lunch": [{"name": "面"}]}
        self.assertEqual(menu_for_date(legacy, date(2026, 11, 30)), legacy)

    def test_three_meals_times_selection_and_shopping_totals(self):
        start = date.fromisoformat(self.menu["start_date"])
        for offset in range(180):
            day = date(2026, 12, 2) + timedelta(days=offset)
            menu = menu_for_date(self.menu, day)
            used = set()
            meals = []
            for key in SECTIONS:
                meal, error = local.pick_balanced(menu[key], start, day, used)
                self.assertIsNone(error)
                meals.append(meal)
                used.add(meal["protein"])
            dinner, error = local.pick_balanced(dinner_options(menu, meals[-1]), start, day, used)
            self.assertIsNone(error)
            self.assertNotEqual(dinner["name"], meals[-1]["name"])
            self.assertEqual(dinner, cloud.pick_balanced(dinner_options(menu, meals[-1]), start, day, used)[0])
            meals.append(dinner)
            for sender in (local, cloud):
                message = sender.format_message(*meals[:3], day, dinner, menu)
                for label in ("早餐 08:00–09:00", "午餐 12:00–13:00", "晚餐 17:00–18:00"):
                    self.assertIn(label, message)
                for meal in meals:
                    self.assertIn(meal["name"], message)
        sample = [{"ingredients": ["大米 80g"]} for _ in range(4)]
        self.assertEqual(local.aggregate_ingredients(sample), ["  ☐ 大米 320g"])
        self.assertEqual(cloud.aggregate_ingredients(sample), ["  ☐ 大米 320g"])


if __name__ == "__main__":
    unittest.main()
