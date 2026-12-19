---
name: arch-review
description: 建築設計的「審查意見與圖面註記彙整」階段。當使用者貼上或上傳審查意見、會議紀錄、紅線圖、圖面註記，要彙整成可追蹤的修正清單（圖號、版次、位置、問題類型、處理人、複核人、狀態），做設計圖審查、施工圖檢討、跨專業協調、缺失改善與複核，或要在 CAD 圖上標出雲形修正標註時使用。產出 04_review/comments.csv、review_status.md 與 markup_<圖號>.dxf。
---

# arch-review 審查意見與圖面註記彙整

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。
> 會寫出 DXF 或用 CAD 軟體時，先讀 `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md`。

## 輸入
審查意見原文（文字、會議紀錄、紅線圖照片或 PDF）、`01_extract/drawings.csv`。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 逐則拆開：一則意見只講一件事；原文照錄在 text，不改寫意思。
2. 對應圖號與版次：圖號必須在圖面清單內，找不到就問使用者，不自行猜。
3. 標位置：能對到座標的寫「x,y」（mm，取自 annotations.csv 的 location 或 CAD 量測）；對不到的寫軸線或文字描述（「C 軸大梁下方」）。
4. 分類與分級：問題類型與等級依 `${CLAUDE_PLUGIN_ROOT}/shared/PRACTICE_TW.md` 第 6 節；分級有疑義時問使用者。
5. 指派處理人與複核人（兩者不同人），狀態從「待處理」開始。
6. 畫雲形標註（選用）：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/review_markup.py <專案> --drawing <圖號>`
   只寫新檔 `04_review/markup_<圖號>.dxf`，在 CAD 以基準點 0,0 插入或外部參考疊圖，不改原圖。
7. 追蹤：處理人回填後狀態改「待複核」，複核人確認後改「已關閉」並更新 revision 為修正後版次。
8. 統計：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/status_report.py <專案>`，看 `04_review/review_status.md`；阻擋級全部關閉才算過閘門。
9. 執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`。

## 實務數值
| 項目 | 建議 | 備註 |
|---|---|---|
| 等級 | 阻擋：不改不能出圖；重要：出圖前要改；建議：可下版再改 | |
| 狀態 | 待處理 → 處理中 → 待複核 → 已關閉 | |
| 雲形大小 | 出圖約 15 mm（1/100 圖上 1500） | `--size` 調整 |
| 標註圖層 | REVIEW-CLOUD（紅）、REVIEW-TEXT（紅）、REVIEW-CLOSED（灰） | 與設計圖層分開，方便關閉 |

## 產出格式
- `04_review/comments.csv`：`code,text,drawing_id,revision,location,issue_type,level,assignee,reviewer,status`
  例：`C-01,主臥門與衣櫃衝突，門移至西側,A1-01,A,"4450,4000",門窗位置,阻擋,黃繪圖員,林建築師,處理中`
- `04_review/review_status.md`：腳本產生（欄位缺漏、未關閉、結案率）。
- `04_review/markup_<圖號>.dxf`：雲形標註疊圖。

## 閘門
每則意見都有圖號／版次、位置、問題類型、處理人、複核人；阻擋級意見全部複核關閉。

## 交接
完成後把 `project.json.stages.review` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-present。
修正後產生新版圖時交給 arch-compare 比對，確認意見真的有改到。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> review --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不自行判定意見是否成立或關閉；關閉由複核人確認。
- 法規類意見（容積、防火、無障礙）只登錄與追蹤，判定標示「需建築師確認」。
- 不在原始圖檔上畫標註。
