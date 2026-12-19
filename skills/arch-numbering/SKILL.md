---
name: arch-numbering
description: 建築設計的「圖面編號規則檢核」階段。當使用者要依事務所或專案的圖面編碼規則檢查圖號、圖名、版次、比例、日期、圖層與命名，找出重號、缺號、跳號、格式不一致、版次異常，做出圖前檢核、送審前圖說歸檔、版本管理，或要建立圖面編碼範本時使用。產出 07_numbering/numbering_rules.csv 與 numbering_report.csv（異常清單）。
---

# arch-numbering 圖面編號規則檢核

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 輸入
`01_extract/drawings.csv`、事務所的編碼規則（文字、範本或既有圖面清單）。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 建立規則表 `07_numbering/numbering_rules.csv`：每個專業一列以上，pattern 用正規式整串比對，example 放一個合格圖號。
   使用者沒有規則時，提出 `${CLAUDE_PLUGIN_ROOT}/shared/PRACTICE_TW.md` 第 1 節的慣例請他確認，確認後才寫入並記 `decisions`。
2. 例外：舊案沿用、業主指定等不符規則的圖號，加一列 discipline 填「例外」、pattern 填圖號、notes 寫確認人與原因。例外須經使用者確認。
3. 檢核：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_numbering.py <專案>`
   - 阻擋：圖號空白、重號、不符規則、專業沒有規則。
   - 重要：缺號（同前綴流水號跳號）、圖名或版次空白、版次格式、日期不合法、比例格式、同專業圖名重複。
   - 建議：例外圖號。
4. 輸出異常清單給使用者，逐項確認修正方式（改圖號、補圖、列為例外），改 `drawings.csv` 後重跑到阻擋 0。
   改圖號會影響引用它的表（標註、構件、意見、比對），先跑 `check_project.py` 看哪些引用要一起改。
5. 執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`。

## 實務數值
| 項目 | 建議格式 | 例 |
|---|---|---|
| 建築 | `A[0-9]-[0-9]{2}` | A1-01 |
| 結構 | `S[0-9]-[0-9]{2}` | S1-01 |
| 機電 | `(E|P|M|F)[0-9]-[0-9]{2}` | E1-01、P1-01 |
| 裝修 | `I[0-9]-[0-9]{2}` | I1-01 |
| 版次 | A、B…或 0、1…（同案不混用） | |
| 比例 | 1/100、1:50、NTS | |
| 日期 | 2026-05-20 或 2026/05/20（同案統一） | |

## 產出格式
- `07_numbering/numbering_rules.csv`：`code,discipline,pattern,example,notes`
  例：`P-01,建築,A[0-9]-[0-9]{2},A1-01,A＋圖類－流水號兩位`
- `07_numbering/numbering_report.csv`：`drawing_id,level,issue`
  例：`A1-03,阻擋,重號（第 4、5 列）`

## 閘門
依編碼範本檢核後無重號、缺號、格式錯誤；例外項目經人工確認。

## 交接
完成後把 `project.json.stages.numbering` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-spec。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> numbering --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不自行改圖號；改法由使用者決定。
- 不改 CAD 圖框內的文字；圖框修改由繪圖人員在 CAD 完成後重新擷取。
