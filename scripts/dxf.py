"""ASCII DXF 讀寫（只用標準函式庫）。

讀：HEADER（單位、基準點、範圍、版本、字碼頁）、圖層表、ENTITIES 段的常用圖元。
寫：最小 DXF R12（AC1009），各版 AutoCAD、LT 與相容軟體都能開；中文以 \\U+XXXX 寫入。
不支援 DWG 與二進位 DXF：遇到時說明怎麼轉成 ASCII DXF。
"""
import math, os, re

UNITS = {0: "未指定", 1: "英吋", 2: "英呎", 4: "mm", 5: "cm", 6: "m"}
CODEPAGES = {"ANSI_950": "cp950", "ANSI_936": "gbk", "ANSI_932": "cp932", "ANSI_949": "cp949",
             "ANSI_1252": "cp1252", "UTF8": "utf-8", "UTF-8": "utf-8"}


class DxfError(Exception):
    pass


def _decode(raw):
    if raw[:22] == b"AutoCAD Binary DXF\r\n\x1a\x00":
        raise DxfError("這是二進位 DXF。請在 CAD 中另存為 ASCII DXF（AutoCAD：SAVEAS → DXF，選項不勾「二進位」）。")
    if raw[:2] == b"AC" and raw[2:3].isdigit():
        raise DxfError("這看起來是 DWG 檔，不是 DXF。請先轉成 DXF：AutoCAD／中望／浩辰用 SAVEAS 存成 DXF，"
                       "或用 ODA File Converter；也可經 AutoCAD MCP 讀取。")
    try:
        text = raw.decode("utf-8")
        if "\ufffd" not in text:
            return text
    except UnicodeDecodeError:
        pass
    m = re.search(rb"\$DWGCODEPAGE\s*\r?\n\s*3\s*\r?\n([^\r\n]+)", raw)
    enc = CODEPAGES.get(m.group(1).strip().decode("ascii", "replace").upper(), "cp950") if m else "cp950"
    return raw.decode(enc, errors="replace")


def _pairs(text):
    lines = text.splitlines()
    if len(lines) % 2:
        lines = lines[:-1]
    out = []
    for i in range(0, len(lines), 2):
        try:
            code = int(lines[i].strip())
        except ValueError:
            raise DxfError(f"第 {i + 1} 行應為群組碼（整數），讀到「{lines[i][:30]}」。檔案可能損壞或不是 DXF。")
        out.append((code, lines[i + 1].strip() if code not in (1, 3) else lines[i + 1].rstrip("\r\n")))
    return out


def unescape(s):
    s = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r"\\M\+[0-9A-Fa-f](\w{4})", lambda m: bytes.fromhex(m.group(1)).decode("cp950", "replace"), s)
    return s.replace("%%c", "Ø").replace("%%C", "Ø").replace("%%d", "°").replace("%%D", "°") \
            .replace("%%p", "±").replace("%%P", "±").replace("%%%", "%")


def plain_mtext(s):
    """去掉 MTEXT 格式碼：\\P 換行、{\\fArial|b0;…}、\\A1; \\H2.5x; 等。"""
    s = s.replace("\\P", "\n").replace("\\~", " ")
    s = re.sub(r"\\[ACcFfHhLlOoQqTtWwKkSs][^;\\{}]*;?", "", s)
    s = re.sub(r"\\[LlOoKk]", "", s)
    s = s.replace("{", "").replace("}", "")
    return unescape(s).strip()


