#!/usr/bin/env python3
"""構件分類與數量統計。

用法：
  classify_elements.py <專案> <圖檔.dxf> --drawing 圖號 [--wall single|double]   依圖層對照表從 DXF 產生構件列
  classify_elements.py <專案> --summary                                          只由 elements.csv 重算統計

規則：
- 圖層 → 類別、專業依 shared/layer_map.csv；「註記」圖層不算構件；對不到的圖層列為「未對應」，不自行指派。
- 牆體：線長合計（m）。雙線牆（預設 double）以線長 ÷ 2 估中心線長，需人工核對。
- 門窗：每個圖塊插入或封閉框算 1 樘，尺寸取外框寬×高（四捨五入到 10 mm）。
- 柱：每個封閉框算 1 支，尺寸取外框；梁：線長合計（m）。
- 樓板：封閉框面積合計（m²）；樓梯：每個封閉框或圖塊算 1 座。
- 同圖號、同類別、同圖層、同尺寸合併成一列，編碼 E-<圖號>-001 起。重跑時同圖號的自動列（E-<圖號>-三位數）
  重新產生，但同類別、圖層、尺寸、單位的列沿用舊編碼與人工改過的名稱、材質，新出現的接續編號；
  消失的構件編碼不再使用。人工新增的列請用其他編碼（例 E-A1-01-M01），不會被動到。
- 每次都重寫 02_classify/element_summary.csv（類別 × 專業 × 單位 的數量合計）。
"""
import argparse, collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CATEGORIES, header_of, load_layer_map, load_project, map_layer, num, read_table,
                    table_path, upsert, write_csv)
import dxf


def area(pts):
    if len(pts) < 3:
        return 0.0
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))) / 2


def size_of(e):
    x0, y0, x1, y1 = dxf.bbox(e)
    w, h = round((x1 - x0) / 10) * 10, round((y1 - y0) / 10) * 10
    return f"{int(max(w, h))}×{int(min(w, h))}" if w and h else ""


def from_dxf(doc, code, wall_mode, rules):
    acc = collections.OrderedDict()
    unmapped = collections.Counter()

    def add(cat, disc, layer, size, qty, unit):
        k = (cat, disc, layer, size, unit)
        acc[k] = acc.get(k, 0) + qty

    for e in doc["entities"]:
        cat, disc = map_layer(e["layer"], rules)
        if cat is None:
            unmapped[e["layer"]] += 1
            continue
        if cat == "註記" or e["type"] in ("TEXT", "MTEXT", "DIMENSION", "ATTRIB", "HATCH"):
            continue
        closed = e["closed"] and len(e["points"]) >= 3
        is_beam = cat == "柱梁" and any(w in e["layer"].upper() for w in ("BEAM", "梁", "樑"))
        if cat == "牆體" or is_beam:
            L = dxf.length(e) / 1000
            if L <= 0:
                continue
            if cat == "牆體" and wall_mode == "double":
                L /= 2
            add(cat, disc, e["layer"], "", L, "m")
        elif cat == "樓板":
            if closed:
                add(cat, disc, e["layer"], "", area(e["points"]) / 1e6, "m²")
        elif cat in ("門窗", "柱梁", "樓梯"):
            if e["type"] == "INSERT":
                add(cat, disc, e["layer"], e["block"], 1, {"門窗": "樘", "柱梁": "支", "樓梯": "座"}[cat])
            elif closed:
                add(cat, disc, e["layer"], size_of(e) if cat != "樓梯" else "", 1,
                    {"門窗": "樘", "柱梁": "支", "樓梯": "座"}[cat])
        else:
            if e["type"] == "INSERT" or closed:
                add(cat, disc, e["layer"], e["block"] or size_of(e), 1, "個")
    rows, n = [], 0
    for (cat, disc, layer, size, unit), q in acc.items():
        n += 1
        q = round(q, 2)
        if q <= 0:
            continue
        rows.append({"code": f"E-{code}-{n:03d}", "drawing_id": code, "category": cat, "discipline": disc,
                     "name": f"DXF:{layer}" + (f" {size}" if size else ""), "material": "", "size": size,
                     "qty": f"{q:g}", "unit": unit, "layer": layer})
    return rows, unmapped


