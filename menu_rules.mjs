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
  return `👶 ${menu.age_months}个月 · 当前轮换${count}道 · 双份备料，按食欲分餐`;
}


export function mealLabel(menu, slot) {
  const defaults = { breakfast: ["早餐", "08:00–09:00"], lunch: ["午餐", "12:00–13:00"], dinner: ["晚餐", "17:00–18:00"] };
  const [name, time] = defaults[slot];
  return name + " " + (menu?.meal_times?.[slot] || time);
}

// 午晚餐共享正餐菜库；晚餐错开七道，并排除午餐同一道菜。
export function dinnerOptions(menu, lunch) {
  const meals = menu.lunch || [];
  if (!meals.length) return [];
  const offset = 7 % meals.length;
  return [...meals.slice(offset), ...meals.slice(0, offset)].filter(meal => meal.name !== lunch?.name);
}
