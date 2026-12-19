#!/usr/bin/env python3
"""工作、審查意見、版本變更的進度統計。
用法：status_report.py <專案> [--today 2026-05-20]

產出：
  03_tasks/task_status.md        欄位缺漏、逾期、依負責人與優先級統計
  04_review/review_status.md     缺欄位、未關閉意見（依等級）、結案率
  05_compare/change_summary.md   由 changes.csv 重算各圖號版次對的變更與複核數
主控台最後一行為閘門判定；任一閘門未過結束碼 1。
"""
import argparse, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import is_done, load_project, md_table, parse_date, read_table, table_path, today
from compare_dxf import write_overview

TASK_REQ = {"owner": "負責人", "due": "完成期限", "priority": "優先級", "deliverable": "交付成果", "acceptance": "驗收條件"}
REVIEW_REQ = {"drawing_id": "圖號", "revision": "版次", "location": "位置", "issue_type": "問題類型",
              "assignee": "處理人", "reviewer": "複核人"}
PRIO = {"高": 0, "P1": 0, "中": 1, "P2": 1, "低": 2, "P3": 2}


def tasks(project, day):
    rows = read_table(project, "tasks")
    if not rows:
        return None, "工作清單是空的"
    missing, overdue = [], []
    for r in rows:
        lack = [v for k, v in TASK_REQ.items() if not r.get(k)]
        if lack:
            missing.append((r["code"], r.get("item", ""), "、".join(lack)))
        d = parse_date(r.get("due"))
        if r.get("due") and not d:
            missing.append((r["code"], r.get("item", ""), f"期限「{r['due']}」不是日期"))
        if d and d < day and not is_done(r.get("status")):
            overdue.append((r["code"], r.get("item", ""), r.get("owner", ""), r["due"], (day - d).days))
    done = sum(1 for r in rows if is_done(r.get("status")))
    by_owner = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: r.get("owner", "")):
        o = by_owner.setdefault(r.get("owner") or "（未指派）", [0, 0])
        o[0] += 1
        o[1] += is_done(r.get("status"))
    by_prio = collections.Counter(r.get("priority") or "（空白）" for r in rows if not is_done(r.get("status")))
    md = [f"# 工作進度（統計日 {day.isoformat()}）", "",
          f"共 {len(rows)} 項，完成 {done} 項（{done / len(rows):.0%}），逾期 {len(overdue)} 項，欄位缺漏 {len(missing)} 項。", "",
          "## 欄位缺漏", "", md_table(["編碼", "工作項目", "缺少"], missing) if missing else "無。", "",
          "## 逾期", "", md_table(["編碼", "工作項目", "負責人", "期限", "逾期天數"], overdue) if overdue else "無。", "",
          "## 依負責人", "", md_table(["負責人", "項目", "完成"], [(k, v[0], v[1]) for k, v in by_owner.items()]), "",
          "## 未完成依優先級", "", md_table(["優先級", "項目"], sorted(by_prio.items(), key=lambda kv: PRIO.get(kv[0], 9)))]
    write(project, "tasks", "task_status.md", md)
    gate = "通過" if not missing else f"未過（{len(missing)} 項缺欄位）"
    return gate, f"工作 {len(rows)} 項、完成 {done}、逾期 {len(overdue)}"


def review(project):
    rows = read_table(project, "comments")
    if not rows:
        return None, "審查意見是空的"
    missing, open_rows = [], []
    for r in rows:
        lack = [v for k, v in REVIEW_REQ.items() if not r.get(k)]
        if lack:
            missing.append((r["code"], r.get("text", "")[:24], "、".join(lack)))
        if not is_done(r.get("status")):
            open_rows.append((r.get("level") or "（未分級）", r["code"], r.get("drawing_id", ""), r.get("text", "")[:30],
                              r.get("assignee", ""), r.get("status", "")))
    closed = len(rows) - len(open_rows)
    lv_order = {"阻擋": 0, "重要": 1, "建議": 2}
    open_rows.sort(key=lambda x: (lv_order.get(x[0], 9), x[1]))
    blocking = [x for x in open_rows if x[0] == "阻擋"]
    by_type = collections.Counter(r.get("issue_type") or "（未分類）" for r in rows)
    md = ["# 審查意見狀態", "",
          f"共 {len(rows)} 則，已關閉 {closed} 則（結案率 {closed / len(rows):.0%}），未關閉 {len(open_rows)} 則，其中阻擋級 {len(blocking)} 則。", "",
          "## 欄位缺漏", "", md_table(["編碼", "意見", "缺少"], missing) if missing else "無。", "",
          "## 未關閉", "", md_table(["等級", "編碼", "圖號", "意見", "處理人", "狀態"], open_rows) if open_rows else "無。", "",
          "## 依問題類型", "", md_table(["類型", "則數"], by_type.most_common())]
    write(project, "comments", "review_status.md", md)
    gate = "通過" if not missing and not blocking else \
        "未過（" + "、".join(filter(None, [f"{len(missing)} 則缺欄位" if missing else "",
                                          f"{len(blocking)} 則阻擋級未關閉" if blocking else ""])) + "）"
    return gate, f"意見 {len(rows)} 則、結案率 {closed / len(rows):.0%}"


def changes(project):
    rows = read_table(project, "changes")
    if not rows:
        return None, "沒有版本差異紀錄"
    write_overview(project, os.path.dirname(table_path(project, "changes")))
    pending = sum(1 for r in rows if r.get("verified") != "是")
    return ("通過" if not pending else f"未過（{pending} 筆待複核）"), f"變更 {len(rows)} 筆、待複核 {pending}"


def write(project, key, name, md):
    p = os.path.join(os.path.dirname(table_path(project, key)), name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--today")
    a = ap.parse_args()
    load_project(a.project)
    day = today(a.today)
    fail = False
    for label, (gate, msg) in (("工作拆解", tasks(a.project, day)), ("審查意見", review(a.project)),
                               ("版本比對", changes(a.project))):
        print(f"{label}：{msg}；閘門 {gate or '—（尚無資料）'}")
        fail |= bool(gate and gate.startswith("未過"))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
