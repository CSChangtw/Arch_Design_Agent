#!/usr/bin/env python3
"""兩版 DXF 圖面差異比對。
用法：compare_dxf.py <專案> <舊版.dxf> <新版.dxf> --drawing 圖號 --from A --to B [--tol 1] [--near 1500] [--force]

步驟：
1. 比對前檢查：單位、基準點（$INSBASE）是否一致；不一致時停止（--force 可略過，但結果會標註）。
2. 以圖元指紋（類型、圖層、幾何四捨五入到 tol mm、文字、圖塊）比對，得出新增、刪除。
3. 同圖層、同類型的一筆刪除與一筆新增，外框中心距離在 near mm 內時合併為「修改」。
4. 依圖層對照表找出類別；elements.csv 有同圖號同類別同圖層的構件時填入 element_id。
5. 寫入 05_compare/changes.csv（同圖號同版次對的舊列先移除）、本次明細 change_<圖號>_<舊>-<新>.md，
   並由 changes.csv 重寫總表 change_summary.md。verified 一律為「否」，待人工複核。
"""
import argparse, collections, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classify_elements import size_of
from common import header_of, load_layer_map, load_project, map_layer, md_table, read_table, table_path, upsert, write_csv
import dxf


def center(e):
    x0, y0, x1, y1 = dxf.bbox(e)
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def describe(e):
    if e["text"]:
        return f"{e['type']}「{e['text'][:40]}」"
    if e["block"]:
        return f"{e['type']} {e['block']}"
    x0, y0, x1, y1 = dxf.bbox(e)
    return f"{e['type']} {x1 - x0:.0f}×{y1 - y0:.0f} @({(x0 + x1) / 2:.0f},{(y0 + y1) / 2:.0f})"


def norm_rev(v):
    v = (v or "").strip()
    return v[1:] if v[:1] in ("v", "V") and v[1:].isdigit() else v


