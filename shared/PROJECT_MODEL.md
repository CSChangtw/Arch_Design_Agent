# 統一專案模型

全案只有一份資料。每個實體只在一張表定義一次，其他表以 `code` 引用，不複製內容。
圖面、報告、預算都由這些表產生；表格與產出不一致時，以表格為準。

## 資料夾
- `project.json`：名稱、版本、各階段狀態（todo／doing／done／stale）、decisions、changes、handoffs
- `01_extract/`：圖面資訊擷取（arch-extract）
- `02_classify/`：CAD 構件分類（arch-classify）
- `03_tasks/`：設計工作拆解（arch-tasks）
- `04_review/`：審查意見與圖面註記彙整（arch-review）
- `05_compare/`：圖面版本差異比對（arch-compare）
- `06_catalog/`：構件資料庫描述生成（arch-catalog）
- `07_numbering/`：圖面編號規則檢核（arch-numbering）
- `08_spec/`：設計說明文件編製（arch-spec）
- `09_search/`：設計資料檢索（arch-search）
- `10_present/`：簡報與成果彙整（arch-present）

## 資料表

| 路徑 | 鍵 | 編碼前綴 | 表頭 |
|---|---|---|---|
| `01_extract/drawings.csv` | drawings | — | `code,title,discipline,revision,scale,layer,date,file,status` |
| `01_extract/annotations.csv` | annotations | N- | `code,drawing_id,type,value,unit,location,confidence` |
| `02_classify/elements.csv` | elements | E- | `code,drawing_id,category,discipline,name,material,size,qty,unit,layer` |
| `03_tasks/tasks.csv` | tasks | T- | `code,item,discipline,owner,due,priority,deliverable,acceptance,drawing_id,status` |
| `04_review/comments.csv` | comments | C- | `code,text,drawing_id,revision,location,issue_type,level,assignee,reviewer,status` |
| `05_compare/changes.csv` | changes | V- | `code,drawing_id,from_rev,to_rev,change_type,element_id,location,impact,verified` |
| `06_catalog/element_cards.csv` | cards | K- | `code,element_id,name,type,size,material,function,drawing_id,pending` |
| `07_numbering/numbering_rules.csv` | rules | P- | `code,discipline,pattern,example,notes` |
| `09_search/sources.csv` | sources | S- | `code,title,type,path,revision,date,approved,access` |

CSV 一律 UTF-8 含 BOM（Excel 直接開不亂碼）。多值欄位用 `|` 分隔。

## 引用規則（check_project.py 會檢查）
- `annotations.drawing_id` → `drawings.code`（阻擋）
- `elements.drawing_id` → `drawings.code`（阻擋）
- `comments.drawing_id` → `drawings.code`（阻擋）
- `changes.drawing_id` → `drawings.code`（阻擋）
- `changes.element_id` → `elements.code`（重要）
- `cards.element_id` → `elements.code`（阻擋）
- `cards.drawing_id` → `drawings.code`（重要）
- `tasks.drawing_id` → `drawings.code`（建議）

## 依賴（mark_stale.py 依此找下游）
- extract ← —
- classify ← extract
- tasks ← extract
- review ← extract
- compare ← classify
- catalog ← classify
- numbering ← extract
- spec ← catalog, numbering
- search ← extract
- present ← tasks, review, compare, spec

## 交接紀錄
`handoffs` 每筆：`{"date","from","to","files","todo"}`。
## 變更紀錄
`changes` 每筆：`{"id","date","item","codes","from","to","cost_delta","status"}`。
