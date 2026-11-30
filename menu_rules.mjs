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