def write_overview(project, folder):
    """由 changes.csv 重寫 change_summary.md：每個圖號、版次對一列。"""
    rows = read_table(project, "changes")
    g = collections.OrderedDict()
    for r in rows:
        k = (r.get("drawing_id", ""), r.get("from_rev", ""), r.get("to_rev", ""))
        c = g.setdefault(k, collections.Counter())
        c[r.get("change_type", "")] += 1
        c["已複核" if r.get("verified") == "是" else "待複核"] += 1
    body = [(d, f"{f} → {t}", c["新增"], c["刪除"], c["修改"], c["已複核"], c["待複核"],
             f"change_{d}_{f}-{t}.md") for (d, f, t), c in g.items()]
    with open(os.path.join(folder, "change_summary.md"), "w", encoding="utf-8") as fh:
        fh.write("# 圖面版本變更摘要\n\n" + md_table(["圖號", "版次", "新增", "刪除", "修改", "已複核", "待複核", "明細"], body) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--drawing", required=True)
    ap.add_argument("--from", dest="frm", required=True)
    ap.add_argument("--to", required=True)
    ap.add_argument("--tol", type=float, default=1.0)
    ap.add_argument("--near", type=float, default=1500.0)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    load_project(a.project)
    frm, to = norm_rev(a.frm), norm_rev(a.to)
    if not frm or not to:
        sys.exit("--from 與 --to 不可空白")
    if frm == to:
        sys.exit(f"新舊版次相同（{frm}），請確認要比對哪兩版")
    if a.tol <= 0:
        sys.exit("--tol 必須大於 0")
    if os.path.abspath(a.old) == os.path.abspath(a.new):
        sys.exit("新舊版是同一個檔案")
    if a.drawing not in {r.get("code") for r in read_table(a.project, "drawings")}:
        sys.exit(f"圖號 {a.drawing} 不在圖面清單，請先擷取或補上")
    try:
        old, new = dxf.read(a.old), dxf.read(a.new)
    except dxf.DxfError as e:
        sys.exit(str(e))

    pre = []
    if dxf.units(old) != dxf.units(new):
        pre.append(f"單位不同：舊版 {dxf.units(old)}、新版 {dxf.units(new)}")
    bo, bn = dxf.base_point(old), dxf.base_point(new)
    if math.hypot(bo[0] - bn[0], bo[1] - bn[1]) > a.tol:
        pre.append(f"基準點不同：舊版 {bo}、新版 {bn}")
    if pre and not a.force:
        sys.exit("比對前檢查未通過，先統一再比對（確定要比請加 --force）：\n- " + "\n- ".join(pre))

    so = collections.defaultdict(list)
    for e in old["entities"]:
        so[dxf.signature(e, a.tol)].append(e)
    sn = collections.defaultdict(list)
    for e in new["entities"]:
        sn[dxf.signature(e, a.tol)].append(e)
    removed, added = [], []
    for k in set(so) | set(sn):
        d = len(sn.get(k, [])) - len(so.get(k, []))
        if d > 0:
            added += sn[k][-d:]
        elif d < 0:
            removed += so[k][d:]

    rules = load_layer_map()
    changes = []
    used = set()
    for r in removed:
        best, bd = None, None
        for i, ad in enumerate(added):
            if i in used or ad["layer"] != r["layer"] or ad["type"] != r["type"]:
                continue
            c1, c2 = center(r), center(ad)
            dist = math.hypot(c1[0] - c2[0], c1[1] - c2[1])
            if dist <= a.near and (bd is None or dist < bd):
                best, bd = i, dist
        if best is not None:
            used.add(best)
            changes.append(("修改", added[best], f"{describe(r)} → {describe(added[best])}"))
        else:
            changes.append(("刪除", r, describe(r)))
    changes += [("新增", ad, describe(ad)) for i, ad in enumerate(added) if i not in used]

    elements = read_table(a.project, "elements")
    rows = []
    order = {"新增": 0, "刪除": 1, "修改": 2}
    changes.sort(key=lambda c: (order[c[0]], c[1]["layer"], center(c[1])))
    for n, (kind, e, desc) in enumerate(changes, 1):
        cat, _ = map_layer(e["layer"], rules)
        size = size_of(e) if cat in ("門窗", "柱梁") and e["type"] != "INSERT" and e["points"] else (e["block"] or "")
        cand = [x for x in elements if x.get("drawing_id") == a.drawing and x.get("layer") == e["layer"]
                and x.get("category") == cat]
        el = next((x["code"] for x in cand if (x.get("size") or "") == size), "")  # 尺寸對不上（例如新增的窗）就留空
        cx, cy = center(e)
        rows.append({"code": f"V-{a.drawing}-{frm}{to}-{n:03d}", "drawing_id": a.drawing, "from_rev": frm, "to_rev": to,
                     "change_type": kind, "element_id": el, "location": f"{cx:.0f},{cy:.0f}｜{e['layer']}",
                     "impact": f"{cat or '未對應'}：{desc}", "verified": "否"})

    old_rows = read_table(a.project, "changes")
    keep = lambda r: not (r.get("drawing_id") == a.drawing and r.get("from_rev") == frm and r.get("to_rev") == to)
    write_csv(table_path(a.project, "changes"), header_of("changes"), upsert(old_rows, rows, keep))

    cnt = collections.Counter(r["change_type"] for r in rows)
    by_cat = collections.Counter((r["impact"].split("：")[0], r["change_type"]) for r in rows)
    md = [f"# 變更摘要 {a.drawing}　{frm} → {to}", "",
          f"- 舊版：`{os.path.basename(a.old)}`（{dxf.version(old)}，{len(old['entities'])} 個圖元）",
          f"- 新版：`{os.path.basename(a.new)}`（{dxf.version(new)}，{len(new['entities'])} 個圖元）",
          f"- 比對前檢查：{'通過' if not pre else '未通過，已強制比對：' + '；'.join(pre)}",
          f"- 容許誤差 {a.tol:g} mm；同圖層 {a.near:g} mm 內的刪除＋新增視為修改", "",
          f"結果：新增 {cnt['新增']}、刪除 {cnt['刪除']}、修改 {cnt['修改']}。以下各筆待人工複核（verified 改為「是」）。", "",
          "## 依類別", "", md_table(["類別", "變更", "筆數"], [(c, k, v) for (c, k), v in sorted(by_cat.items())]), "",
          "## 明細", "", md_table(["編碼", "變更", "位置｜圖層", "內容", "構件"],
                                [(r["code"], r["change_type"], r["location"], r["impact"], r["element_id"] or "—") for r in rows])]
    folder = os.path.dirname(table_path(a.project, "changes"))
    sp = os.path.join(folder, f"change_{a.drawing}_{frm}-{to}.md")
    with open(sp, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    write_overview(a.project, folder)
    print(f"{a.drawing} {frm}→{to}：新增 {cnt['新增']}、刪除 {cnt['刪除']}、修改 {cnt['修改']}（{sp}）")
    for p in pre:
        print("[重要] " + p)


if __name__ == "__main__":
    main()
