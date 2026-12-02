# 宝宝辅食提醒

加加、玥玥生日：2025-05-14。每天北京时间14:00推送次日三餐的双份备料和做法：早餐08:00–09:00（主食＋配餐）、午餐12:00–13:00、晚餐17:00–18:00。用餐时段存于 `menu.json` 的 `meal_times`。备料提醒仍每天14:00发送一次。

菜单共48道：早餐主食12道、早餐配餐12道、午晚餐共享正餐24道，正餐包含米饭、焖饭、烩饭、面条和馄饨等。

| 用餐日起 | 月龄 | 可轮换菜数 |
|---|---|---|
| 2026-11-14 | 18个月 | 41 |
| 2027-02-14 | 21个月 | 44 |
| 2027-05-14 | 24个月及以后 | 48 |

按**用餐日**计算满月龄，再筛选 `min_months`，已加入的食谱继续保留。阶段只是逐步扩充的家庭轮换计划，不是食材医学准入年龄，也不会自动增加食物硬度或份量。24个月后持续轮换48道；新增菜式仍需编辑 `menu.json`，程序不在线自动生成食谱。

食材用量是双份备料参考，按食欲分餐。新食材先少量单独尝试，确认耐受后使用对应菜谱；过敏或禁忌需移除对应菜谱。继续保留不吃香菇及暂不使用红薯、紫薯、红枣的家庭偏好，已移除“必须两岁以后才能吃”的错误说法。食物按咀嚼能力处理得软熟、易入口；不以生日自动判断吞咽能力。

饮食处理参考：[NHS一岁以后饮食](https://www.nhs.uk/best-start-in-life/baby/weaning/what-to-feed-your-baby/over-12-months/)、[CDC预防噎呛](https://www.cdc.gov/infant-toddler-nutrition/foods-and-drinks/choking-hazards.html)。

## 校验与预览

```sh
python3 -m unittest discover -s tests
node tests/test_workers.mjs
node tests/test_age_menu.mjs
python3 send_reminder.py --preview
```

以上测试使用模拟发送，`--preview`不发微信、不更新发送状态。

## 上线

GitHub Pages 需要同时发布 `list/index.html`、`menu.json` 和 `menu_rules.mjs`。Python本地与Actions入口使用 `menu_rules.py`。

Cloudflare 使用可跟踪的配置，直接打包共享模块，无需复制源码到忽略目录：

```sh
npx wrangler deploy --config wrangler.babyfood.toml
```

Worker仍需现有 `WEIXIN_SENDKEYS` 和 `TRIGGER_TOKEN` Secrets。菜单从原仓库main分支获取，所以代码和菜单也需要同步到远端才能生效。部署不应手动调用 `/run`，以免额外发送提醒。

午晚餐从同一正餐菜库独立选菜，晚餐轮换位置错开七道，排除当天午餐同菜，并按主要蛋白标签尽量避重。备料清单合并早餐主食、早餐配餐、午餐、晚餐四项食材。48道统计按独立菜谱计算，不重复计算共享菜库。
