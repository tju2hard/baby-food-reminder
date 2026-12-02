import assert from "node:assert/strict";
import fs from "node:fs";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { SECTIONS, ageMonths, menuForDate, planDay } from "../menu_rules.mjs";

const menu = JSON.parse(fs.readFileSync("menu.json", "utf8"));
const dates = ["2026-11-13", "2026-11-14", "2027-02-13", "2027-02-14", "2027-05-13", "2027-05-14", "2028-02-29"];
const pythonMenus = JSON.parse(execFileSync("python3", ["-c", `
import json
from datetime import date
from menu_rules import menu_for_date
with open('menu.json') as f: menu = json.load(f)
print(json.dumps([menu_for_date(menu, date.fromisoformat(d)) for d in ${JSON.stringify(dates)}]))
`], { encoding: "utf8" }));
for (let i = 0; i < dates.length; i++) {
  assert.deepEqual(menuForDate(menu, new Date(dates[i] + "T00:00:00Z")), pythonMenus[i]);
}
assert.equal(ageMonths(menu.birth_date, new Date("2026-12-01T00:00:00Z")), 18);
assert.throws(() => ageMonths("2025-02-30", new Date()), /出生日期无效/);

const plannedDates = Array.from({length: 365}, (_, i) => new Date(Date.UTC(2026, 10, 14 + i)).toISOString().slice(0, 10));
const pythonPlans = JSON.parse(execFileSync("python3", ["-c", `
import json
from datetime import date
from menu_rules import plan_day
with open('menu.json') as f: menu = json.load(f)
print(json.dumps([[m['name'] for m in plan_day(menu, date.fromisoformat(d))] for d in ${JSON.stringify(plannedDates)}]))
`], {encoding: "utf8"}));
for (let i = 0; i < plannedDates.length; i++) {
  assert.deepEqual(planDay(menu, new Date(plannedDates[i] + "T00:00:00Z")).map(m => m.name), pythonPlans[i]);
}

// Exercise the real worker at each phase; fetch is mocked so no reminder is sent.
const source = fs.readFileSync("cloudflare_worker.js", "utf8").replace(
  '"./menu_rules.mjs"', JSON.stringify(pathToFileURL(process.cwd() + "/menu_rules.mjs").href)
);
const worker = (await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"))).default;
const RealDate = globalThis.Date;
const realFetch = globalThis.fetch;
try {
  for (const [today, count] of [["2026-11-13", 41], ["2027-02-13", 44], ["2027-05-13", 48]]) {
    const now = new RealDate(today + "T06:00:00Z").getTime();
    globalThis.Date = class extends RealDate {
      constructor(...args) { super(...(args.length ? args : [now])); }
      static now() { return now; }
    };
    let body;
    globalThis.fetch = async (url, options) => {
      if (String(url).includes("menu.json")) return Response.json(menu);
      assert.match(String(url), /^https:\/\/sctapi.ftqq.com\//);
      body = new URLSearchParams(options.body).get("desp");
      return Response.json({ code: 0 });
    };
    const response = await worker.fetch(new Request("https://example.test/run", {
      headers: { Authorization: "Bearer test-token" },
    }), { TRIGGER_TOKEN: "test-token", WEIXIN_SENDKEYS: "test-key" });
    assert.equal(response.status, 200);
    assert.match(body, new RegExp(`月龄菜库${count}道`));
    for (const label of ["早餐 08:00–09:00", "午餐 12:00–13:00", "晚餐 17:00–18:00"]) {
      assert.ok(body.includes(label), label);
    }
    const lunchName = body.match(/午餐 12:00–13:00 · ([^\n]+)/)[1];
    const dinnerName = body.match(/晚餐 17:00–18:00 · ([^\n]+)/)[1];
    assert.notEqual(lunchName, dinnerName);
    const dinnerIndex = body.indexOf("晚餐 17:00–18:00");
    assert.ok(body.indexOf("晚餐配饼 · ") > dinnerIndex);
    assert.ok(!body.slice(0, dinnerIndex).includes("🥞"));
    const tomorrow = new Date(now + 86400000);
    const eligible = menuForDate(menu, tomorrow);
    for (const key of SECTIONS) {
      for (const meal of menu[key].filter(m => !eligible[key].includes(m))) {
        assert.ok(!body.includes(meal.name), `ineligible meal: ${meal.name}`);
      }
    }
  }
} finally {
  globalThis.Date = RealDate;
  globalThis.fetch = realFetch;
}
console.log("age menu tests passed: Python/JavaScript parity and worker phase boundaries");