def summary(project):
    rows = read_table(project, "elements")
    acc = collections.OrderedDict()
    bad = 0
    for r in rows:
        q = num(r.get("qty"))
        if q is None:
            bad += 1
            continue
        k = (r.get("category", ""), r.get("discipline", ""), r.get("unit", ""))
        acc[k] = acc.get(k, 0) + q
    order = lambda k: (CATEGORIES.index(k[0]) if k[0] in CATEGORIES else 99, k[1], k[2])
    out = [{"category": c, "discipline": d, "unit": u, "qty": f"{round(q, 2):g}"} for (c, d, u), q in
           sorted(acc.items(), key=lambda kv: order(kv[0]))]
    p = os.path.join(os.path.dirname(table_path(project, "elements")), "element_summary.csv")
    write_csv(p, ["category", "discipline", "unit", "qty"], out)
    print(f"統計：{len(rows)} 列構件 → {len(out)} 組（{p}）")
    for r in out:
        print(f"  {r['category']}｜{r['discipline']}｜{r['qty']} {r['unit']}")
    if bad:
        print(f"[重要] 有 {bad} 列數量不是數字，未計入統計")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("dxf", nargs="?")
    ap.add_argument("--drawing")
    ap.add_argument("--wall", choices=["single", "double"], default="double")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args()
    load_project(a.project)
    if a.dxf:
        if not a.drawing:
            sys.exit("請用 --drawing 指定圖號")
        drawings = {r.get("code") for r in read_table(a.project, "drawings")}
        if a.drawing not in drawings:
            sys.exit(f"圖號 {a.drawing} 不在圖面清單。請先用 dxf_extract.py 擷取或在 drawings.csv 補上。")
        try:
            doc = dxf.read(a.dxf)
        except dxf.DxfError as e:
            sys.exit(str(e))
        if dxf.units(doc) not in ("mm", "未指定"):
            sys.exit(f"圖面單位是 {dxf.units(doc)}，本腳本以 mm 計算。請先在 CAD 中把單位改成 mm（UNITS），或換算後再跑。")
        new, unmapped = from_dxf(doc, a.drawing, a.wall, load_layer_map())
        old = read_table(a.project, "elements")
        auto = re.compile(rf"^E-{re.escape(a.drawing)}-\d{{3}}$")
        key = lambda r: (r.get("category"), r.get("layer"), r.get("size"), r.get("unit"))
        kept = {key(r): r for r in old if auto.match(r.get("code", ""))}
        used = {int(r["code"][-3:]) for r in kept.values()}
        nxt = max(used, default=0)
        for r in new:  # 重跑時沿用舊編碼（別的表引用它），並保留人工改過的名稱與材質
            o = kept.get(key(r))
            if not o:
                nxt += 1
                r["code"] = f"E-{a.drawing}-{nxt:03d}"
                continue
            r["code"] = o["code"]
            if o:
                if o.get("name") and not o["name"].startswith("DXF:"):
                    r["name"] = o["name"]
                r["material"] = o.get("material") or r["material"]
        keep = lambda r: not auto.match(r.get("code", ""))
        write_csv(table_path(a.project, "elements"), header_of("elements"), upsert(old, new, keep))
        print(f"{a.drawing}：產生 {len(new)} 列構件")
        if dxf.units(doc) == "未指定":
            print("[重要] 圖面單位未指定，以 mm 計算；請確認。")
        if unmapped:
            print("[建議] 未對應圖層（未計入）：" + "、".join(f"{k}（{v}）" for k, v in unmapped.items()))
        if a.wall == "double":
            print("[建議] 牆長以雙線牆 ÷ 2 估算中心線長，請抽量一段核對。")
    elif not a.summary:
        sys.exit("請給 DXF 檔與 --drawing，或用 --summary 只重算統計")
    summary(a.project)


if __name__ == "__main__":
    main()
