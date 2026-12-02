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
    return "👶 %s个月 · 当前轮换%s道 · 双份备料，按食欲分餐" % (menu["age_months"], count)


def meal_label(menu, slot):
    defaults = {"breakfast": ("早餐", "08:00–09:00"), "lunch": ("午餐", "12:00–13:00"), "dinner": ("晚餐", "17:00–18:00")}
    name, time = defaults[slot]
    return name + " " + (menu or {}).get("meal_times", {}).get(slot, time)


def dinner_options(menu, lunch):
    meals = menu.get("lunch", [])
    if not meals:
        return []
    offset = 7 % len(meals)
    return [meal for meal in meals[offset:] + meals[:offset]
            if meal["name"] != (lunch or {}).get("name")]
