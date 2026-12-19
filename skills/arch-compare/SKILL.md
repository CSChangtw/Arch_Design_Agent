---
name: arch-compare
description: 建築設計的「圖面版本差異比對」階段。當使用者要比對新舊版 CAD 圖面（例如 A 版與 B 版、送審版與修正版），找出新增、刪除、修改的構件與文字，做設計變更審查、施工圖檢核、變更追蹤、確認審查意見有沒有改到，或要產生變更摘要時使用。比對前先確認單位、座標系統、基準點一致。產出 05_compare/changes.csv、change_summary.md 與各次比對明細。
---

# arch-compare 圖面版本差異比對

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。
> 會用 CAD 軟體讀圖時，先讀 `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md`。

## 輸入
新舊兩版圖面的 DXF（DWG 先轉 DXF，或經 AutoCAD MCP 讀取）、`02_classify/elements.csv`、圖號在 `01_extract/drawings.csv`。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 比對前確認：兩版的版本日期、單位、座標系統、基準點。腳本會檢查 `$INSUNITS` 與 `$INSBASE`，不一致就停下；
   先請使用者在 CAD 中統一（移到同一原點、同一單位），不要用 `--force` 硬比，除非使用者確認差異只是圖框位置。
2. 執行：
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/compare_dxf.py <專案> <舊.dxf> <新.dxf> --drawing <圖號> --from <舊版次> --to <新版次>`
   - `--tol`（預設 1 mm）：小於此值的座標差視為相同；圖面有微小重繪誤差時可放寬到 5。
   - `--near`（預設 1500 mm）：同圖層刪除＋新增的距離在此範圍內視為「修改」（例：門移位）。
3. 人工複核：逐筆對照兩版圖確認，對的把 `verified` 改成「是」；誤判（例：只是重畫同一條線）刪掉該列並在摘要註明。
4. 對照審查意見：每則已處理的意見，確認在差異中找得到對應修改；找不到就回報給 arch-review。
5. 差異影響構件時，交給 arch-classify 以新版重跑（同構件沿用編碼），再更新 `project.json.changes`（變更單）。
6. 重算摘要：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/status_report.py <專案>`（會由 changes.csv 重寫 change_summary.md）。
7. 執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`；未複核的差異列為「重要」。

## 實務數值
| 項目 | 建議 | 備註 |
|---|---|---|
| 容許誤差 tol | 1 mm；重繪誤差大時 5 mm | 經驗值 |
| 修改判定距離 near | 門窗移位 1500 mm；家具 500 mm | 經驗值 |
| 顏色慣例 | 新增綠、刪除紅、修改橙 | 與圖卡一致，畫標註時沿用 |
| 版次 | 輸入 `2` 與 `v2` 視為同一版；新舊相同會被拒絕 | |

## 產出格式
- `05_compare/changes.csv`：`code,drawing_id,from_rev,to_rev,change_type,element_id,location,impact,verified`
  例：`V-A1-01-AB-006,A1-01,A,B,修改,E-A1-01-006,"3450,4000｜A-DOOR",門窗：POLYLINE 900×120 @(4450,4000) → … @(3450,4000),是`
- `05_compare/change_<圖號>_<舊>-<新>.md`：本次比對明細。
- `05_compare/change_summary.md`：所有比對的總表（腳本產生）。

## 閘門
比對前已確認單位、座標系統、基準點一致；每筆差異已人工複核並寫入變更摘要。

## 交接
完成後把 `project.json.stages.compare` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-present。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> compare --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不判斷變更是否合法或是否需要變更設計申請；標示「需建築師確認」。
- 不改新舊任何一版的原始圖檔。
- 腳本找不到差異不等於沒有差異（例：圖塊內部修改、外部參考）；摘要中寫明比對範圍。
