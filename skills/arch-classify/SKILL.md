---
name: arch-classify
description: 建築設計的「CAD 構件分類」階段。當使用者要把圖面中的構件依類型分類（牆體、門窗、柱梁、樓板、樓梯、其他）並區分結構、建築、機電、裝修，統計數量（牆長、門窗樘數、柱支數、樓板面積），整理圖層、產生構件清單，或為 BIM 建模、數量統計做資料準備時使用。產出 02_classify/elements.csv 與 element_summary.csv。數量一律由腳本計算。
---

# arch-classify CAD 構件分類

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。
> 會用 CAD 軟體讀圖時，先讀 `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md`。

## 輸入
`01_extract/drawings.csv`（圖號要在清單內）、該圖的 DXF；或經 MCP 讀到的圖元清單。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 先看 `01_extract/layers_<圖號>.csv` 有沒有「未對應」的構件圖層；有就和使用者確認後補進 `${CLAUDE_PLUGIN_ROOT}/shared/layer_map.csv`。
2. 產生構件列：
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/classify_elements.py <專案> <檔.dxf> --drawing <圖號> [--wall single|double]`
   - 牆畫成雙線（預設）時以線長 ÷ 2 估中心線長；單線牆用 `--wall single`。
   - 圖面單位不是 mm 時腳本會停下，請使用者先改單位。
3. 補名稱與材質：腳本產生的名稱是「DXF:圖層 尺寸」。依圖面標註與使用者說明改成構件名稱（例：「RC 柱 C1」「房門 D2」），材質填圖上或規格書寫的；看不出來的留空，交給 arch-catalog 標「待確認」。重跑時同一構件沿用舊編碼、保留人工改過的名稱與材質。
4. 腳本對不到的構件（例：畫在 0 圖層的門）人工新增，編碼用 `E-<圖號>-M01` 起，不要用三位數流水號。
5. 重算統計：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/classify_elements.py <專案> --summary`。
6. 抽核：挑一種構件用 CAD 量一次（例：外牆周長、柱數），與統計比對，差距超過 5% 要找原因（圖層混用、重複圖元、雙線判斷錯）。
7. 執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`，類別或專業不在清單內會被擋下。

## 實務數值
| 類別 | 計算方式 | 單位 |
|---|---|---|
| 牆體 | 線長合計；雙線牆 ÷ 2 | m |
| 門窗 | 每個圖塊或封閉外框 1 樘，尺寸取外框長×寬（10 mm 進位） | 樘 |
| 柱 | 每個封閉外框 1 支，尺寸取外框 | 支 |
| 梁 | 線長合計（梁中心線或梁邊線，依事務所畫法說明） | m |
| 樓板 | 封閉外框面積合計 | m² |
| 樓梯 | 每個封閉外框或圖塊 1 座 | 座 |
| 其他 | 圖塊或封閉外框個數 | 個 |

常用構件尺寸見 `${CLAUDE_PLUGIN_ROOT}/shared/PRACTICE_TW.md` 第 4 節；統計結果明顯偏離時（例：柱 4300×600）多半是圖層混用，回頭檢查圖面。

## 產出格式
- `02_classify/elements.csv`：`code,drawing_id,category,discipline,name,material,size,qty,unit,layer`
  例：`E-A1-01-003,A1-01,柱梁,結構,RC 柱 C1,鋼筋混凝土 fc'=280 kgf/cm²、SD420W,600×600,9,支,S-COLS`
- `02_classify/element_summary.csv`：`category,discipline,unit,qty`（腳本產生，不手改）。

## 閘門
每個構件有類別（牆體、門窗、柱梁、樓板、樓梯、其他）與專業（結構、建築、機電、裝修）；數量統計由腳本產生。

## 交接
完成後把 `project.json.stages.classify` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-compare、arch-catalog。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> classify --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不在對話裡心算數量；不把圖層名稱當構件名稱交付。
- 對不到圖層的物件不自行指派類別。
- 數量是設計階段統計，不是工程估價或結構數量計算；用於發包前需估價人員複核。
