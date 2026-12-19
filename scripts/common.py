"""各技能共用的資料存取（只用標準函式庫）。階段、資料表、引用規則都定義在 shared/agent_spec.json。"""
import csv, json, os, sys

for _s in (sys.stdout, sys.stderr):  # Windows 繁中主控台印不出的字元以 ? 代替，不中斷
    try:
        _s.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# 外掛裝法：shared/；單一技能包：references/；自訂 GPT 知識檔：與腳本同一層
SHARED_DIR = next((d for d in (os.path.join(ROOT, "shared"), os.path.join(ROOT, "references"), HERE)
                   if os.path.isfile(os.path.join(d, "agent_spec.json"))), os.path.join(ROOT, "shared"))


def load_spec():
    p = os.path.join(SHARED_DIR, "agent_spec.json")
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        raise SystemExit(f"找不到 {p}")
    except ValueError as e:
        raise SystemExit(f"agent_spec.json 格式錯誤：{e}")


SPEC = load_spec()
STAGES = [s["id"] for s in SPEC["stages"]]
TABLES = SPEC.get("tables", {})


def table_path(project, key):
    return os.path.join(project, TABLES[key]["path"])


def read_table(project, key):
    """讀 CSV；不存在回傳 []。去掉欄位前後空白、略過整列空白。"""
    p = table_path(project, key)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8-sig") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items() if k}
                for r in csv.DictReader(f) if any((v or "").strip() for v in r.values() if isinstance(v, str))]


def write_csv(path, header, rows):
    """寫 CSV（含 BOM，Excel 開啟中文不亂碼）。"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def num(v, default=None):
    """'1,200' → 1200.0；空白或非數字回傳 default。"""
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return default


def load_project(project):
    p = os.path.join(project, "project.json")
    if not os.path.isfile(p):
        raise SystemExit(f"{project} 不是專案資料夾（找不到 project.json）。請先執行 init_project.py。")
    try:
        with open(p, encoding="utf-8-sig") as f:
            data = json.load(f)
    except ValueError as e:
        raise SystemExit(f"project.json 格式錯誤：{e}")
    if not isinstance(data, dict):
        raise SystemExit("project.json 內容應為物件")
    return data


def save_project(project, data):
    with open(os.path.join(project, "project.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def downstream(stage):
    """回傳依賴 stage 的所有下游階段（遞移、依流程順序）。"""
    deps = {s["id"]: set(s.get("deps", [])) for s in SPEC["stages"]}
    out, todo = set(), [stage]
    while todo:
        cur = todo.pop()
        for sid, ds in deps.items():
            if cur in ds and sid not in out:
                out.add(sid)
                todo.append(sid)
    return [s for s in STAGES if s in out]


# ---------- 建築設計 Agent 共用 ----------

CATEGORIES = ["牆體", "門窗", "柱梁", "樓板", "樓梯", "其他"]
DISCIPLINES = ["結構", "建築", "機電", "裝修"]
DONE_WORDS = ("完成", "已完成", "done", "已關閉", "關閉", "closed")


def today(arg=None):
    import datetime as _dt
    if arg:
        try:
            return _dt.date.fromisoformat(arg.replace("/", "-"))
        except ValueError:
            raise SystemExit(f"日期「{arg}」格式不對，請用 2026-05-20")
    return _dt.date.today()


def parse_date(v):
    """接受 2026-05-20、2026/05/20、2026/5/20；不合法回傳 None。"""
    import datetime as _dt
    import re as _re
    m = _re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", (v or "").strip())
    if not m:
        return None
    try:
        return _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def is_done(v):
    return (v or "").strip().lower() in DONE_WORDS


def load_layer_map():
    """shared/layer_map.csv：pattern（正規式，不分大小寫）→ category、discipline。由上而下第一個符合者為準。
    category 為「註記」的圖層不算構件。"""
    import re as _re
    p = os.path.join(SHARED_DIR, "layer_map.csv")
    if not os.path.exists(p):
        raise SystemExit(f"找不到圖層對照表 {p}")
    out = []
    with open(p, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            try:
                out.append((_re.compile(r["pattern"].strip(), _re.I), r["category"].strip(), r["discipline"].strip()))
            except _re.error as e:
                raise SystemExit(f"layer_map.csv 的 pattern「{r['pattern']}」不是合法正規式：{e}")
    return out


def map_layer(name, rules):
    for rx, cat, disc in rules:
        if rx.search(name):
            return cat, disc
    return None, None


def require_project_and_file(project, path, what="檔案"):
    load_project(project)
    if not os.path.isfile(path):
        raise SystemExit(f"找不到{what}：{path}")


def upsert(rows, new_rows, keep):
    """把 rows 中 keep(row) 為 False 的列移除，再加上 new_rows。用來讓重跑同一張圖時不重複。"""
    return [r for r in rows if keep(r)] + list(new_rows)


def header_of(key):
    return TABLES[key]["header"].split(",")


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c).replace("|", "／").replace("\n", " ") for c in r) + " |" for r in rows]
    return "\n".join(out)
