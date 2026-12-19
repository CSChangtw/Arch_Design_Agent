#!/usr/bin/env python3
"""產生說明書與技術報告的解說圖（SVG）。資料全部取自示範案與 run_sample.log 的實際輸出。
用法：python3 docs/figs/make_figs.py   （先跑 bash examples/run_sample.sh > docs/figs/run_sample.log）
輸出到 docs/manual-src/img/ 與 docs/report-src/img/。"""
import csv, html, json, os, re, shutil, sys

H = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(H, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import dxf  # noqa: E402

P = os.path.join(ROOT, "examples", "sample-house")
OUT = [os.path.join(ROOT, "docs", "manual-src", "img"), os.path.join(ROOT, "docs", "report-src", "img")]
FONT = "'Noto Sans TC','Microsoft JhengHei','PingFang TC','Heiti TC',sans-serif"
MONO = "'Cascadia Mono','Consolas','Noto Sans Mono CJK TC','Menlo',monospace"
INK, SUB, LINE, BG, BLUE, ORANGE, GREEN, RED, GRAY = "#1f2328", "#57606a", "#c9c2b4", "#fbf8f2", "#1d4ed8", "#c2410c", "#15803d", "#b91c1c", "#8c959f"
E = html.escape


def svg(w, h, body, bg=BG):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">'
            f'<rect width="{w}" height="{h}" fill="{bg}"/>{body}</svg>')


def save(name, s):
    for d in OUT:
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(s)


def box(x, y, w, h, title, sub="", fill="#fff", stroke=LINE, tc=INK, r=8, fs=15):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
    if sub:
        s += f'<text x="{x + w / 2}" y="{y + h / 2 - 4}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{tc}">{E(title)}</text>'
        s += f'<text x="{x + w / 2}" y="{y + h / 2 + 15}" text-anchor="middle" font-size="12" fill="{SUB}">{E(sub)}</text>'
    else:
        s += f'<text x="{x + w / 2}" y="{y + h / 2 + 5}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{tc}">{E(title)}</text>'
    return s


