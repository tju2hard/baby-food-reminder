// 轮换阶段用于逐步增加菜式，不代表医学上的食材准入年龄。
export const SECTIONS = ["breakfast_porridge", "breakfast_pancake", "lunch"];

export function ageMonths(birthDate, targetDate) {
  const birth = new Date(birthDate + "T00:00:00Z");
  if (!Number.isFinite(birth.getTime()) || birth.toISOString().slice(0, 10) !== birthDate) {
    throw new Error("出生日期无效");
  }
  return (targetDate.getUTCFullYear() - birth.getUTCFullYear()) * 12
    + targetDate.getUTCMonth() - birth.getUTCMonth()
    - (targetDate.getUTCDate() < birth.getUTCDate() ? 1 : 0);
}

export function menuForDate(menu, targetDate) {
  if (!menu.birth_date) return menu;
  const months = ageMonths(menu.birth_date, targetDate);
  const result = { ...menu, age_months: months };
  for (const section of SECTIONS) {
    result[section] = (menu[section] || []).filter(meal => months >= (meal.min_months ?? 12));
  }
  return result;
}

export function ageSummary(menu) {
  if (menu.age_months === undefined) return "";
  const count = SECTIONS.reduce((n, key) => n + menu[key].length, 0);
  return `👶 ${menu.age_months}个月 · 月龄菜库${count}道 · 双份备料，按食欲分餐`;
}


export function mealLabel(menu, slot) {
  const defaults = { breakfast: ["早餐", "08:00–09:00"], lunch: ["午餐", "12:00–13:00"], dinner: ["晚餐", "17:00–18:00"] };
  const [name, time] = defaults[slot];
  return name + " " + (menu?.meal_times?.[slot] || time);
}

// 按用餐结构选晚餐库；早晚共享粥库时排除早餐同一道粥。
export function dinnerOptions(menu, lunch) {
  const meals = (menu.meal_pattern?.dinner === "porridge_and_pancake" ? menu.breakfast_porridge : menu.lunch) || [];
  if (!meals.length) return [];
  const offset = 7 % meals.length;
  return [...meals.slice(offset), ...meals.slice(0, offset)].filter(meal => meal.name !== lunch?.name);
}

// 规则约束的是菜式搭配，不计算营养素达标或保证生长、肤色效果。
export function planDay(menu, targetDate) {
  menu = menuForDate(menu, targetDate);
  const delta = Math.floor((targetDate - new Date(menu.start_date + "T00:00:00Z")) / 86400000);
  if (delta < 0) throw new Error("菜单还没到开餐日");
  const rules = menu.balance_rules;
  const day = delta % 7;
  const profile = meal => meal.food_profile || { eggs: 0, orange: false, liver: false, vegetables: [] };
  const rotate = meals => {
    if (!meals.length) return [];
    const i = delta % meals.length;
    return [...meals.slice(i), ...meals.slice(0, i)];
  };
  const allowed = meals => rotate(meals || []).filter(meal => !rules || (
    (!profile(meal).orange || rules.orange_days.includes(day)) &&
    (!profile(meal).liver || day === rules.liver_day)
  ));
  const partialOK = meals => !rules || (
    meals.reduce((n, m) => n + profile(m).eggs, 0) <= rules.max_eggs_double_serving &&
    meals.filter(m => profile(m).orange).length <= rules.max_orange_dishes
  );
  const pair = rules && (menu.age_months ?? 18) >= 18 ? rules.main_protein_pairs[day] : null;
  for (const a of allowed(menu.breakfast_porridge)) {
    for (const b of allowed(menu.breakfast_pancake).filter(m => !menu.meal_pattern || ["小饼", "蒸饼"].includes(m.kind))) {
      if (!partialOK([a, b])) continue;
      for (const c of allowed(menu.lunch).filter(m => !menu.meal_pattern || menu.meal_pattern.lunch_kinds.includes(m.kind))) {
        if (pair && c.protein !== pair[0]) continue;
        if (!partialOK([a, b, c])) continue;
        for (const d of allowed(dinnerOptions(menu, menu.meal_pattern ? a : c))) {
          if (pair && d.protein !== pair[1]) continue;
          const meals = [a, b, c, d];
          if (!partialOK(meals)) continue;
          const proteins = meals.map(m => m.protein).filter(Boolean);
          if (rules && new Set(proteins).size < proteins.length) continue;
          if (rules && new Set(meals.flatMap(m => profile(m).vegetables)).size < rules.min_vegetable_types) continue;
          return meals;
        }
      }
    }
  }
  throw new Error("菜库无法满足当前搭配规则，请调整菜谱或规则");
}
