#!/usr/bin/env python3
"""上游修改後，把受影響的下游階段標為 stale。
用法：mark_stale.py <專案> <被修改的階段> [--reason 說明] [--dry-run]"""
import argparse, datetime, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import STAGES, downstream, load_project, save_project


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("stage", choices=STAGES)
    ap.add_argument("--reason", default="")
    ap.add_argument("--dry-run", action="store_true", help="只列出受影響階段，不寫入")
    a = ap.parse_args()
    data = load_project(a.project)
    hit = downstream(a.stage)
    st = data.setdefault("stages", {})
    changed = [s for s in hit if st.get(s) not in ("todo", "stale")]
    print(f"修改 {a.stage} 會影響：{'、'.join(hit) if hit else '（無下游）'}")
    if a.dry_run or not changed:
        if not changed and hit:
            print("這些階段尚未完成或已是 stale，不需標記。")
        return
    for s in changed:
        st[s] = "stale"
    data.setdefault("decisions", []).append({
        "date": datetime.date.today().isoformat(), "type": "stale",
        "stage": a.stage, "affected": changed, "reason": a.reason})
    save_project(a.project, data)
    print(f"已標為 stale：{'、'.join(changed)}")


if __name__ == "__main__":
    main()