def arrow(x1, y1, x2, y2, color=SUB, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6"{d} marker-end="url(#ah)"/>')


DEFS = f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{SUB}"/></marker></defs>'


def rd(rel):
    with open(os.path.join(P, rel), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ---------- 圖：工作流程與閘門 ----------
def fig_flow():
    spec = json.load(open(os.path.join(ROOT, "shared", "agent_spec.json"), encoding="utf-8"))
    st = {s["id"]: s for s in spec["stages"]}
    pos = {"extract": (40, 190), "classify": (270, 80), "tasks": (270, 190), "review": (270, 300), "numbering": (270, 410),
           "search": (270, 520), "compare": (500, 40), "catalog": (500, 130), "spec": (730, 250), "present": (960, 430)}
    w, h = 190, 64
    b = DEFS
    b += box(390, 600, 420, 50, "arch-orchestrator 總控：順序、閘門、版本、交接、進度看板", fill="#eef2ff", stroke=BLUE, tc=BLUE, fs=14)
    num = {s["id"]: i + 1 for i, s in enumerate(spec["stages"])}
    for sid, s in st.items():
        for d in s.get("deps", []):
            x1, y1 = pos[d]
            x2, y2 = pos[sid]
            b += arrow(x1 + w, y1 + h / 2, x2 - 4, y2 + h / 2)
    for sid, (x, y) in pos.items():
        b += box(x, y, w, h, f"{num[sid]} {st[sid]['label']}", f"arch-{sid}", fs=14 if len(st[sid]["label"]) < 9 else 12)
    b += f'<text x="40" y="30" font-size="13" fill="{SUB}">箭頭＝上游 → 下游。1 完成後 2、3、4、7、9 可平行；5、6 等 2；8 等 6 與 7；10 最後收斂。每個方框的閘門見表。</text>'
    save("flow", svg(1180, 670, b))


# ---------- 圖：分層架構 ----------
def fig_arch():
    b = DEFS
    rows = [("使用者", "建築師、設計師、繪圖員、專案經理", "#fff"),
            ("總控 arch-orchestrator", "階段順序、閘門、版本、交接、進度看板", "#eef2ff"),
            ("十個階段技能 arch-*", "擷取、分類、工作、審查、比對、資料卡、圖號、說明書、檢索、簡報", "#eef2ff"),
            ("統一專案模型", "project.json＋9 張 CSV（以圖號為主鍵）＋DXF 原始檔", "#fff7ed"),
            ("確定性腳本（Python 標準函式庫）", "dxf_extract、classify_elements、compare_dxf、check_numbering、check_project…", "#fff7ed"),
            ("CAD／BIM 軟體", "AutoCAD MCP（只讀）、Archicad MCP、DXF／IFC／CSV 交換檔", "#f0fdf4")]
    y = 20
    for i, (t, s, f) in enumerate(rows):
        b += box(60, y, 760, 62, t, s, fill=f)
        if i < len(rows) - 1:
            b += arrow(440, y + 62, 440, y + 88)
        y += 90
    b += f'<text x="840" y="200" font-size="12" fill="{SUB}">上層只透過下層的</text><text x="840" y="218" font-size="12" fill="{SUB}">檔案溝通；技能之間</text><text x="840" y="236" font-size="12" fill="{SUB}">不直接傳話</text>'
    save("arch", svg(980, y, b))


# ---------- 圖：資料表引用關係 ----------
def fig_model():
    spec = json.load(open(os.path.join(ROOT, "shared", "agent_spec.json"), encoding="utf-8"))
    pos = {"drawings": (400, 230), "annotations": (60, 60), "elements": (400, 40), "tasks": (60, 400), "comments": (60, 230),
           "changes": (740, 230), "cards": (740, 40), "rules": (740, 400), "sources": (400, 420)}
    t = spec["tables"]
    w, h = 220, 70
    b = DEFS
    col = {"阻擋": RED, "重要": ORANGE, "建議": GRAY}
    for r in spec["refs"]:
        x1, y1 = pos[r["table"]]
        x2, y2 = pos[r["to"]]
        cx1, cy1, cx2, cy2 = x1 + w / 2, y1 + h / 2, x2 + w / 2, y2 + h / 2
        # 收到框邊
        def edge(cx, cy, ox, oy):
            dx, dy = ox - cx, oy - cy
            k = min((w / 2) / abs(dx) if dx else 9e9, (h / 2) / abs(dy) if dy else 9e9)
            return cx + dx * k, cy + dy * k
        a = edge(cx1, cy1, cx2, cy2)
        z = edge(cx2, cy2, cx1, cy1)
        b += f'<line x1="{a[0]:.0f}" y1="{a[1]:.0f}" x2="{z[0]:.0f}" y2="{z[1]:.0f}" stroke="{col[r["level"]]}" stroke-width="1.8" marker-end="url(#ah)"/>'
    for k, (x, y) in pos.items():
        main = k == "drawings"
        b += box(x, y, w, h, t[k]["path"].split("/")[-1], f"{k}　前綴 {t[k].get('prefix', '圖號')}",
                 fill="#eef2ff" if main else "#fff", stroke=BLUE if main else LINE, fs=14)
    ly = 520
    for i, (lv, c) in enumerate(col.items()):
        b += f'<line x1="{60 + i * 150}" y1="{ly}" x2="{100 + i * 150}" y2="{ly}" stroke="{c}" stroke-width="2.5"/><text x="{108 + i * 150}" y="{ly + 5}" font-size="13" fill="{INK}">引用不到＝{lv}</text>'
    save("model", svg(1020, 545, b))


# ---------- DXF 繪製 ----------
def render(doc, ox, oy, scale, skip=("A-ANNO-TTLB",)):
    color = {"A-WALL": INK, "S-COLS": "#0e7490", "S-BEAM": "#94a3b8", "S-SLAB": "#e5e7eb", "A-DOOR": GREEN, "A-GLAZ": BLUE,
             "A-STRS": "#7c3aed", "A-AREA-IDEN": SUB, "A-ANNO-DIMS": RED, "S-GRID": "#cbd5e1",
             "REVIEW-CLOUD": RED, "REVIEW-TEXT": RED, "REVIEW-CLOSED": GRAY}
    X = lambda x: ox + x * scale
    Y = lambda y: oy - y * scale
    s = ""
    for e in doc["entities"]:
        if e["layer"] in skip:
            continue
        c = color.get(e["layer"], INK)
        sw = 1.4 if e["layer"] in ("A-WALL", "S-COLS") else 0.9
        dash = ' stroke-dasharray="6 4"' if e["layer"] in ("S-GRID", "S-BEAM") else ""
        if e["type"] == "LINE":
            s += f'<line x1="{X(e["x"]):.1f}" y1="{Y(e["y"]):.1f}" x2="{X(e["x2"]):.1f}" y2="{Y(e["y2"]):.1f}" stroke="{c}" stroke-width="{sw}"{dash}/>'
        elif e["points"]:
            pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in e["points"])
            tag = "polygon" if e["closed"] else "polyline"
            fill = "#f3f4f6" if e["layer"] == "S-SLAB" else ("#0e7490" if e["layer"] == "S-COLS" else "none")
            s += f'<{tag} points="{pts}" fill="{fill}" stroke="{c}" stroke-width="{sw}"/>'
        elif e["type"] == "TEXT" and e["text"]:
            fs = max(9, e["height"] * scale * 1.1)
            halo = ' stroke="#fff" stroke-width="3" paint-order="stroke"' if e["layer"].startswith("REVIEW") else ""
            s += f'<text x="{X(e["x"]):.1f}" y="{Y(e["y"]):.1f}" font-size="{fs:.0f}" fill="{c}"{halo}>{E(e["text"])}</text>'
    return s


def fig_compare():
    a = dxf.read(os.path.join(P, "00_cad", "A1-01_A.dxf"))
    bdoc = dxf.read(os.path.join(P, "00_cad", "A1-01_B.dxf"))
    sc = 0.034
    body = DEFS
    ox1, ox2, oy = 90, 640, 400
    body += f'<text x="{ox1}" y="34" font-size="17" font-weight="700" fill="{INK}">舊版 A</text>'
    body += f'<text x="{ox2}" y="34" font-size="17" font-weight="700" fill="{INK}">新版 B</text>'
    body += render(a, ox1, oy, sc) + render(bdoc, ox2, oy, sc)
    col = {"新增": GREEN, "刪除": RED, "修改": ORANGE}
    for r in rd("05_compare/changes.csv"):
        x, y = (float(v) for v in r["location"].split("｜")[0].split(","))
        if r["impact"].startswith("註記") and "版次" in r["impact"]:
            continue
        ox = ox1 if r["change_type"] == "刪除" else ox2
        c = col[r["change_type"]]
        rw = 1300 if r["change_type"] != "刪除" else 3300
        body += (f'<rect x="{ox + (x - rw / 2) * sc:.1f}" y="{oy - (y + 700) * sc:.1f}" width="{rw * sc:.1f}" height="{1400 * sc:.1f}" '
                 f'fill="none" stroke="{c}" stroke-width="2.2" stroke-dasharray="6 4" rx="4"/>')
    ly = 470
    for i, (k, c) in enumerate(col.items()):
        body += f'<rect x="{90 + i * 160}" y="{ly - 12}" width="26" height="16" fill="none" stroke="{c}" stroke-width="2.2" stroke-dasharray="6 4" rx="3"/><text x="{124 + i * 160}" y="{ly + 1}" font-size="14" fill="{INK}">{k}</text>'
    body += f'<text x="580" y="{ly + 1}" font-size="13" fill="{SUB}">compare_dxf.py 實際輸出：新增 1、刪除 2、修改 3（另 1 筆為圖框版次文字）</text>'
    save("compare", svg(1100, 495, body, bg="#ffffff"))


def fig_markup():
    a = dxf.read(os.path.join(P, "00_cad", "A1-01_A.dxf"))
    m = dxf.read(os.path.join(P, "04_review", "markup_A1-01.dxf"))
    sc = 0.042
    body = render(a, 110, 420, sc) + render(m, 110, 420, sc, skip=())
    body += f'<text x="20" y="470" font-size="13" fill="{SUB}">review_markup.py 依審查意見座標畫出的雲形框（紅），疊在 A 版一層平面圖上；只寫新檔 markup_A1-01.dxf，不改原圖。</text>'
    save("markup", svg(900, 490, body, bg="#ffffff"))


# ---------- 終端機畫面 ----------
def terminal(name, title, lines, w=1000):
    lh = 21
    h = 52 + lh * len(lines) + 16
    b = f'<rect width="{w}" height="{h}" rx="10" fill="#1e1e1e"/><rect width="{w}" height="34" rx="10" fill="#2d2d2d"/><rect y="24" width="{w}" height="10" fill="#2d2d2d"/>'
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        b += f'<circle cx="{20 + i * 20}" cy="17" r="6" fill="{c}"/>'
    b += f'<text x="{w / 2}" y="22" text-anchor="middle" font-size="13" fill="#bbb">{E(title)}</text>'
    for i, ln in enumerate(lines):
        c = "#e6e6e6"
        if ln.startswith("$"):
            c = "#7ee787"
        elif "[阻擋]" in ln:
            c = "#ff7b72"
        elif "[重要]" in ln:
            c = "#ffa657"
        elif "[建議]" in ln:
            c = "#a5a5a5"
        elif ln.startswith("結果") or ln.startswith("檢核"):
            c = "#79c0ff"
        b += f'<text x="18" y="{58 + i * lh}" font-family="{MONO}" font-size="14" fill="{c}" xml:space="preserve">{E(ln)}</text>'
    save(name, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{FONT}">{b}</svg>')


def log_block(start, end=None):
    lines = open(os.path.join(H, "run_sample.log"), encoding="utf-8").read().splitlines()
    i = next(n for n, l in enumerate(lines) if start in l)
    j = next((n for n, l in enumerate(lines[i + 1:], i + 1) if end and end in l), len(lines))
    return [l for l in lines[i + 1:j] if l.strip() and not l.startswith("====")]


def figs_terminal():
    blk = log_block("一致性檢查（比對結果尚未複核", "-- 人工複核")
    keep = [l for l in blk if "AB-00" not in l or "AB-001" in l]
    keep = [l.replace(" 尚未人工複核", " 尚未人工複核").replace("　", "  ") for l in keep]
    terminal("check1", "python3 scripts/check_project.py examples/sample-house（B 版比對後、複核前）",
             ["$ python3 scripts/check_project.py examples/sample-house"] + keep[:5] +
             [f"   …（V-A1-01-AB-002～006 同樣各兩條，共 {sum('AB-00' in l for l in blk) - 2} 條）"] + keep[5:])
    final = [l.replace("　", "  ") for l in log_block("最終一致性檢查")]
    terminal("check2", "python3 scripts/check_project.py examples/sample-house（交付前）",
             ["$ python3 scripts/check_project.py examples/sample-house"] + final)
    num = [l.replace("　", "  ") for l in log_block("7 圖面編號規則檢核", "8 設計說明文件")]
    num = [("$ python3 scripts/check_numbering.py examples/sample-house" if l.startswith("--") else l) for l in num]
    terminal("numbering", "圖號檢核：修正前擋下重號與跳號，修正後通過", num)
    cmp_ = [l.replace("　", "  ") for l in log_block("5 版本差異比對", "一致性檢查（比對")]
    st = [l.replace("　", "  ") for l in log_block("10 簡報與成果彙整", "已產生")]
    terminal("compare_run", "版本比對與進度統計",
             ["$ python3 scripts/compare_dxf.py examples/sample-house 00_cad/A1-01_A.dxf 00_cad/A1-01_B.dxf \\",
              "    --drawing A1-01 --from A --to B"] + cmp_ + ["$ python3 scripts/status_report.py examples/sample-house --today 2026-06-10"] + st)


def fig_board():
    pj = json.load(open(os.path.join(P, "project.json"), encoding="utf-8"))
    spec = json.load(open(os.path.join(ROOT, "shared", "agent_spec.json"), encoding="utf-8"))
    rows = [("階段", "技能", "狀態", "最後交接")]
    last = {}
    for hnd in pj["handoffs"]:
        last[hnd["from"]] = f'{hnd["date"]} → {hnd["to"]}'
    for s in spec["stages"]:
        rows.append((s["label"], "arch-" + s["id"], {"done": "完成"}.get(pj["stages"][s["id"]], pj["stages"][s["id"]]), last.get(s["id"], "")))
    cw = [230, 170, 90, 260]
    w = sum(cw) + 40
    h = 60 + 34 * len(rows) + 40
    b = f'<text x="20" y="34" font-size="17" font-weight="700" fill="{INK}">進度看板　{E(pj["name"])}　版本 {pj["version"]}</text>'
    for i, r in enumerate(rows):
        y = 52 + i * 34
        b += f'<rect x="20" y="{y}" width="{sum(cw)}" height="34" fill="{"#eef2ff" if i == 0 else ("#fff" if i % 2 else "#faf7f0")}" stroke="{LINE}"/>'
        x = 20
        for j, c in enumerate(r):
            fc = GREEN if c == "完成" else INK
            b += f'<text x="{x + 10}" y="{y + 22}" font-size="14" font-weight="{700 if i == 0 else 400}" fill="{fc}">{E(c)}</text>'
            x += cw[j]
    b += f'<text x="20" y="{h - 14}" font-size="13" fill="{SUB}">檢查結果：阻擋 0、重要 0、建議 4（資料卡尺寸待結構計算書核定）。資料取自 examples/sample-house/project.json。</text>'
    save("board", svg(w, h, b, bg="#ffffff"))


def fig_mcp():
    b = DEFS
    b += box(30, 150, 200, 80, "Claude Code／Codex", "Gemini CLI（本機）", fill="#eef2ff", stroke=BLUE)
    b += box(300, 40, 260, 80, "autocad MCP", "autocad-mcp-pro 1.8.1｜只讀", fill="#fff")
    b += box(300, 150, 260, 80, "archicad MCP", "tapir-archicad-mcp 0.7.3", fill="#fff")
    b += box(300, 260, 260, 80, "DXF／IFC／CSV 交換檔", "不靠 MCP 也能交付", fill="#fff7ed", stroke=ORANGE)
    b += box(640, 20, 240, 60, "AutoCAD（COM，Windows）", fill="#f0fdf4")
    b += box(640, 95, 240, 60, "ezdxf（不需 AutoCAD）", fill="#f0fdf4")
    b += box(640, 160, 240, 60, "Archicad＋Tapir 增益集", fill="#f0fdf4")
    b += box(640, 270, 240, 60, "scripts/*.py（標準函式庫）", fill="#f0fdf4")
    b += box(960, 140, 200, 100, "統一專案模型", "project.json＋CSV", fill="#fff7ed", stroke=ORANGE)
    for y in (80, 190, 300):
        b += arrow(230, 190, 296, y)
    b += arrow(560, 70, 636, 50) + arrow(560, 90, 636, 125) + arrow(560, 190, 636, 190) + arrow(560, 300, 636, 300)
    for y in (50, 125, 190, 300):
        b += arrow(880, y, 956, 190, dash="5 4")
    b += f'<text x="30" y="380" font-size="13" fill="{SUB}">實線：呼叫；虛線：讀到的資料轉成表格。寫入只寫新檔，改既有圖須使用者同意並回讀驗證。Revit、SketchUp、Rhino 設定在 shared/mcp-optional.json。</text>'
    save("mcp", svg(1190, 400, b))


def fig_platforms():
    rows = [("平台", "安裝檔", "跑腳本", "接 MCP"), ("Claude Code", ".claude-plugin/", "是", "是"), ("Codex", ".codex-plugin/", "是", "是"),
            ("Gemini CLI", "gemini-extension.json", "是", "是"), ("Claude.ai／ChatGPT 技能", "dist/agent-skill/*.zip", "視方案", "否"),
            ("ChatGPT 自訂 GPT", "dist/custom-gpt/", "程式碼解譯器", "否"), ("Gemini Gem", "dist/gemini-gem/", "否（手算）", "否")]
    cw = [230, 240, 140, 100]
    b = ""
    for i, r in enumerate(rows):
        y = 20 + i * 36
        b += f'<rect x="20" y="{y}" width="{sum(cw)}" height="36" fill="{"#eef2ff" if i == 0 else "#fff"}" stroke="{LINE}"/>'
        x = 20
        for j, c in enumerate(r):
            b += f'<text x="{x + 10}" y="{y + 23}" font-size="14" font-weight="{700 if i == 0 else 400}" fill="{INK}">{E(c)}</text>'
            x += cw[j]
    b += f'<text x="20" y="{30 + 36 * len(rows)}" font-size="12" fill="{SUB}">技能只在 skills/ 維護一份；網頁版安裝包由 platforms/build_packages.py 產生。</text>'
    save("platforms", svg(sum(cw) + 40, 46 + 36 * len(rows), b, bg="#ffffff"))


if __name__ == "__main__":
    if not os.path.exists(os.path.join(H, "run_sample.log")):
        sys.exit("先執行：bash examples/run_sample.sh > docs/figs/run_sample.log")
    fig_flow(); fig_arch(); fig_model(); fig_compare(); fig_markup(); figs_terminal(); fig_board(); fig_mcp(); fig_platforms()
    print("已產生：flow、arch、model、compare、markup、check1、check2、numbering、compare_run、board、mcp、platforms")
