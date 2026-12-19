---
name: arch-extract
description: 建築設計的「圖面資訊擷取」階段。當使用者上傳或指定 DWG、DXF、PDF 圖紙，要辨識圖面內容、擷取尺寸、標註、空間名稱、軸線、圖框資訊，建立或更新圖面清單（圖號、圖名、版次、比例、日期），或說「讀這張平面圖」「這套圖有哪些圖」「把圖上的尺寸抓出來」時使用。產出 01_extract/drawings.csv、annotations.csv 與圖層統計。可經 AutoCAD／Archicad MCP 讀圖，也可只靠 DXF。
---

# arch-extract 圖面資訊擷取

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。
> 會用 CAD 軟體讀圖時，先讀 `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md`。

## 輸入
- 使用者提供的圖紙：DXF（最好）、DWG、PDF 或圖片。
- 專案資料夾（沒有時交給 arch-orchestrator 建立）。
缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 確認檔案類型，選路徑：
   - **DXF**：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dxf_extract.py <專案> <檔.dxf> --drawing <圖號> --title <圖名> --discipline <專業> --revision <版次> --scale <比例> --date <日期>`
     圖號、圖名等可從圖框文字讀出；腳本把圖框文字列為「標註」，先看輸出再補參數。
   - **DWG**：有 AutoCAD MCP（COM 引擎，需 Windows＋AutoCAD）時用 MCP 讀；否則請使用者在 CAD 中 SAVEAS 成 DXF（AutoCAD、中望、浩辰都可），或用 ODA File Converter 轉檔，再走 DXF 路徑。
   - **PDF 或圖片**：只能目視判讀。逐項讀出尺寸、室名、圖框，寫入表格時 `confidence` 填「低」，並請使用者抽核。
   - **Archicad 模型**：經 archicad MCP 查圖冊（Layout Book）與元素，轉成圖面清單。
2. 看腳本輸出：
   - 「單位未指定」→ 問使用者圖面單位，確認是 mm 才往下做。
   - 「未對應圖層」→ 列給使用者看；是構件圖層的話照格式加到 `${CLAUDE_PLUGIN_ROOT}/shared/layer_map.csv`（pattern、category、discipline）。
   - 「圖面清單還缺」→ 向使用者要圖名、版次或比例，填回 drawings.csv。
3. 抽核：挑一個已知尺寸（例如軸線距離、總寬）與圖面標註比對；不一致就停下來回報。
4. 一整套圖：每張圖跑一次；只有清單、沒有檔案的圖（例：剖面、詳圖）直接在 drawings.csv 加列，`file` 填原始檔名。
5. 完成後執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`，阻擋清到 0。

## 實務數值
- 圖號、比例、字高、圖層慣例見 `${CLAUDE_PLUGIN_ROOT}/shared/PRACTICE_TW.md` 第 1–3 節。
- 擷取類型：`尺寸`（DIMENSION 圖元或尺寸圖層上的數字）、`空間名稱`（室名圖層，或以室、廳、房、間、台、梯、廊、所等結尾的短詞）、`軸線編號`（GRID、AXIS、軸圖層）、`標註`（其他文字）。
- 信心：DIMENSION 的量測值為「高」；文字依圖層與字詞判斷為「中」；目視判讀為「低」。
- 模型空間字高 ÷ 比例分母 ≈ 出圖字高；1/100 圖上字高 250 對應出圖 2.5 mm，可用來判斷比例是否填對（經驗值）。

## 產出格式
- `01_extract/drawings.csv`：`code,title,discipline,revision,scale,layer,date,file,status`
  例：`A1-01,一層平面圖,建築,A,1/100,A-PLAN,2026-05-20,A1-01_A.dxf,審查中`
  status 用：擷取中、審查中、核定、作廢。
- `01_extract/annotations.csv`：`code,drawing_id,type,value,unit,location,confidence`
  例：`N-A1-01-012,A1-01,尺寸,12000,mm,"6000,9280｜A-ANNO-DIMS",高`
  location 寫「x,y｜圖層」，審查意見與版本比對會用到座標。
- `01_extract/layers_<圖號>.csv`：圖層、圖元數、對應類別。

## 閘門
圖面清單每張圖都有圖號、圖名、版次、比例；尺寸、標註、空間名稱都對應到圖號，無法辨識者標「待確認」。

## 交接
完成後把 `project.json.stages.extract` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-classify、arch-tasks、arch-review、arch-numbering、arch-search。
修改本階段已完成的資料時（例：新版圖進來），先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> extract --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不改其他階段的資料表；不改使用者的原始圖檔。
- PDF 目視判讀的數字不當成量測值；要算數量請使用者提供 DXF。
- 圖面合不合法規不在本技能範圍，標示「需建築師確認」。
