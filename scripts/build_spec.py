#!/usr/bin/env python3
"""由資料表組出設計說明書。用法：build_spec.py <專案> [--only-approved]

章節：一 工程概要（project.json 的 profile）、二 設計依據（sources 中類型為規範／法規／核定文件者）、
三 圖面目錄、四 構件數量表、五 材料規格（構件資料卡）、六 施工注意事項（08_spec/construction_notes.md）、
七 版本摘要（changes.csv 與 project.json.changes）、附錄 待補清單。

數字與清單全部從表格產生；缺的寫「【待補】」並列入待補清單，不自行填寫。
--only-approved：圖面目錄只收 status 為「核定」的圖，其餘列入待補。
"""
import argparse, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CATEGORIES, load_project, md_table, num, read_table

PROFILE = [("name", "工程名稱"), ("client", "委託人"), ("site", "基地位置"), ("use", "使用用途"),
           ("floors", "樓層數"), ("structure", "構造"), ("site_area_m2", "基地面積（m²）"),
           ("gfa_m2", "總樓地板面積（m²）"), ("architect", "設計單位")]
BASIS_TYPES = ("規範", "法規", "核定文件", "任務書", "標準")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--only-approved", action="store_true")
    a = ap.parse_args()
    data = load_project(a.project)
    todo = []
    W = "【待補】"

    prof = dict(data.get("profile") or {})
    prof.setdefault("name", data.get("name", ""))
    prof.setdefault("client", data.get("client", ""))
    rows = []
    for k, lab in PROFILE:
        v = str(prof.get(k, "") or "")
        if not v:
            todo.append(f"工程概要：{lab}")
        rows.append((lab, v or W))

    basis = [s for s in read_table(a.project, "sources") if s.get("type") in BASIS_TYPES]
    for s in basis:
        if s.get("approved") != "是":
            todo.append(f"設計依據 {s['code']}「{s.get('title', '')}」尚未確認為核定版")

    drawings = sorted(read_table(a.project, "drawings"), key=lambda r: r.get("code", ""))
    dw_rows = []
    for r in drawings:
        if a.only_approved and r.get("status") != "核定":
            todo.append(f"圖面 {r['code']} 狀態為「{r.get('status') or '空白'}」，未列入目錄")
            continue
        for k, lab in (("title", "圖名"), ("revision", "版次"), ("scale", "比例")):
            if not r.get(k):
                todo.append(f"圖面 {r['code']} 缺{lab}")
        dw_rows.append((r["code"], r.get("title") or W, r.get("discipline", ""), r.get("scale") or W,
                        r.get("revision") or W, r.get("date", ""), r.get("status", "")))

    acc = collections.OrderedDict()
    for e in read_table(a.project, "elements"):
        q = num(e.get("qty"))
        if q is None:
            todo.append(f"構件 {e['code']} 數量不是數字")
            continue
        k = (e.get("category", ""), e.get("discipline", ""), e.get("unit", ""))
        acc[k] = acc.get(k, 0) + q
    el_rows = [(c, d, f"{round(q, 2):g}", u) for (c, d, u), q in
               sorted(acc.items(), key=lambda kv: (CATEGORIES.index(kv[0][0]) if kv[0][0] in CATEGORIES else 99, kv[0][1]))]

    cards = read_table(a.project, "cards")
    mat = collections.OrderedDict()
    for c in cards:
        mat.setdefault(c.get("material") or "待確認", []).append(c)
        if c.get("pending"):
            todo.append(f"資料卡 {c['code']} 待確認：{c['pending'].replace('|', '、')}")
    mat_rows = [(m, "、".join(sorted({c.get("type", "") for c in cs})),
                 "、".join(sorted({c.get("size", "") for c in cs if c.get("size") not in ("", "待確認")})) or "—",
                 len(cs)) for m, cs in mat.items()]

    notes_p = os.path.normpath(os.path.join(a.project, "08_spec", "construction_notes.md"))
    if os.path.exists(notes_p):
        with open(notes_p, encoding="utf-8") as f:
            notes = f.read().strip()
        if "【待補】" in notes:
            todo.append("施工注意事項仍有【待補】")
    else:
        notes = W + "（由 arch-spec 技能依構件資料卡與設計依據撰寫，存於 08_spec/construction_notes.md）"
        todo.append("施工注意事項")

    ch = collections.Counter((r.get("drawing_id"), r.get("from_rev"), r.get("to_rev"), r.get("change_type"))
                             for r in read_table(a.project, "changes"))
    pairs = collections.OrderedDict()
    for (d, f, t, k), n in ch.items():
        pairs.setdefault((d, f, t), collections.Counter())[k] += n
    ver_rows = [(d, f"{f} → {t}", c["新增"], c["刪除"], c["修改"]) for (d, f, t), c in pairs.items()]
    cr_rows = [(c.get("id", ""), c.get("date", ""), c.get("item", ""), c.get("status", ""))
               for c in data.get("changes", [])]

    md = [f"# {prof.get('name') or data.get('name', '')} 設計說明書", "",
          f"版本 {data.get('version', 'v1')}。本文件由專案資料表產生，數字以資料表為準；標「【待補】」處尚缺依據。", "",
          "## 一、工程概要", "", md_table(["項目", "內容"], rows), "",
          "## 二、設計依據", "",
          md_table(["編碼", "名稱", "類型", "版次", "日期", "核定"],
                   [(s["code"], s.get("title", ""), s.get("type", ""), s.get("revision", ""), s.get("date", ""),
                     s.get("approved", "")) for s in basis]) if basis else W, "",
          "## 三、圖面目錄", "", md_table(["圖號", "圖名", "專業", "比例", "版次", "日期", "狀態"], dw_rows) if dw_rows else W, "",
          "## 四、構件數量表", "", md_table(["類別", "專業", "數量", "單位"], el_rows) if el_rows else W, "",
          "## 五、材料規格", "", md_table(["材質", "構件類型", "規格", "資料卡數"], mat_rows) if mat_rows else W, "",
          "## 六、施工注意事項", "", notes, "",
          "## 七、版本摘要", "",
          (md_table(["圖號", "版次", "新增", "刪除", "修改"], ver_rows) if ver_rows else "尚無版本比對紀錄。"), "",
          (md_table(["變更單", "日期", "內容", "狀態"], cr_rows) if cr_rows else ""), "",
          "## 附錄　待補清單", "", "\n".join(f"{i}. {t}" for i, t in enumerate(todo, 1)) if todo else "無。", ""]
    out = os.path.join(a.project, "08_spec", "design_spec.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md))
    print(f"已產生 {out}：圖面 {len(dw_rows)} 張、構件 {len(el_rows)} 組、材質 {len(mat_rows)} 種、待補 {len(todo)} 項")


if __name__ == "__main__":
    main()
