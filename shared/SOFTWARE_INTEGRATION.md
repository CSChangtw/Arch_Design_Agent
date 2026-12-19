# 設計軟體接入（MCP 與交換檔）

會讀寫 CAD／BIM 軟體的技能，開工前先讀本檔。調查日期：2026-12；版本、授權、訂閱常變，接入前再查一次各專案頁面。

## 1. 台灣建築師事務所常用軟體與 MCP 現況

| 軟體 | 常見用途 | MCP 現況（2026-12 查） | 本外掛的用法 | 不靠 MCP 的交換檔 |
|---|---|---|---|---|
| AutoCAD／AutoCAD LT | 平立剖、詳圖、送審與施工圖（多數事務所主力） | 原廠：Autodesk 的 AutoCAD and Civil 3D MCP server 為技術預覽，搭配 Autodesk Assistant 使用，外部 AI 客戶端能否連線未查證。社群：`autocad-mcp-pro` 1.8.1（MIT，PyPI 2026-12-11），COM 引擎接執行中的 AutoCAD（Windows），ezdxf 引擎不需 AutoCAD 即可讀寫 DXF；有 `READ_ONLY`、`TOOL_DENYLIST`、`ALLOWED_PATHS` | **預設接入**，只讀。extract、classify、compare 讀圖；review 的雲形標註寫成新 DXF | DXF（R12／2000 以上皆可） |
| 中望 ZWCAD、浩辰 GstarCAD、BricsCAD | AutoCAD 的低成本相容替代 | 未查到原廠 MCP。autocad-mcp-pro 可設 `CAD_PROGID` 指向其他 COM ProgID，相容性未實測 | 用 DXF 交換 | DXF |
| Archicad | 建築設計、BIM 模型、出圖 | 社群：`tapir-archicad-mcp` 0.7.3（MIT，PyPI 2026-12-08，需 Tapir 增益集，Archicad 25–29）；另有 `archicad-mcp` 0.2.3（含 `execute_script` 可執行 Python） | **預設接入**，只讀查詢元素與屬性；寫入須使用者同意 | IFC、DWG／DXF 匯出、元素清單 CSV |
| Revit | 大型案、公共工程 BIM | 原廠：Autodesk Revit Public MCP Server（Revit 2027 增益集，技術預覽，含寫入工具）。社群多個（pyRevit 或 C# 增益集） | 選用：依官方說明安裝增益集後加入 `.mcp.json`；只讀 | IFC、明細表 CSV、DWG 匯出 |
| SketchUp | 量體、提案、效果圖前置 | 社群：`sketchup-mcp2` 0.5.0（MIT，需 Ruby 擴充；`eval_ruby` 可執行任意 Ruby，預設開啟，應關閉；需 token） | 選用；只讀模型資訊與截圖 | DAE、DWG 匯出 |
| Rhino | 曲面、參數化設計 | 社群：`rhinomcp` 0.5.2（MIT，需 Rhino 外掛） | 選用 | 3DM、DXF、IFC |
| Excel／Google 試算表 | 圖面清單、工作與意見追蹤 | 本外掛的 CSV 直接開（UTF-8 含 BOM） | 全部技能 | CSV |

結論：AutoCAD 走 `autocad-mcp-pro`（只讀＋ezdxf，即使沒裝 AutoCAD 也能讀 DXF），Archicad 走 `tapir-archicad-mcp`；
Revit、SketchUp、Rhino 設定範例放在 `shared/mcp-optional.json`，需要時再加。

## 2. 十條原則

1. **統一模型是唯一資料來源**：軟體是讀取端或輸出端。在 CAD 裡改的東西要回寫成表格才算數：讀出 → 差異表（編碼、原值、新值）→ 使用者確認 → 改表。
2. **先有交換檔，再談 MCP**：每個技能都能只靠 DXF／IFC／CSV 完成。MCP 不通、版本不符、在網頁版時照樣交付。
3. **編碼貫穿所有軟體**：圖號寫在圖框、構件編碼寫在圖塊名稱或屬性。讀別人的圖時找不到對應的物件列為「未對應」，不自行指派。
4. **單位、基準點一致**：一律 mm；比對前確認 `$INSUNITS` 與基準點。匯入後先量一段已知尺寸（例：軸線距離）核對。
5. **讀寫分級，預設只讀**：讀取預設允許；寫入只寫新檔（例：`markup_<圖號>.dxf`）；改既有檔須使用者明確同意並先備份。業主、結構技師、機電顧問提供的原始檔只讀不改。
6. **官方優先，固定版本**：有原廠 MCP 優先；社群伺服器接入前查授權、維護、能否執行任意程式、資料是否上傳。`.mcp.json` 固定版本號（`autocad-mcp-pro==1.8.1`），升級前在示範案跑過。
7. **最小權限**：只開需要的工具；`ALLOWED_PATHS` 限在專案資料夾；`system_run_command`、`system_run_lisp`、`execute_script`、`eval_ruby` 這類能執行任意指令的工具預設關閉，要用時先說明要執行什麼。
8. **寫入後回讀驗證**：寫出 DXF 後重新讀取，核對圖元數與圖層；差異回報使用者。工具沒回應或出錯照實說，不假裝完成。
9. **授權與成本事先講**：Revit、Archicad、AutoCAD 需要的版本與訂閱，開始前告訴使用者並記在 `project.json.decisions`。
10. **依平台選擇接入方式**：Claude Code、Codex、Gemini CLI 可接本機 MCP；ChatGPT、Gemini 網頁版只能用交換檔。

## 3. 設定

`.mcp.json`（Claude Code、Codex 共用）與 `gemini-extension.json` 的 `mcpServers` 內容一致：

- `autocad`：`uvx --from autocad-mcp-pro==1.8.1 autocad-mcp`，環境變數 `AUTOCAD_MCP_BACKEND=auto`（有 AutoCAD 時接 COM，沒有時用 ezdxf）、
  `READ_ONLY=true`、`TOOL_DENYLIST=system_run_command,system_run_lisp`、`DISCOVERY_MODE=search`。
  要讓 MCP 寫新檔時，使用者同意後把 `READ_ONLY` 改成 `false` 並設 `ALLOWED_PATHS` 為專案資料夾。
- `archicad`：`uvx --from tapir-archicad-mcp==0.7.3 archicad-server`，需 Archicad 執行中並裝 Tapir 增益集。

需要先安裝 uv（https://docs.astral.sh/uv/）。測試：在 Claude Code 輸入 `/mcp`，看到 `autocad`、`archicad` 為 connected，
再說「用 autocad MCP 開啟 examples/sample-house/00_cad/A1-01_B.dxf，列出圖層與圖元數」。

## 4. 技能中的使用規則

- 第一次用某個 MCP 工具前，先用 `search_tools`／`describe_tool` 或該伺服器的說明查參數。
- MCP 讀到的資料一律轉成本外掛的表格（drawings、annotations、elements），再跑 `check_project.py`。
- MCP 伺服器沒回應：改請使用者另存 DXF，用 `dxf_extract.py`、`classify_elements.py`、`compare_dxf.py` 處理，並明說改走交換檔。
- DWG 檔：有 AutoCAD（COM 引擎）時可由 MCP 直接讀；沒有時請使用者在 CAD 中 SAVEAS 成 DXF，或用 ODA File Converter 轉檔。
