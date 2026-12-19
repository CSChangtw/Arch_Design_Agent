#!/usr/bin/env python3
"""由資料表產生簡報大綱。用法：deck_outline.py <專案> [--today 2026-05-20] [--owner 簡報負責人]

順序固定：結論 → 佐證圖面 → 技術說明 → 進度與待決事項。每頁列出資料來源檔與責任人。
結論與方案亮點的文字由 arch-present 技能依 decisions 撰寫；腳本只放數字與清單，缺的寫【待補】。
"""
import argparse, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import is_done, load_project, md_table, num, parse_date, read_table, today

W = "【待補】"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--today")
    ap.add_argument("--owner", default="")
    a = ap.parse_args()
    data = load_project(a.project)
    day = today(a.today)
    owner = a.owner or W
    drawings = read_table(a.project, "drawings")
    tasks = read_table(a.project, "tasks")
    comments = read_table(a.project, "comments")
    changes = read_table(a.project, "changes")
    elements = read_table(a.project, "elements")

    done = sum(is_done(t.get("status")) for t in tasks)
    overdue = [t for t in tasks if parse_date(t.get("due")) and parse_date(t["due"]) < day and not is_done(t.get("status"))]
    closed = sum(is_done(c.get("status")) for c in comments)
    open_block = [c for c in comments if c.get("level") == "阻擋" and not is_done(c.get("status"))]
    pending_ch = [c for c in changes if c.get("verified") != "是"]
    approved = [d for d in drawings if d.get("status") == "核定"]
    decisions = [d for d in data.get("decisions", []) if d.get("type") != "stale"]
    open_dec = [d for d in data.get("decisions", []) if d.get("status") == "待決"]

    cat = collections.Counter()
    for e in elements:
        q = num(e.get("qty"))
        if q is not None:
            cat[(e.get("category"), e.get("unit"))] += q

    pct = lambda x, n: f"{x / n:.0%}" if n else "—"
    pages = [
        ("結論", [f"本期結論：{W}（依 project.json 的 decisions 撰寫）",
                 f"已記錄決策 {len(decisions)} 項；待決 {len(open_dec)} 項"], "project.json"),
        ("方案亮點", [f"{W}（只能引用已核定圖面與資料表，不自行發明設計）"], "08_spec/design_spec.md"),
        ("佐證圖面", [f"核定圖面 {len(approved)} 張／全部 {len(drawings)} 張"] +
         [f"{d['code']} {d.get('title', '')}（版次 {d.get('revision', '')}）" for d in approved[:8]],
         "01_extract/drawings.csv"),
        ("技術說明：構件數量", [f"{c} {round(q, 2):g} {u}" for (c, u), q in cat.items()] or [W],
         "02_classify/element_summary.csv"),
        ("技術說明：版本變更", [f"變更 {len(changes)} 筆，待複核 {len(pending_ch)} 筆"], "05_compare/change_summary.md"),
        ("進度", [f"工作 {len(tasks)} 項，完成 {done} 項（{pct(done, len(tasks))}），逾期 {len(overdue)} 項"] +
         [f"逾期：{t['code']} {t.get('item', '')}（{t.get('owner', '')}，{t.get('due', '')}）" for t in overdue[:6]],
         "03_tasks/task_status.md"),
        ("待決事項", [f"審查意見結案率 {pct(closed, len(comments))}；阻擋級未關閉 {len(open_block)} 則"] +
         [f"{c['code']} {c.get('text', '')[:24]}（{c.get('assignee', '')}）" for c in open_block[:6]] +
         [f"待決：{d.get('item') or d.get('content', '')}" for d in open_dec[:6]],
         "04_review/review_status.md"),
    ]
    md = [f"# {data.get('name', '')} 簡報大綱（{day.isoformat()}）", "",
          "順序：結論 → 佐證圖面 → 技術說明 → 進度與待決事項。每頁的數字來自右欄資料來源，改表後重跑本腳本。", ""]
    for i, (title, bullets, src) in enumerate(pages, 1):
        md += [f"## {i}. {title}", ""] + [f"- {b}" for b in bullets] + ["", f"資料來源：`{src}`｜責任人：{owner}", ""]
    md += ["## 總表", "", md_table(["頁", "標題", "資料來源"], [(i, t, s) for i, (t, _, s) in enumerate(pages, 1)])]
    out = os.path.join(a.project, "10_present", "deck_outline.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print(f"已產生 {out}：{len(pages)} 頁；待補 {sum(W in b for _, bs, _ in pages for b in bs) + (owner == W)} 處")


if __name__ == "__main__":
    main()
