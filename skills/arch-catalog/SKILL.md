---
name: arch-catalog
description: 建築設計的「構件資料庫描述生成」階段。當使用者要把 CAD 構件轉成可搜尋、可管理的結構化描述，建立構件資料卡或構件資料庫（名稱、類型、尺寸、材質、功能、圖號來源），整理族群、寫規格與施工要點描述、做材料選用參考，或為跨專案知識累積建檔時使用。缺漏資訊一律標「待確認」，不自行推定。產出 06_catalog/element_cards.csv。
---

# arch-catalog 構件資料庫描述生成

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 輸入
`02_classify/elements.csv`；有的話加上規格書、門窗表、結構計算書。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 產生草稿：`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/make_cards.py <專案> [--only E-xxx,E-yyy]`
   每個還沒有卡的構件一張；已有的卡不覆蓋。名稱、尺寸、材質、圖號照構件表；功能用類別的通用說明；空白欄位填「待確認」並寫進 pending。
2. 補資料：只從使用者提供的文件或圖面標註補（門窗表、結構平面、規格書），補上時同時移除 pending 中對應的項目。
   每補一欄，在對話中說出依據（文件名稱與頁次或圖號）。
3. 一致性：資料卡的尺寸、材質、圖號要和構件表相同；不同時以構件表為準，先改構件表（交給 arch-classify）再重產卡。`check_project.py` 會抓不一致。
4. 描述文字（選用）：需要給人看的段落時，只用卡上已有的欄位組句，例：「RC 柱 C1，600×600，鋼筋混凝土 fc'=280 kgf/cm²，承載與傳遞結構載重，見 A1-01。」不加卡上沒有的規格。
5. 執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>`；pending 會列為建議，交付前向使用者說明還有幾張待確認。

## 實務數值
| 欄位 | 寫法 | 例 |
|---|---|---|
| 名稱 | 構件類型＋編號 | RC 柱 C1、房門 D2、窗 W1 |
| 類型 | 類別／專業 | 柱梁／結構 |
| 尺寸 | 寬×深（或寬×高），單位 mm | 600×600、900×2100 |
| 材質 | 材料＋強度或等級 | 鋼筋混凝土 fc'=280 kgf/cm²、SD420W；鋁框 5 mm 強化玻璃 |
| 功能 | 類別通用說明，需要時加用途 | 承載與傳遞結構載重 |

常用尺寸與材料等級見 `${CLAUDE_PLUGIN_ROOT}/shared/PRACTICE_TW.md` 第 4 節，**只能拿來提醒使用者檢查，不能拿來填空白欄位**。

## 產出格式
`06_catalog/element_cards.csv`：`code,element_id,name,type,size,material,function,drawing_id,pending`
例：`K-A1-01-004,E-A1-01-004,RC 大梁 G1,柱梁／結構,待確認,鋼筋混凝土 fc'=280 kgf/cm²、SD420W,承載與傳遞結構載重,A1-01,尺寸`

## 閘門
每張構件資料卡都有名稱、類型、尺寸、材質、功能、圖號來源；缺漏欄位標「待確認」，不自行推定。

## 交接
完成後把 `project.json.stages.catalog` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給 arch-spec。
修改本階段已完成的資料時，先執行 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/mark_stale.py <專案> catalog --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不推定尺寸、強度、廠牌、型號；不從經驗值補空白。
- 不做結構計算或材料性能驗證，標示「需技師確認」。
