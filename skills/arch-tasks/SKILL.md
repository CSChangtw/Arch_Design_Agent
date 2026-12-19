---
name: arch-tasks
description: 建築設計的「設計工作拆解」階段。當使用者要把建築方案或設計需求拆成可執行的工作項目、排工作、分派負責人、設定完成期限與優先級、訂交付成果與驗收條件，準備設計協調會議、專案規劃、施工圖整合，或問「誰在做什麼」「哪些逾期了」時使用。產出 03_tasks/tasks.csv 與 task_status.md（逾期、依負責人統計）。
---

# arch-tasks 設計工作拆解

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 輸入
設計需求或任務書、`01_extract/drawings.csv`（工作要對到圖號時用）。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 問清楚：設計階段（規劃、基本設計、細部設計、施工圖）、交付日、團隊成員與外部顧問（結構技師、機電顧問）。
2. 依 `${CLAUDE_PLUGIN_ROOT}/shared/PRACTICE_TW.md` 第 7 節的常用項目，從任務拆到「一個人、一份交付物、可驗收」的粒度。拆不下去的寫成待決事項。
3. 每項填齊五欄：負責人、完成期限、優先級（高、中、低）、交付成果、驗收條件。驗收條件寫可檢查的事（「結構柱梁尺寸回填構件表」），不寫「完成設計」。
4. 有先後關係的在 item 寫明（例：「機電整合（等結構協調）」），期限要排得合理。
5. 請使用者確認清單與負責人，確認後在 `project.json.decisions` 記一筆。
6. 統計：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/status_report.py <專案> [--today 2026-06-10]`，看 `03_tasks/task_status.md` 的缺漏與逾期。
7. 執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`。

## 實務數值
| 項目 | 建議 | 備註 |
|---|---|---|
| 工作粒度 | 1～10 個工作天 | 經驗值；太大追不動，太小管理成本高 |
| 優先級 | 高：卡住別人或送審關鍵；中：本期要完成；低：可延後 | |
| 外部顧問 | 負責人寫「姓名（外部）」，期限多留 3～5 個工作天回覆時間 | 經驗值 |
| 狀態 | 待辦、處理中、完成 | 「完成」才不算逾期 |

## 產出格式
- `03_tasks/tasks.csv`：`code,item,discipline,owner,due,priority,deliverable,acceptance,drawing_id,status`
  例：`T-02,結構設計協調,結構,陳技師（外部）,2026-05-29,高,結構平面圖與柱梁尺寸表,柱梁尺寸回填構件表,S1-01,處理中`
- `03_tasks/task_status.md`：腳本產生（欄位缺漏、逾期、依負責人、依優先級）。

## 閘門
每個工作項目都有負責人、完成期限、優先級、交付成果、驗收條件。

## 交接
完成後把 `project.json.stages.tasks` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-present。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> tasks --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不替使用者決定人事與合約分工；負責人由使用者指定。
- 不改其他階段的資料表；工作的進度以 status 欄為準，不從其他表推論。
