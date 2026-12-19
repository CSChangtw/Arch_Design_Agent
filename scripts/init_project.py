#!/usr/bin/env python3
"""建立專案資料夾骨架。用法：init_project.py <資料夾> --name 案名 [--client 委託人]"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SPEC, STAGES, TABLES, save_project, write_csv


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder")
    ap.add_argument("--name", required=True)
    ap.add_argument("--client", default="")
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.folder, "project.json")):
        sys.exit(f"已存在專案：{a.folder}/project.json（不覆蓋）")
    for s in SPEC["stages"]:
        os.makedirs(os.path.join(a.folder, s.get("dir", s["id"])), exist_ok=True)
    for t in TABLES.values():
        p = os.path.join(a.folder, t["path"])
        if not os.path.exists(p):
            write_csv(p, t["header"].split(","), [])
    save_project(a.folder, {
        "name": a.name, "client": a.client, "version": "v1", "stage": STAGES[0],
        "stages": {s: "todo" for s in STAGES},
        "decisions": [], "changes": [], "handoffs": [],
    })
    print(f"已建立專案：{a.folder}")


if __name__ == "__main__":
    main()
