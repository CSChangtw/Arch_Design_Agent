#!/usr/bin/env python3
"""設計資料檢索。用法：
  search.py <專案> 關鍵字 [關鍵字…] [--table drawings,elements…] [--drawing A1-01] [--rev B] [--approved-only] [--log]

- 在所有資料表（含 09_search/sources.csv）與各階段的 .md 檔中找同時包含全部關鍵字的列（不分大小寫）。
- sources.csv 依 approved=是 優先、日期新者優先；其他表依表順序。
- 每筆結果附：來源檔、編碼、版次、核定狀態，方便引用時註明。
- --log 會把這次查詢與結果數附加到 09_search/search_log.md。
"""
import argparse, datetime, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TABLES, load_project, md_table, parse_date, read_table, table_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("keywords", nargs="+")
    ap.add_argument("--table", default="")
    ap.add_argument("--drawing", default="")
    ap.add_argument("--rev", default="")
    ap.add_argument("--approved-only", action="store_true")
    ap.add_argument("--log", action="store_true")
    ap.add_argument("--limit", type=int, default=50)
    a = ap.parse_args()
    load_project(a.project)
    kws = [k.lower() for k in a.keywords if k.strip()]
    if not kws:
        sys.exit("請給至少一個關鍵字")
    keys = [k.strip() for k in a.table.split(",") if k.strip()] or list(TABLES)
    unknown = [k for k in keys if k not in TABLES]
    if unknown:
        sys.exit("沒有這些資料表：" + "、".join(unknown) + "。可用：" + "、".join(TABLES))
    hits = []
    for k in keys:
        for r in read_table(a.project, k):
            blob = " ".join(r.values()).lower()
            if not all(w in blob for w in kws):
                continue
            dwg = r.get("drawing_id") or (r.get("code") if k == "drawings" else "")
            if a.drawing and dwg != a.drawing:
                continue
            rev = r.get("revision") or r.get("to_rev") or ""
            if a.rev and rev != a.rev:
                continue
            approved = r.get("approved", "")
            if a.approved_only and k == "sources" and approved != "是":
                continue
            d = parse_date(r.get("date"))
            rank = (0 if k == "sources" and approved == "是" else 1, -(d.toordinal() if d else 0))
            text = r.get("title") or r.get("item") or r.get("text") or r.get("name") or r.get("value") or r.get("impact") or ""
            hits.append((rank, TABLES[k]["path"], r.get("code", ""), dwg, rev, approved or "—", text[:40]))
    if not a.table and not a.drawing and not a.rev:
        for p in sorted(glob.glob(os.path.join(a.project, "*", "*.md"))):
            with open(p, encoding="utf-8", errors="replace") as f:
                for n, line in enumerate(f, 1):
                    if all(w in line.lower() for w in kws):
                        hits.append(((2, 0), os.path.relpath(p, a.project) + f":{n}", "", "", "", "—", line.strip()[:40]))
    hits.sort(key=lambda h: h[0])
    rows = [h[1:] for h in hits[:a.limit]]
    print(f"「{' '.join(a.keywords)}」：{len(hits)} 筆" + (f"（只列前 {a.limit}）" if len(hits) > a.limit else ""))
    for r in rows:
        print("  " + "｜".join(x or "—" for x in r))
    if a.log:
        p = os.path.join(os.path.dirname(table_path(a.project, "sources")), "search_log.md")
        new = not os.path.exists(p)
        with open(p, "a", encoding="utf-8") as f:
            if new:
                f.write("# 檢索紀錄\n")
            f.write(f"\n## {datetime.datetime.now():%Y-%m-%d %H:%M}　{' '.join(a.keywords)}\n\n"
                    + (md_table(["來源", "編碼", "圖號", "版次", "核定", "內容"], rows) if rows else "無結果。") + "\n")


if __name__ == "__main__":
    main()
