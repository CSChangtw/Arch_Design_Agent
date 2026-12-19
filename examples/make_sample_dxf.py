#!/usr/bin/env python3
"""產生示範案的兩版一層平面圖 DXF（虛構）。
用法：make_sample_dxf.py <輸出資料夾>
產出 A1-01_A.dxf（A 版）、A1-01_B.dxf（B 版：主臥門移位、北側加窗、拆一段隔間、空間更名）。
平面 12,000 × 8,000 mm，RC 構造，柱 600×600 九支，圖層依 AIA 慣例（A-WALL、S-COLS…）。
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import dxf


def plan(rev):
    w = dxf.Writer()
    for name, color in (("A-WALL", 7), ("S-COLS", 4), ("S-BEAM", 4), ("S-SLAB", 8), ("A-DOOR", 3), ("A-GLAZ", 5),
                        ("A-STRS", 6), ("A-AREA-IDEN", 2), ("A-ANNO-DIMS", 1), ("A-ANNO-TTLB", 7), ("S-GRID", 8)):
        w.layer(name, color)
    W, H, t = 12000, 8000, 200
    # 樓板
    w.rect("S-SLAB", 0, 0, W, H)
    # 外牆（雙線）
    w.rect("A-WALL", -t / 2, -t / 2, W + t, H + t)
    w.rect("A-WALL", t / 2, t / 2, W - t, H - t)
    # 內隔間（雙線，厚 120）：x=6000 南北向、y=4000 東西向；B 版拆掉 y=4000 東段 9000~12000
    def part_v(x, y0, y1):
        w.line("A-WALL", (x - 60, y0), (x - 60, y1))
        w.line("A-WALL", (x + 60, y0), (x + 60, y1))

    def part_h(y, x0, x1):
        w.line("A-WALL", (x0, y - 60), (x1, y - 60))
        w.line("A-WALL", (x0, y + 60), (x1, y + 60))
    part_v(6000, 100, 7900)
    part_h(4000, 100, 6000)
    part_h(4000, 6000, 9000)
    if rev == "A":
        part_h(4000, 9000, 11900)
    # 柱 600×600 與梁
    for x in (0, 6000, 12000):
        for y in (0, 4000, 8000):
            w.rect("S-COLS", x - 300, y - 300, 600, 600)
    for y in (0, 4000, 8000):
        w.line("S-BEAM", (300, y), (5700, y))
        w.line("S-BEAM", (6300, y), (11700, y))
    for x in (0, 6000, 12000):
        w.line("S-BEAM", (x, 300), (x, 3700))
        w.line("S-BEAM", (x, 4300), (x, 7700))
    # 軸線
    for i, x in enumerate((0, 6000, 12000), 1):
        w.line("S-GRID", (x, -1500), (x, H + 1500))
        w.text("S-GRID", x - 100, -2000, str(i), 300)
    for ch, y in zip("ABC", (0, 4000, 8000)):
        w.line("S-GRID", (-1500, y), (W + 1500, y))
        w.text("S-GRID", -2200, y - 100, ch, 300)
    # 門（以門扇外框表示，寬 × 厚）
    w.rect("A-DOOR", 2500, -100, 1200, 200)                     # 主出入口 1200
    w.rect("A-DOOR", 5940, 2000, 120, 900)                      # 客廳→次臥
    w.rect("A-DOOR", 4000 if rev == "A" else 3000, 3940, 900, 120)  # 主臥門：B 版西移 1000
    w.rect("A-DOOR", 7000, 3940, 800, 120)                      # 浴室門 800
    # 窗
    w.rect("A-GLAZ", 1500, 7900, 1800, 200)
    w.rect("A-GLAZ", 8000, 7900, 1500, 200)
    w.rect("A-GLAZ", 11900, 1500, 200, 1500)
    if rev == "B":
        w.rect("A-GLAZ", 4000, 7900, 1200, 200)                 # B 版北側加窗
    # 樓梯
    w.rect("A-STRS", 9300, 4300, 2400, 3400)
    # 空間名稱
    rooms = [("客廳", 2500, 2000), ("次臥室", 8000, 2000), ("主臥室", 2500, 6000),
             ("浴室", 7300, 6000), ("樓梯間", 10000, 6000)]
    if rev == "B":
        rooms[1] = ("書房", 8000, 2000)
    for name, x, y in rooms:
        w.text("A-AREA-IDEN", x, y, name, 350)
    # 尺寸
    w.dim("A-ANNO-DIMS", (0, 8000), (12000, 8000), 1200)
    w.dim("A-ANNO-DIMS", (0, 8000), (6000, 8000), 600)
    w.dim("A-ANNO-DIMS", (6000, 8000), (12000, 8000), 600)
    w.dim("A-ANNO-DIMS", (0, 0), (0, 8000), 1200)
    # 圖框文字
    w.text("A-ANNO-TTLB", 0, -3500, f"A1-01 一層平面圖 1/100 版次 {rev}", 300)
    return w


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for rev in ("A", "B"):
        p = os.path.join(out, f"A1-01_{rev}.dxf")
        plan(rev).save(p)
        print("已寫出", p)


if __name__ == "__main__":
    main()
