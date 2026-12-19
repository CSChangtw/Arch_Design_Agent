---
name: arch-orchestrator
description: 建築設計 Agent 總控。當使用者要開一個建築設計案、接手或延續某案、問「現在做到哪」「下一步做什麼」、上傳一批 CAD 圖要從頭整理、改了某張圖要知道哪些要跟著更新，或需求跨兩個以上階段（例如「把這版圖擷取、分類、比對後出說明書和簡報」）時使用。負責階段順序、閘門、版本、交接與進度看板，並調度其他 10 個 arch-* 技能。只改單一項目（只檢查圖號、只彙整意見）時不必經過總控，直接用對應技能。
---

# arch-orchestrator 總控

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 先讀
- `${CLAUDE_PLUGIN_ROOT}/shared/PROJECT_MODEL.md`：資料夾、資料表、編碼、交接與依賴。
- 會碰 CAD／BIM 軟體時：`${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md`。
- 台灣實務數值與慣例：`${CLAUDE_PLUGIN_ROOT}/shared/PRACTICE_TW.md`。

## 啟動
1. 找專案資料夾（含 `project.json`）。沒有就問案名後執行：
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/init_project.py <資料夾> --name "<案名>" --client "<委託人>"`
   使用者的 CAD 原始檔建議放在 `<專案>/00_cad/`，只讀不改。
2. 讀 `project.json`，用一張表報告：各階段狀態、目前版本、未關閉的變更、最後一筆交接。
3. 執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`，把阻擋與重要的問題列在看板下方。

## 階段與閘門

| # | 階段 | 技能 | 上游 | 閘門（進下一步前必須成立） |
|---|---|---|---|---|
| 1 | 圖面資訊擷取 | arch-extract | — | 圖面清單每張圖都有圖號、圖名、版次、比例；尺寸、標註、空間名稱都對應到圖號，無法辨識者標「待確認」 |
| 2 | CAD 構件分類 | arch-classify | 1 | 每個構件有類別（牆體、門窗、柱梁、樓板、樓梯、其他）與專業（結構、建築、機電、裝修）；數量統計由腳本產生 |
| 3 | 設計工作拆解 | arch-tasks | 1 | 每個工作項目都有負責人、完成期限、優先級、交付成果、驗收條件 |
| 4 | 審查意見與圖面註記彙整 | arch-review | 1 | 每則意見都有圖號／版次、位置、問題類型、處理人、複核人；阻擋級意見全部複核關閉 |
| 5 | 圖面版本差異比對 | arch-compare | 2 | 比對前已確認單位、座標系統、基準點一致；每筆差異已人工複核並寫入變更摘要 |
| 6 | 構件資料庫描述生成 | arch-catalog | 2 | 每張資料卡都有名稱、類型、尺寸、材質、功能、圖號來源；缺漏欄位標「待確認」，不自行推定 |
| 7 | 圖面編號規則檢核 | arch-numbering | 1 | 依編碼範本檢核後無重號、缺號、格式錯誤；例外項目經人工確認 |
| 8 | 設計說明文件編製 | arch-spec | 6、7 | 圖號、版次、數量與核定圖面一致；缺少依據的內容標「待補」，不得臆測 |
| 9 | 設計資料檢索 | arch-search | 1 | 引用的資料都有版次、來源路徑與核定狀態；優先採用核定版 |
| 10 | 簡報與成果彙整 | arch-present | 3、4、5、8 | 依「結論 → 佐證圖面 → 技術說明 → 進度與待決事項」排列；每頁標資料來源與責任人 |

## 調度規則
- 擷取（1）是所有階段的起點：沒有圖面清單就先做 1。
- 1 完成後，2、3、4、7、9 可以平行；5、6 等 2；8 等 6 與 7；10 最後收斂。
- 一次只推進一個閘門；閘門未過時說明缺什麼並詢問使用者，不硬往下做。
- 執行某階段時載入該技能，照它的指示做，不在總控裡代做細節。
- 使用者改了某處：執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> <階段> --dry-run` 列出受影響階段，經同意後去掉 `--dry-run` 正式標記，再依序重跑。
  常見例：新版圖進來 → 改 extract → classify、compare、catalog、spec、present 都受影響。
- 數量、缺號、逾期、結案率一律用腳本算，不在對話裡心算。
- 進度與閘門統計：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/status_report.py <專案>`。

## 版本
版本號存在 `project.json.version`（v1、v2…）；圖面自己的版次（A、B…）存在 `drawings.csv`。
送審前、交付前、交付後的變更都升版；舊版產出另存不覆蓋，並在 `decisions` 記升版原因。
設計變更寫進 `project.json.changes`（id、date、item、codes、from、to、status），由 arch-compare 提供差異依據。

## 每次回合結束
輸出進度看板：

| 階段 | 狀態 | 下一步 | 待使用者決定 |
|---|---|---|---|

並附 `check_project.py` 最後一行（阻擋 n、重要 n、建議 n）。

## 交接
各階段完成後由該技能把 `project.json.stages.<id>` 設為 `done` 並在 `handoffs` 記一筆；總控只檢查有沒有記、閘門有沒有過。

## 不做的事
- 建築師簽證與法定責任、建照與使照及都審的法規審查、結構計算與技師簽證。遇到時標示「需建築師確認」或「需技師確認」。
- 不直接改寫使用者的原始 DWG／DXF；寫入只寫新檔，改既有檔須使用者同意並回讀驗證。
