#!/usr/bin/env bash
# 從零重建示範案（虛擬案例）並跑完十個階段。用法：bash examples/run_sample.sh
# 每一步印出腳本輸出；預期會失敗的檢查（用來示範閘門擋下）以「|| true」接住。
set -euo pipefail
cd "$(dirname "$0")/.."
P=examples/sample-house
S=scripts
SEED="python3 examples/apply_seed.py $P"
TODAY=2026-06-10
rm -rf "$P"
step() { echo; echo "==== $* ===="; }

step "0 建立專案"
python3 $S/init_project.py $P --name "示範三層 RC 住宅新建工程（虛擬案例）" --client "虛擬業主 王先生"
python3 examples/make_sample_dxf.py $P/00_cad

step "1 圖面資訊擷取（A 版一層平面圖）"
python3 $S/dxf_extract.py $P $P/00_cad/A1-01_A.dxf --drawing A1-01 --title 一層平面圖 --discipline 建築 --revision A --scale 1/100 --date 2026-05-20
$SEED drawings drawings_v1.csv
$SEED update drawings A1-01 status=審查中 layer=A-PLAN
$SEED log extract classify "01_extract/drawings.csv|01_extract/annotations.csv" "構件分類"

step "2 構件分類"
python3 $S/classify_elements.py $P $P/00_cad/A1-01_A.dxf --drawing A1-01
$SEED names
python3 $S/classify_elements.py $P --summary
$SEED log classify catalog "02_classify/elements.csv|02_classify/element_summary.csv" "資料卡"

step "3 設計工作拆解"
$SEED table tasks tasks.csv
$SEED decision "工作清單與負責人經林建築師確認"
$SEED log tasks present "03_tasks/tasks.csv" "簡報時統計進度"

step "4 審查意見彙整（A 版）"
$SEED table comments comments.csv
python3 $S/review_markup.py $P --drawing A1-01
python3 $S/status_report.py $P --today $TODAY || true

step "5 版本差異比對（A → B）"
python3 $S/compare_dxf.py $P $P/00_cad/A1-01_A.dxf $P/00_cad/A1-01_B.dxf --drawing A1-01 --from A --to B
echo "-- 一致性檢查（比對結果尚未複核，應出現「重要」）"
python3 $S/check_project.py $P || true
echo "-- 人工複核比對結果、意見關閉、圖面升 B 版"
python3 - "$P" <<'PY'
import sys; sys.path.insert(0, "scripts")
from common import header_of, read_table, table_path, write_csv
p = sys.argv[1]
rows = read_table(p, "changes")
for r in rows:
    r["verified"] = "是"
write_csv(table_path(p, "changes"), header_of("changes"), rows)
PY
$SEED update comments C-01 status=已關閉 revision=B
$SEED update comments C-04 status=已關閉 revision=B
$SEED update comments C-02 status=已關閉
$SEED update comments C-03 status=已關閉
$SEED update drawings A1-01 revision=B date=2026-06-09 file=A1-01_B.dxf status=核定
python3 $S/dxf_extract.py $P $P/00_cad/A1-01_B.dxf --drawing A1-01
python3 $S/classify_elements.py $P $P/00_cad/A1-01_B.dxf --drawing A1-01
$SEED names
python3 $S/classify_elements.py $P --summary
$SEED change CR-01 "主臥門西移、北側加窗 W3、拆除東側隔間、次臥改書房" "E-A1-01-006|E-A1-01-011"
$SEED log review compare "04_review/comments.csv|04_review/markup_A1-01.dxf" "B 版比對"
$SEED log compare present "05_compare/changes.csv|05_compare/change_summary.md" "簡報列變更"

step "6 構件資料庫描述"
python3 $S/make_cards.py $P
$SEED log catalog spec "06_catalog/element_cards.csv" "說明書材料規格"

step "7 圖面編號規則檢核"
$SEED table rules rules.csv
echo "-- 第一次檢核（A1-03 重號、A1-05 跳號，應擋下）"
python3 $S/check_numbering.py $P || true
$SEED drawings drawings_fix.csv
echo "-- 修正後重新檢核"
python3 $S/check_numbering.py $P
$SEED log numbering spec "07_numbering/numbering_report.csv" "圖面目錄"

step "8 設計說明文件"
$SEED table sources sources.csv   # 設計依據先登錄（arch-search 的資料來源表）
$SEED profile
python3 $S/build_spec.py $P
$SEED log spec present "08_spec/design_spec.md" "簡報技術說明"

step "9 設計資料檢索"
python3 $S/search.py $P 主臥 --log
python3 $S/search.py $P 混凝土 --table cards,sources --log
$SEED log search present "09_search/sources.csv|09_search/search_log.md" ""

step "10 簡報與成果彙整"
python3 $S/status_report.py $P --today $TODAY
python3 $S/deck_outline.py $P --today $TODAY --owner 林建築師
$SEED log present orchestrator "10_present/deck_outline.md" "業主會議"

step "最終一致性檢查"
python3 $S/check_project.py $P
