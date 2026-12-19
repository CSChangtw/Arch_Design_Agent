# 建築設計 Agent（Arch_Design_Agent）

給建築師事務所用的多技能 AI 外掛。它把圖面與設計文件的十項工作拆成十個技能：圖面資訊擷取、構件分類、工作拆解、審查意見、版本比對、構件資料卡、圖號檢核、設計說明、資料檢索、簡報彙整。所有技能共用一個以圖號為主鍵的專案資料夾。數量、差異、圖號與進度由 Python 腳本計算，AI 負責判讀、命名、撰寫文字。

- 使用說明書（可安裝離線閱讀）：https://cschangtw.github.io/Arch_Design_Agent/docs/manual/
- 技術報告：https://cschangtw.github.io/Arch_Design_Agent/docs/report/

## 技能

| 技能 | 用途 |
|---|---|
| `arch-orchestrator` | 總控：階段順序、閘門、交接 |
| `arch-extract` | 圖面資訊擷取 |
| `arch-classify` | CAD 構件分類與數量 |
| `arch-tasks` | 設計工作拆解 |
| `arch-review` | 審查意見與圖面註記彙整 |
| `arch-compare` | 圖面版本差異比對 |
| `arch-catalog` | 構件資料庫描述（資料卡） |
| `arch-numbering` | 圖面編號規則檢核 |
| `arch-spec` | 設計說明文件編製 |
| `arch-search` | 設計資料檢索 |
| `arch-present` | 簡報與成果彙整 |

## 安裝

需要 Python 3.9 以上，腳本只用標準函式庫。

**Claude Code**

```
/plugin marketplace add CSChangtw/Arch_Design_Agent
/plugin install arch-design-agent@cschangtw-agents
```

也可以先下載原始碼，再用 `claude --plugin-dir ./Arch_Design_Agent` 載入。

**Codex CLI**

```
codex plugin marketplace add CSChangtw/Arch_Design_Agent
codex plugin add arch-design-agent@cschangtw-agents
```

**Gemini CLI**

```
gemini extensions install https://github.com/CSChangtw/Arch_Design_Agent
```

**網頁版**（Claude.ai、ChatGPT、Gemini）：到 Releases 下載安裝包，或用 `python3 platforms/build_packages.py` 自行產生到 `dist/`。設定步驟見 `platforms/chatgpt/SETUP.md`、`platforms/gemini/SETUP.md`，或使用說明書第 2 章。

## 設計軟體接入（MCP）

`.mcp.json` 預設接兩個 MCP 伺服器，都是只讀：

- `autocad`：`autocad-mcp-pro==1.8.1`。電腦上有 AutoCAD 時接執行中的 AutoCAD，沒有時用 ezdxf 讀 DXF。能執行任意指令的工具已關閉。
- `archicad`：`tapir-archicad-mcp==0.7.3`。需要 Archicad 執行中，並安裝 Tapir 增益集。

兩者都需要先安裝 [uv](https://docs.astral.sh/uv/)。Revit、SketchUp、Rhino 的設定範例在 `shared/mcp-optional.json`。中望、浩辰、BricsCAD 用 DXF 交換。沒有 MCP 時，每個技能都能只靠 DXF 與 CSV 完成。原則與設定細節見 `shared/SOFTWARE_INTEGRATION.md`。

## 示範案例

```
bash examples/run_sample.sh
```

這支腳本產生一棟虛構住宅 A、B 兩版的平面 DXF，跑完十個階段，結果放在 `examples/sample-house/`。業主、地址與所有資料都是虛構的。

測試：`python3 tests/test_scripts.py`（42 項）。

## 不做的事

- 建築師簽證與法定責任
- 建照、使照與都審的法規審查
- 結構計算與技師簽證
- 直接改寫原始 DWG（預設只讀；寫入只寫新檔）

產出的數量、說明書與簡報都是工作草稿，須由建築師與相關技師確認。

## 授權

MIT，見 `LICENSE`。
