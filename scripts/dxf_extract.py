#!/usr/bin/env python3
"""從 ASCII DXF 擷取圖面資訊：尺寸、標註文字、空間名稱、圖層統計。
用法：dxf_extract.py <專案> <圖檔.dxf> --drawing 圖號 [--title 圖名 --discipline 建築 --revision A --scale 1/100 --date 2026-05-20]

- 圖面清單（01_extract/drawings.csv）沒有這個圖號時新增一列；已有則只補空白欄位，不覆蓋人工填寫的值。
- annotations.csv 中同圖號的舊列會先移除再寫入，重跑不會重複。
- 另寫 01_extract/layers_<圖號>.csv：圖層、圖元數、對應類別（看得出哪些圖層沒有對應）。
- DWG 請先轉 DXF（SAVEAS、ODA File Converter），或經 AutoCAD MCP 讀取後填表。
"""
import argparse, collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (header_of, load_layer_map, load_project, map_layer, read_table, table_path,
                    upsert, write_csv)
import dxf

ROOM_WORDS = ("室", "廳", "房", "間", "台", "臺", "區", "梯", "廊", "庫", "道", "所", "廚", "浴", "廁", "玄關", "儲藏", "機房", "大廳")
ROOM_LAYER = re.compile(r"(IDEN|AREA|ROOM|NAME|空間|室名)", re.I)
NUM = re.compile(r"^[\d,]+(\.\d+)?$")


def classify_text(e):
    t = e["text"].strip()
    if not t:
        return None
    if NUM.match(t) and re.search(r"(DIM|尺寸|標註)", e["layer"], re.I):
        return "尺寸"
    if re.search(r"(GRID|AXIS|軸)", e["layer"], re.I):
        return "軸線編號"
    if ROOM_LAYER.search(e["layer"]):
        return "空間名稱"
    if len(t) <= 8 and not re.search(r"\d", t) and t.endswith(ROOM_WORDS):
        return "空間名稱"
    return "標註"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("dxf")
    ap.add_argument("--drawing", required=True, help="圖號，例如 A1-01")
    for k in ("title", "discipline", "revision", "scale", "date"):
        ap.add_argument("--" + k, default="")
    a = ap.parse_args()
    load_project(a.project)
    code = a.drawing.strip()
    if not code:
        sys.exit("圖號不可空白")
    try:
        doc = dxf.read(a.dxf)
    except dxf.DxfError as e:
        sys.exit(str(e))

    rules = load_layer_map()
    unit = dxf.units(doc)
    ann, n = [], 0
    for e in doc["entities"]:
        if e["type"] == "DIMENSION" and e["measure"] is not None:
            kind, val, conf = "尺寸", (e["text"] or f"{e['measure']:.0f}"), "高"
        elif e["type"] in ("TEXT", "MTEXT", "ATTRIB"):
            kind = classify_text(e)
            if not kind:
                continue
            val, conf = e["text"].replace("\n", " "), ("高" if kind == "尺寸" else "中")
        else:
            continue
        n += 1
        ann.append({"code": f"N-{code}-{n:03d}", "drawing_id": code, "type": kind, "value": val,
                    "unit": unit if kind == "尺寸" else "", "location": f"{e['x']:.0f},{e['y']:.0f}｜{e['layer']}",
                    "confidence": conf})

    # 圖層統計
    cnt = collections.Counter(e["layer"] for e in doc["entities"])
    layer_rows = []
    for name in sorted(set(doc["layers"]) | set(cnt)):
        cat, disc = map_layer(name, rules)
        layer_rows.append({"layer": name, "entities": cnt.get(name, 0),
                           "category": cat or "未對應", "discipline": disc or ""})

    # 全部讀完才寫檔
    drawings = read_table(a.project, "drawings")
    found = next((r for r in drawings if r.get("code") == code), None)
    given = {"title": a.title, "discipline": a.discipline, "revision": a.revision, "scale": a.scale,
             "date": a.date, "file": os.path.basename(a.dxf)}
    if found:
        for k, v in given.items():
            if v and not found.get(k):
                found[k] = v
    else:
        row = {k: "" for k in header_of("drawings")}
        row.update(code=code, status="擷取中", **given)
        drawings.append(row)
    write_csv(table_path(a.project, "drawings"), header_of("drawings"), drawings)
    old = read_table(a.project, "annotations")
    write_csv(table_path(a.project, "annotations"), header_of("annotations"),
              upsert(old, ann, lambda r: r.get("drawing_id") != code))
    lp = os.path.join(os.path.dirname(table_path(a.project, "drawings")), f"layers_{code}.csv")
    write_csv(lp, ["layer", "entities", "category", "discipline"], layer_rows)

    by = collections.Counter(r["type"] for r in ann)
    unmapped = [r["layer"] for r in layer_rows if r["category"] == "未對應" and r["entities"]]
    print(f"{code}：DXF {dxf.version(doc)}，單位 {unit}，基準點 {dxf.base_point(doc)}，圖元 {len(doc['entities'])}、圖層 {len(layer_rows)}")
    print("擷取：" + "、".join(f"{k} {v}" for k, v in by.items()) if by else "擷取：沒有文字或尺寸")
    if unit == "未指定":
        print("[重要] 圖面單位未指定（$INSUNITS），請確認是 mm 再用於數量統計。")
    if unmapped:
        print("[建議] 未對應圖層（不會算成構件，需要時請加到 shared/layer_map.csv）：" + "、".join(unmapped))
    missing = [k for k in ("title", "revision", "scale") if not (found or given).get(k)]
    if missing:
        print("[阻擋] 圖面清單還缺：" + "、".join({"title": "圖名", "revision": "版次", "scale": "比例"}[k] for k in missing))


if __name__ == "__main__":
    main()