def _f(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def read(path):
    """回傳 dict：header、layers、entities、blocks、path。entity 欄位見 _entity()。"""
    if not os.path.isfile(path):
        raise DxfError(f"找不到檔案：{path}")
    with open(path, "rb") as f:
        raw = f.read()
    if not raw.strip():
        raise DxfError(f"{path} 是空檔")
    pairs = _pairs(_decode(raw))
    if not any(c == 0 and v == "SECTION" for c, v in pairs[:50]):
        raise DxfError(f"{path} 開頭找不到 SECTION，不是 ASCII DXF")
    header, layers, entities, blocks = {}, {}, [], set()
    i, n, section = 0, len(pairs), None
    while i < n:
        c, v = pairs[i]
        if c == 0 and v == "SECTION":
            section = pairs[i + 1][1] if i + 1 < n else None
            i += 2
            continue
        if c == 0 and v == "ENDSEC":
            section = None
            i += 1
            continue
        if section == "HEADER" and c == 9:
            name, vals = v, {}
            i += 1
            while i < n and pairs[i][0] not in (0, 9):
                vals[pairs[i][0]] = pairs[i][1]
                i += 1
            header[name] = vals
            continue
        if section == "TABLES" and c == 0 and v == "LAYER":
            j, info = i + 1, {}
            while j < n and pairs[j][0] != 0:
                info.setdefault(pairs[j][0], pairs[j][1])
                j += 1
            if 2 in info:
                layers[unescape(info[2])] = {"color": int(_f(info.get(62), 7)), "linetype": info.get(6, "")}
            i = j
            continue
        if section == "BLOCKS" and c == 0 and v == "BLOCK":
            j = i + 1
            while j < n and pairs[j][0] != 0:
                if pairs[j][0] == 2:
                    blocks.add(unescape(pairs[j][1]))
                j += 1
            i = j
            continue
        if section == "ENTITIES" and c == 0 and v not in ("ENDSEC", "SEQEND", "VERTEX"):
            j = i + 1
            while j < n and pairs[j][0] != 0:
                j += 1
            e = _entity(v, pairs[i + 1:j])
            if v == "POLYLINE":  # R12：後接 VERTEX…SEQEND
                pts = []
                while j < n and pairs[j] == (0, "VERTEX"):
                    k = j + 1
                    vx = {}
                    while k < n and pairs[k][0] != 0:
                        vx.setdefault(pairs[k][0], pairs[k][1])
                        k += 1
                    pts.append((_f(vx.get(10)), _f(vx.get(20))))
                    j = k
                if j < n and pairs[j] == (0, "SEQEND"):
                    j += 1
                e["points"] = pts
            entities.append(e)
            i = j
            continue
        i += 1
    for e in entities:
        layers.setdefault(e["layer"], {"color": 7, "linetype": ""})
    return {"path": path, "header": header, "layers": layers, "entities": entities, "blocks": blocks}


def _entity(kind, body):
    d = {}
    multi = {}
    for c, v in body:
        if c in (10, 20):
            multi.setdefault(c, []).append(v)
        if c == 3:
            d[3] = d.get(3, "") + v
            continue
        d.setdefault(c, v)
    e = {"type": kind, "layer": unescape(d.get(8, "0")), "handle": d.get(5, ""),
         "x": _f(d.get(10)), "y": _f(d.get(20)), "x2": _f(d.get(11)), "y2": _f(d.get(21)),
         "text": "", "height": _f(d.get(40)), "block": "", "measure": None, "points": [], "closed": False}
    if kind == "TEXT" or kind == "ATTRIB":
        e["text"] = unescape(d.get(1, ""))
    elif kind == "MTEXT":
        e["text"] = plain_mtext(d.get(3, "") + d.get(1, ""))
    elif kind == "DIMENSION":
        e["measure"] = _f(d.get(42), None) if 42 in d else None
        if e["measure"] is None and 13 in d and 14 in d:
            e["measure"] = math.hypot(_f(d.get(14)) - _f(d.get(13)), _f(d.get(24)) - _f(d.get(23)))
        t = unescape(d.get(1, ""))
        e["text"] = "" if t in ("", "<>") else t.replace("<>", "")
        e["block"] = unescape(d.get(2, ""))
    elif kind == "INSERT":
        e["block"] = unescape(d.get(2, ""))
    elif kind == "LWPOLYLINE":
        xs, ys = multi.get(10, []), multi.get(20, [])
        e["points"] = [(_f(a), _f(b)) for a, b in zip(xs, ys)]
        e["closed"] = bool(int(_f(d.get(70), 0)) & 1)
    elif kind == "POLYLINE":
        e["closed"] = bool(int(_f(d.get(70), 0)) & 1)
    return e


def units(doc):
    v = doc["header"].get("$INSUNITS", {}).get(70)
    return UNITS.get(int(_f(v, 0)), f"代碼 {v}") if v is not None else "未指定"


def base_point(doc):
    b = doc["header"].get("$INSBASE", {})
    return (_f(b.get(10)), _f(b.get(20)))


def version(doc):
    return doc["header"].get("$ACADVER", {}).get(1, "未知")


def length(e):
    if e["type"] == "LINE":
        return math.hypot(e["x2"] - e["x"], e["y2"] - e["y"])
    pts = e.get("points") or []
    if len(pts) < 2:
        return 0.0
    segs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if e.get("closed") else [])
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs)


