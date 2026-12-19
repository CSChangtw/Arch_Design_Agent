#!/usr/bin/env python3
"""圖面編號規則檢核。用法：check_numbering.py <專案>

規則表 07_numbering/numbering_rules.csv（code,discipline,pattern,example,notes）：
- discipline 為專業名稱（建築、結構…），pattern 為圖號正規式（整串比對），example 為一個合格圖號。
- discipline 填「例外」的列：pattern 寫圖號本身（整串比對），該圖號只列為建議、不算錯，notes 寫確認人與原因。
檢查 drawings.csv：
  阻擋  圖號空白、重號、不符該專業任何規則、專業沒有規則
  重要  缺號（同前綴流水號中間跳號）、圖名或版次空白、版次格式、日期不合法、比例格式、同專業圖名重複
  建議  例外圖號
結果寫 07_numbering/numbering_report.csv（drawing_id,level,issue），有阻擋時結束碼 1。
"""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_project, parse_date, read_table, table_path, write_csv

REV = re.compile(r"^([A-Z]|[0-9]{1,2}|[A-Z][0-9]|R[0-9]{1,2})$")
SCALE = re.compile(r"^(1\s*[/:：]\s*\d+(\.\d+)?|NTS|不依比例|如圖示)$", re.I)
TAIL = re.compile(r"^(.*?)(\d+)$")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    project = sys.argv[1]
    load_project(project)
    rules_rows = read_table(project, "rules")
    drawings = read_table(project, "drawings")
    if not rules_rows:
        sys.exit("numbering_rules.csv 沒有規則。請先依事務所的編碼範本建立（技能 arch-numbering 有範例）。")
    rules, exceptions, bad = collections.defaultdict(list), {}, []
    for r in rules_rows:
        pat = r.get("pattern", "")
        if r.get("discipline") == "例外":
            exceptions[pat] = r.get("notes", "")
            continue
        try:
            rx = re.compile(pat)
        except re.error as e:
            bad.append(f"規則 {r.get('code')} 的 pattern 不是合法正規式：{e}")
            continue
        if r.get("example") and not rx.fullmatch(r["example"]):
            bad.append(f"規則 {r.get('code')} 的範例 {r['example']} 不符合自己的 pattern")
        rules[r.get("discipline", "")].append(rx)
    if bad:
        sys.exit("規則表有誤，先修正：\n- " + "\n- ".join(bad))

    out = []
    add = lambda d, lv, msg: out.append({"drawing_id": d, "level": lv, "issue": msg})
    seen = {}
    titles = collections.defaultdict(list)
    seqs = collections.defaultdict(set)
    for i, r in enumerate(drawings, 2):
        c = r.get("code", "")
        if not c:
            add(f"第{i}列", "阻擋", "圖號空白")
            continue
        if c in seen:
            add(c, "阻擋", f"重號（第 {seen[c]}、{i} 列）")
            continue
        seen[c] = i
        disc = r.get("discipline", "")
        if c in exceptions:
            add(c, "建議", f"例外圖號：{exceptions[c] or '未寫確認人'}")
        elif not rules.get(disc):
            add(c, "阻擋", f"專業「{disc or '空白'}」沒有編碼規則")
        elif not any(rx.fullmatch(c) for rx in rules[disc]):
            add(c, "阻擋", f"格式不符{disc}規則")
        m = TAIL.match(c)
        if m:
            seqs[m.group(1)].add(int(m.group(2)))
        if not r.get("title"):
            add(c, "重要", "圖名空白")
        else:
            titles[(disc, r["title"])].append(c)
        rev = r.get("revision", "")
        if not rev:
            add(c, "重要", "版次空白")
        elif not REV.match(rev):
            add(c, "重要", f"版次「{rev}」格式不一致（建議 A、B… 或 0、1…）")
        if r.get("date") and not parse_date(r["date"]):
            add(c, "重要", f"日期「{r['date']}」不合法")
        if r.get("scale") and not SCALE.match(r["scale"]):
            add(c, "重要", f"比例「{r['scale']}」格式不一致（建議 1/100、1:50 或 NTS）")
    for (disc, t), codes in titles.items():
        if len(codes) > 1:
            add(codes[1], "重要", f"與 {codes[0]} 同為{disc}「{t}」，請確認是否重複或圖名要加註樓層")
    for prefix, ns in seqs.items():
        gaps = sorted(set(range(min(ns), max(ns) + 1)) - ns)
        if gaps:
            width = max(len(str(max(ns))), 2)
            add(prefix + "*", "重要", "缺號：" + "、".join(f"{prefix}{g:0{width}d}" for g in gaps))

    order = {"阻擋": 0, "重要": 1, "建議": 2}
    out.sort(key=lambda x: (order[x["level"]], x["drawing_id"]))
    p = os.path.join(os.path.dirname(table_path(project, "rules")), "numbering_report.csv")
    write_csv(p, ["drawing_id", "level", "issue"], out)
    for r in out:
        print(f"[{r['level']}] {r['drawing_id']}　{r['issue']}")
    cnt = collections.Counter(r["level"] for r in out)
    print(f"檢核 {len(drawings)} 張圖：阻擋 {cnt['阻擋']}、重要 {cnt['重要']}、建議 {cnt['建議']}（{p}）")
    sys.exit(1 if cnt["阻擋"] else 0)


if __name__ == "__main__":
    main()
