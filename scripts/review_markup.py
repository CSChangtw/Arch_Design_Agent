#!/usr/bin/env python3
"""把審查意見畫成 DXF 標註層（雲形框＋編號＋意見），疊在原圖上看。
用法：review_markup.py <專案> --drawing 圖號 [--out 04_review/markup_<圖號>.dxf] [--size 1500] [--all]

- 只處理 location 開頭是「x,y」座標（mm）的意見；其他列出來請人工標位置。
- 預設只畫未關閉的意見；--all 連已關閉的也畫（灰色）。
- 只寫新檔，不改原圖。在 CAD 中用 XREF 或 INSERT 疊到原圖（基準點 0,0）。
"""
import argparse, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import is_done, load_project, read_table
import dxf

XY = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)")


def cloud(w, layer, cx, cy, r):
    """以 24 段小弧近似的雲形框。"""
    pts = []
    for i in range(24):
        t = 2 * math.pi * i / 24
        k = r * (1.0 if i % 2 == 0 else 0.86)
        pts.append((cx + k * math.cos(t), cy + k * 0.6 * math.sin(t)))
    w.poly(layer, pts, closed=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--drawing", required=True)
    ap.add_argument("--out")
    ap.add_argument("--size", type=float, default=1500)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    load_project(a.project)
    if a.size <= 0:
        sys.exit("--size 必須大於 0")
    rows = [r for r in read_table(a.project, "comments") if r.get("drawing_id") == a.drawing]
    if not rows:
        sys.exit(f"圖號 {a.drawing} 沒有審查意見")
    w = dxf.Writer()
    w.layer("REVIEW-CLOUD", 1)
    w.layer("REVIEW-TEXT", 1)
    w.layer("REVIEW-CLOSED", 8)
    drawn, skipped = 0, []
    for r in rows:
        closed = is_done(r.get("status"))
        if closed and not a.all:
            continue
        m = XY.match(r.get("location", ""))
        if not m:
            skipped.append(r["code"])
            continue
        x, y = float(m.group(1)), float(m.group(2))
        lay = "REVIEW-CLOSED" if closed else "REVIEW-CLOUD"
        cloud(w, lay, x, y, a.size / 2)
        w.text("REVIEW-CLOSED" if closed else "REVIEW-TEXT", x + a.size / 2 + 100, y + 150, r["code"], 250)
        w.text("REVIEW-CLOSED" if closed else "REVIEW-TEXT", x + a.size / 2 + 100, y - 200, r.get("text", "")[:30], 200)
        drawn += 1
    out = a.out or os.path.join(a.project, "04_review", f"markup_{a.drawing}.dxf")
    w.save(out)
    print(f"已寫出 {out}：{drawn} 個標註")
    if skipped:
        print("[建議] 這些意見的位置不是座標，未畫出，請在圖上人工標示：" + "、".join(skipped))


if __name__ == "__main__":
    main()