def bbox(e):
    pts = list(e.get("points") or [])
    if not pts:  # 多段線的 10/20 是標頭的高程點，不是頂點
        pts.append((e["x"], e["y"]))
    if e["type"] == "LINE":
        pts.append((e["x2"], e["y2"]))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def signature(e, tol=1.0):
    """用來比對兩版圖面的圖元指紋：類型、圖層、四捨五入後的幾何與文字。tol 單位同圖面（mm）。"""
    r = lambda v: round(v / tol) * tol
    if e["type"] == "LINE":
        a, b = sorted([(r(e["x"]), r(e["y"])), (r(e["x2"]), r(e["y2"]))])
        geo = (a, b)
    elif e["points"]:
        geo = tuple((r(x), r(y)) for x, y in e["points"])
        geo = min(geo, geo[::-1])
    else:
        geo = ((r(e["x"]), r(e["y"])),)
    return (e["type"], e["layer"], geo, e["text"], e["block"],
            None if e["measure"] is None else round(e["measure"], 1))


# ---------- 寫出 DXF R12 ----------

def _esc(s):
    return "".join(c if ord(c) < 128 else f"\\U+{ord(c):04X}" for c in str(s))


class Writer:
    """最小 DXF R12 寫出器。單位 mm。"""

    def __init__(self, insunits=4):
        self.layers = {}
        self.ents = []
        self.insunits = insunits
        self.h = 0x100

    def _handle(self):
        self.h += 1
        return f"{self.h:X}"

    def layer(self, name, color=7):
        self.layers.setdefault(name, color)

    def _ent(self, kind, layer, body):
        self.layer(layer)
        self.ents.append([(0, kind), (5, self._handle()), (8, _esc(layer))] + body)

    def line(self, layer, a, b):
        self._ent("LINE", layer, [(10, a[0]), (20, a[1]), (30, 0), (11, b[0]), (21, b[1]), (31, 0)])

    def rect(self, layer, x, y, w, h):
        self.poly(layer, [(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True)

    def poly(self, layer, pts, closed=False):
        self.layer(layer)
        rows = [(0, "POLYLINE"), (5, self._handle()), (8, _esc(layer)), (66, 1), (10, 0), (20, 0), (30, 0),
                (70, 1 if closed else 0)]
        for x, y in pts:
            rows += [(0, "VERTEX"), (5, self._handle()), (8, _esc(layer)), (10, x), (20, y), (30, 0)]
        rows += [(0, "SEQEND"), (5, self._handle()), (8, _esc(layer))]
        self.ents.append(rows)

    def text(self, layer, x, y, s, h=250):
        self._ent("TEXT", layer, [(10, x), (20, y), (30, 0), (40, h), (1, _esc(s))])

    def dim(self, layer, a, b, offset=600, text=""):
        """以線段＋文字表示尺寸（R12 相容，避免 DIMENSION 圖塊相依）。文字寫實際長度。"""
        L = round(math.hypot(b[0] - a[0], b[1] - a[1]))
        horiz = abs(b[1] - a[1]) < abs(b[0] - a[0])
        if horiz:
            y = max(a[1], b[1]) + offset
            self.line(layer, (a[0], y), (b[0], y))
            self.text(layer, (a[0] + b[0]) / 2, y + 80, text or str(L), 200)
        else:
            x = min(a[0], b[0]) - offset
            self.line(layer, (x, a[1]), (x, b[1]))
            self.text(layer, x - 500, (a[1] + b[1]) / 2, text or str(L), 200)

    def save(self, path):
        out = [(0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1009"),
               (9, "$INSBASE"), (10, 0.0), (20, 0.0), (30, 0.0),
               (9, "$INSUNITS"), (70, self.insunits), (9, "$DWGCODEPAGE"), (3, "ANSI_950"),
               (0, "ENDSEC"), (0, "SECTION"), (2, "TABLES"),
               (0, "TABLE"), (2, "LAYER"), (70, len(self.layers))]
        for name, color in self.layers.items():
            out += [(0, "LAYER"), (2, _esc(name)), (70, 0), (62, color), (6, "CONTINUOUS")]
        out += [(0, "ENDTAB"), (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES")]
        for e in self.ents:
            out += e
        out += [(0, "ENDSEC"), (0, "EOF")]
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="ascii", newline="\r\n") as f:
            for c, v in out:
                if isinstance(v, float):
                    v = f"{v:.4f}".rstrip("0")
                    v = v + "0" if v.endswith(".") else v
                f.write(f"{c:>3}\n{v}\n")
