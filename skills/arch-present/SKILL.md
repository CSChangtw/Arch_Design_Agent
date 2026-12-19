---
name: arch-present
description: 建築設計的「簡報與成果彙整」階段。當使用者要做專案簡報、業主會議或設計審查會資料、階段成果展示、進度報告、決策會議資料，整理方案亮點、核定圖面與佐證、構件數量、版本變更、工作進度、待決事項時使用。簡報依「結論 → 佐證圖面 → 技術說明 → 進度與待決事項」排列，每頁標資料來源與責任人。產出 10_present/deck_outline.md，可再轉成 PowerPoint 或其他簡報格式。
---

# arch-present 簡報與成果彙整

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 輸入
`03_tasks/tasks.csv`、`04_review/comments.csv`、`05_compare/change_summary.md`、`08_spec/design_spec.md`、`project.json` 的 decisions。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 問清楚：對象（業主、審查委員、內部）、時間長度、要決定的事。
2. 更新統計：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/status_report.py <專案> --today <簡報日>`。
3. 產生大綱：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/deck_outline.py <專案> --today <簡報日> --owner <簡報負責人>`
   數字（核定圖數、構件數量、變更筆數、完成率、逾期、結案率）全部由腳本填入。
4. 撰寫結論與方案亮點：只依 `project.json.decisions`、核定圖面與設計說明書，**不可自行發明設計內容或效果**。
   每句話後面能指出資料來源；指不出來的改寫或刪掉。
5. 佐證圖面：用核定版圖面（drawings.csv status＝核定）；需要圖片時請使用者從 CAD 出 PDF 或 PNG，或經 MCP 截圖（唯讀）。
6. 轉成簡報檔：使用者要 PowerPoint 時，以 deck_outline.md 為唯一內容來源產生；每頁頁尾保留「資料來源｜責任人」。
7. 交付前核對：簡報上的數字與 deck_outline.md 一致；待決事項有負責人。

## 實務數值
| 項目 | 建議 | 備註 |
|---|---|---|
| 頁數 | 業主會議 8～12 頁；審查會 15～25 頁 | 經驗值 |
| 一頁一重點 | 標題寫結論句，不寫「平面圖」這種名詞 | 例：「主臥門西移 1 m，解決衣櫃衝突」 |
| 圖面 | 出圖比例標在圖旁；縮圖看不清的放局部放大 | |
| 進度 | 甘特圖或完成率＋逾期清單 | |

## 產出格式
`10_present/deck_outline.md`：
```
## 1. 結論
- …
資料來源：`project.json`｜責任人：林建築師
```
頁序固定：結論、方案亮點、佐證圖面、技術說明（構件數量、版本變更）、進度、待決事項，最後是總表。

## 閘門
簡報依「結論 → 佐證圖面 → 技術說明 → 進度與待決事項」排列；每頁標資料來源與責任人。

## 交接
完成後把 `project.json.stages.present` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-orchestrator。
會議中的決定記回 `project.json.decisions`；新的審查意見交給 arch-review。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> present --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不產生資料表裡沒有的數字、效果圖或設計承諾。
- 不寫法規、結構安全結論，標示「需建築師確認」「需技師確認」。
