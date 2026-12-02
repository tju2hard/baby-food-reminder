"""按用餐日的实际月龄筛选轮换菜式。阶段不是医学食材准入年龄。"""
from datetime import date

SECTIONS = ("breakfast_porridge", "breakfast_pancake", "lunch")


def age_months(birth_date, target_date):
    birth = date.fromisoformat(birth_date)
    return ((target_date.year - birth.year) * 12 + target_date.month - birth.month
            - (target_date.day < birth.day))


def menu_for_date(menu, target_date):
    if not menu.get("birth_date"):
        return menu
    months = age_months(menu["birth_date"], target_date)
    result = dict(menu, age_months=months)
    for section in SECTIONS:
        result[section] = [meal for meal in menu.get(section, [])
                           if months >= meal.get("min_months", 12)]
    return result


def age_summary(menu):
    if "age_months" not in menu:
        return ""
    count = sum(len(menu[key]) for key in SECTIONS)
    return "👶 %s个月 · 月龄菜库%s道 · 双份备料，按食欲分餐" % (menu["age_months"], count)


def meal_label(menu, slot):
    defaults = {"breakfast": ("早餐", "08:00–09:00"), "lunch": ("午餐", "12:00–13:00"), "dinner": ("晚餐", "17:00–18:00")}
    name, time = defaults[slot]
    return name + " " + (menu or {}).get("meal_times", {}).get(slot, time)


def dinner_options(menu, lunch):
    meals = menu.get("breakfast_porridge" if menu.get("meal_pattern", {}).get("dinner") == "porridge_and_pancake" else "lunch", [])
    if not meals:
        return []
    offset = 7 % len(meals)
    return [meal for meal in meals[offset:] + meals[:offset]
            if meal["name"] != (lunch or {}).get("name")]


def plan_day(menu, target_date):
    menu = menu_for_date(menu, target_date)
    delta = (target_date - date.fromisoformat(menu["start_date"])).days
    if delta < 0:
        raise ValueError("菜单还没到开餐日")
    rules = menu.get("balance_rules")
    day = delta % 7

    def profile(meal):
        return meal.get("food_profile", {"eggs": 0, "orange": False, "liver": False, "vegetables": []})

    def allowed(meals):
        if not meals:
            return []
        i = delta % len(meals)
        return [meal for meal in meals[i:] + meals[:i] if not rules or (
            (not profile(meal)["orange"] or day in rules["orange_days"]) and
            (not profile(meal)["liver"] or day == rules["liver_day"]))]

    def partial_ok(meals):
        return not rules or (sum(profile(m)["eggs"] for m in meals) <= rules["max_eggs_double_serving"] and
                             sum(profile(m)["orange"] for m in meals) <= rules["max_orange_dishes"])

    pair = rules["main_protein_pairs"][day] if rules and menu.get("age_months", 18) >= 18 else None
    for a in allowed(menu.get("breakfast_porridge", [])):
        for b in allowed(menu.get("breakfast_pancake", [])):
            if menu.get("meal_pattern") and b.get("kind") not in ("小饼", "蒸饼"):
                continue
            if not partial_ok([a, b]):
                continue
            for c in allowed(menu.get("lunch", [])):
                if menu.get("meal_pattern") and c.get("kind") not in menu["meal_pattern"]["lunch_kinds"]:
                    continue
                if pair and c["protein"] != pair[0] or not partial_ok([a, b, c]):
                    continue
                for d in allowed(dinner_options(menu, a if menu.get("meal_pattern") else c)):
                    if pair and d["protein"] != pair[1]:
                        continue
                    meals = [a, b, c, d]
                    if not partial_ok(meals):
                        continue
                    proteins = [m.get("protein") for m in meals if m.get("protein")]
                    if rules and len(set(proteins)) < len(proteins):
                        continue
                    if rules and len({v for m in meals for v in profile(m)["vegetables"]}) < rules["min_vegetable_types"]:
                        continue
                    return meals
    raise ValueError("菜库无法满足当前搭配规则，请调整菜谱或规则")
