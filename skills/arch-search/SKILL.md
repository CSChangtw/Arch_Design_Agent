---
name: arch-search
description: 建築設計的「設計資料檢索」階段。當使用者要依專案、圖號、構件類型、版次、日期或關鍵字找圖面、設計資料、規範與參考案例，追溯某項設計的來源，查某構件在哪些圖、哪些意見、哪些變更出現過，做專案複盤、知識查詢或跨團隊協作時使用。結果附版次、來源路徑與核定狀態，優先採用核定版。產出 09_search/sources.csv 與 search_log.md。
---

# arch-search 設計資料檢索

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 輸入
專案的全部資料表、`09_search/sources.csv`（外部資料登錄：法規、任務書、計算書、參考案例）。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 登錄資料來源：使用者提到的文件、規範、參考案例加到 `sources.csv`，寫清楚路徑、版次、日期、是否核定、存取權限。
   法規以全國法規資料庫（https://law.moj.gov.tw/）現行版為準，版次寫「現行」並記查詢日期。
2. 檢索：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/search.py <專案> 關鍵字 [關鍵字…] [--table drawings,elements] [--drawing A1-01] [--rev B] [--approved-only] [--log]`
   多個關鍵字為「都要有」；`--log` 把查詢記進 `search_log.md`。
3. 回答時每筆附：來源檔、編碼、圖號、版次、核定狀態。同一內容有多個版本時，先列核定版，並說明其他版本的差異在哪（交給 arch-compare 查）。
4. 資料表找不到時才看專案以外的資料（使用者的資料夾、網路）；外部資料引用前先登錄到 sources.csv。
5. 存取權限：sources 的 access 寫「專案成員」或更嚴的，不貼到對外文件或簡報。

## 實務數值
| 項目 | 建議 | 備註 |
|---|---|---|
| 資料類型 | 圖面、法規、規範、任務書、核定文件、計算書、參考案例、會議紀錄 | |
| 核定狀態 | 是／否 | 「否」的資料引用時要註明未核定 |
| 優先順序 | 核定版 → 最新日期 → 其他 | search.py 已照此排序 |

## 產出格式
- `09_search/sources.csv`：`code,title,type,path,revision,date,approved,access`
  例：`S-02,業主設計任務書,任務書,00_brief/任務書_v2.pdf,v2,2026-04-30,是,專案成員`
- `09_search/search_log.md`：每次查詢的條件與結果表。

## 閘門
引用的資料都有版次、來源路徑與核定狀態；優先採用核定版。

## 交接
完成後把 `project.json.stages.search` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給需要引用資料的技能（通常是 arch-spec、arch-present）。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> search --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不引用沒有來源路徑的資料；不把未核定資料當成定案。
- 不解釋法規適用與否，標示「需建築師確認」。
