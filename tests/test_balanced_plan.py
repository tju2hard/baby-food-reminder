import json
import re
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from menu_rules import plan_day


class BalancedPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.menu = json.loads((ROOT / "menu.json").read_text())

    def test_food_profiles_match_actual_ingredients(self):
        vegetables = ["菠菜", "番茄", "南瓜", "胡萝卜", "西兰花", "小白菜", "西葫芦", "丝瓜", "冬瓜", "大白菜", "菜花"]
        for key in ("breakfast_porridge", "breakfast_pancake", "lunch"):
            for meal in self.menu[key]:
                ingredients = "|".join(meal["ingredients"])
                p = meal["food_profile"]
                self.assertEqual(set(p["vegetables"]), {v for v in vegetables if v in ingredients}, meal["name"])
                self.assertEqual(p["orange"], any(v in ingredients for v in ("南瓜", "胡萝卜")))
                self.assertEqual(p["liver"], "猪肝" in ingredients)
                self.assertEqual(p["eggs"], sum(float(n) for n in re.findall(r"鸡蛋\s+(\d+(?:\.\d+)?)", ingredients)))

    def test_whole_year_satisfies_actual_food_constraints(self):
        start = date.fromisoformat(self.menu["start_date"])
        orange_days = []
        for i in range(365):
            day = date(2026, 11, 14) + timedelta(days=i)
            meals = plan_day(self.menu, day)
            profiles = [m["food_profile"] for m in meals]
            self.assertNotEqual(meals[2]["name"], meals[3]["name"])
            self.assertEqual(meals[0]["kind"], "粥")
            self.assertEqual(meals[3]["kind"], "粥")
            self.assertNotEqual(meals[0]["name"], meals[3]["name"])
            self.assertIn(meals[1]["kind"], ("小饼", "蒸饼"))
            self.assertIn(meals[2]["kind"], self.menu["meal_pattern"]["lunch_kinds"])
            proteins = [m["protein"] for m in meals if m["protein"]]
            self.assertEqual(len(proteins), len(set(proteins)))
            self.assertLessEqual(sum(p["eggs"] for p in profiles), 2)
            self.assertGreaterEqual(len({v for p in profiles for v in p["vegetables"]}), 3)
            orange = sum(p["orange"] for p in profiles)
            self.assertLessEqual(orange, 1)
            orange_days.append(bool(orange))
            if i >= 6:
                self.assertLessEqual(sum(orange_days[-7:]), 2)
            if i:
                self.assertFalse(orange_days[-1] and orange_days[-2])
            expected = self.menu["balance_rules"]["main_protein_pairs"][(day - start).days % 7]
            self.assertEqual([meals[2]["protein"], meals[3]["protein"]], expected)
            if any(p["liver"] for p in profiles):
                self.assertEqual((day - start).days % 7, 6)

    def test_impossible_constraints_fail_explicitly(self):
        impossible = dict(self.menu, balance_rules=dict(self.menu["balance_rules"], min_vegetable_types=100))
        with self.assertRaisesRegex(ValueError, "无法满足"):
            plan_day(impossible, date(2026, 12, 3))
