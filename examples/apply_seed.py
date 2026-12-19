#!/usr/bin/env python3
"""示範案用：把 seed/ 的資料寫進專案，模擬使用者與技能在各階段填表。
用法：apply_seed.py <專案> <動作> [參數]
  names                     依 seed/element_names.csv 填構件名稱與材質（模擬 arch-classify 與使用者確認）
  drawings <csv>            圖面清單：保留 A1-01，其餘換成 csv 內容
  table <鍵> <csv>          整張表換成 csv 內容（tasks、comments、rules、sources）
  profile                   project.json 加工程概要；複製施工注意事項
  update <鍵> <編碼> 欄=值 …  改一列
  log <階段> <下一階段> <檔案> <待辦>  記交接並把階段設為 done
  decision <內容>           記一筆使用者確認
  change <編號> <內容> <編碼>  記一筆變更單
"""
import csv, datetime, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from common import header_of, load_project, read_table, save_project, table_path, write_csv

DAY = "2026-06-10"


def rd(p):
    with open(os.path.join(HERE, "seed", p) if not os.path.isabs(p) else p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    pj, act, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    data = load_project(pj)
    if act == "names":
        m = {r["key"]: r for r in rd("element_names.csv")}
        rows = read_table(pj, "elements")
        for r in rows:
            k = "|".join([r["category"], r["layer"], r["size"], r["unit"]])
            if k in m:
                r["name"], r["material"] = m[k]["name"], m[k]["material"]
        write_csv(table_path(pj, "elements"), header_of("elements"), rows)
    elif act == "drawings":
        rows = [r for r in read_table(pj, "drawings") if r["code"] == "A1-01"] + rd(args[0])
        write_csv(table_path(pj, "drawings"), header_of("drawings"), rows)
    elif act == "table":
        write_csv(table_path(pj, args[0]), header_of(args[0]), rd(args[1]))
    elif act == "profile":
        with open(os.path.join(HERE, "seed", "profile.json"), encoding="utf-8") as f:
            data["profile"] = json.load(f)
        shutil.copy(os.path.join(HERE, "seed", "construction_notes.md"), os.path.join(pj, "08_spec", "construction_notes.md"))
        save_project(pj, data)
    elif act == "update":
        key, code = args[0], args[1]
        rows = read_table(pj, key)
        hit = [r for r in rows if r["code"] == code]
        if not hit:
            sys.exit(f"{key} 沒有 {code}")
        for kv in args[2:]:
            k, v = kv.split("=", 1)
            hit[0][k] = v
        write_csv(table_path(pj, key), header_of(key), rows)
    elif act == "log":
        frm, to, files, todo = args
        data["stages"][frm] = "done"
        data["stage"] = to if to in data["stages"] else frm
        data["handoffs"].append({"date": DAY, "from": frm, "to": to, "files": files.split("|"), "todo": todo})
        save_project(pj, data)
    elif act == "decision":
        data["decisions"].append({"date": DAY, "type": "確認", "content": args[0], "by": "林建築師"})
        save_project(pj, data)
    elif act == "change":
        cid, item, codes = args
        data["changes"].append({"id": cid, "date": DAY, "item": item, "codes": codes.split("|"),
                                "from": "A", "to": "B", "cost_delta": "", "status": "已核定"})
        data["version"] = "v2"
        save_project(pj, data)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
