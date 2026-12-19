# Gemini Gem 設定步驟

1. Gemini → Gem 管理員 → 新增 Gem。
2. 名稱：建築設計 Agent
3. 指示：貼上 `instructions.md` 全文。
4. 知識：上傳 `knowledge/` 內四個 .txt 檔（技能手冊、共用參考、腳本原始碼、示範案）。
5. 儲存後試用：說「依示範案說明 A1-01 從 A 版到 B 版改了什麼」，應回答 6 筆差異（新增窗 1、刪除隔間線 2、修改 3）。

本平台不能做的事：不能執行腳本（數字要手算並註明）、不能接 MCP、不能讀 DXF 幾何。需要擷取、分類、比對時，請改用 Gemini CLI 版：
`gemini extensions install https://github.com/CSChangtw/Arch_Design_Agent`
