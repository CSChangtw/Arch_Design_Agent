# 建築設計 Agent

技能在 `skills/` 下，每個資料夾一個 `SKILL.md`。完整案子從 `arch-orchestrator` 開始；只改一項時直接用對應技能。
技能檔中的 `${CLAUDE_PLUGIN_ROOT}` 代表本擴充的根目錄（`${extensionPath}`）。

- `arch-extract`：圖面資訊擷取
- `arch-classify`：CAD 構件分類
- `arch-tasks`：設計工作拆解
- `arch-review`：審查意見與圖面註記彙整
- `arch-compare`：圖面版本差異比對
- `arch-catalog`：構件資料庫描述生成
- `arch-numbering`：圖面編號規則檢核
- `arch-spec`：設計說明文件編製
- `arch-search`：設計資料檢索
- `arch-present`：簡報與成果彙整
