---
name: arch-spec
description: 建築設計的「設計說明文件編製」階段。當使用者要依核定圖面與設計資料編寫設計說明書、工程概要、設計依據、材料規格、構件表、圖面目錄、施工注意事項、版本摘要，準備送審文件、施工圖說說明、設計成果交付或專案歸檔時使用。圖號、版次、數量與核定圖面一致；缺少依據的內容標「待補」，不得臆測。產出 08_spec/design_spec.md。
---

# arch-spec 設計說明文件編製

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 輸入
`01_extract/drawings.csv`、`02_classify/elements.csv`、`06_catalog/element_cards.csv`、`09_search/sources.csv`（設計依據）、`project.json` 的 profile 與 changes。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 工程概要：向使用者要基地位置、用途、樓層數、構造、面積、設計單位，寫入 `project.json.profile`
   （鍵：site、use、floors、structure、site_area_m2、gfa_m2、architect）。沒給的保持空白。
2. 施工注意事項：寫在 `08_spec/construction_notes.md`。每一條都要引用資料卡、審查意見或設計依據的編碼（例：「資料卡 K-A1-01-003」「依 S-01」）；
   沒有依據的寫「【待補】」。不寫卡上沒有的強度、尺寸、廠牌。
3. 組文件：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/build_spec.py <專案> [--only-approved]`
   圖面目錄、構件數量表、材料規格、版本摘要全部由表格產生；文末附「待補清單」。送審版用 `--only-approved` 只收核定圖。
4. 出稿複核：對照核定圖面清單，確認圖號、版次、數量一致（腳本由同一份表產生，若不一致代表表格本身要修）。
5. 向使用者報告待補清單的項目數與內容，請他提供依據或確認保留待補。
6. 需要 Word 或 PDF 時，用 `08_spec/design_spec.md` 轉檔，不另外手打一份。

## 實務數值
| 章節 | 來源 | 備註 |
|---|---|---|
| 一、工程概要 | project.json.profile | 面積由使用者提供，不由構件推算 |
| 二、設計依據 | sources.csv 類型為法規、規範、核定文件、任務書、標準者 | 未核定者列入待補 |
| 三、圖面目錄 | drawings.csv | 送審版只收「核定」 |
| 四、構件數量表 | elements.csv 合計 | 設計階段統計，非估價數量 |
| 五、材料規格 | element_cards.csv 依材質分組 | 待確認者列入待補 |
| 六、施工注意事項 | construction_notes.md | 每條附依據編碼 |
| 七、版本摘要 | changes.csv、project.json.changes | |

## 產出格式
`08_spec/design_spec.md`：章節固定如上表，最後是「附錄 待補清單」。範例見 `examples/sample-house/08_spec/design_spec.md`。

## 閘門
圖號、版次、數量與核定圖面一致；缺少依據的內容標「待補」，不得臆測。

## 交接
完成後把 `project.json.stages.spec` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-present。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> spec --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不寫法規符合性結論（「本案符合建築技術規則」之類），標示「需建築師確認」。
- 不寫結構安全結論，標示「需技師確認」。
- 不替代建築師簽證的正式設計說明書；本文件是草稿與資料彙整。
