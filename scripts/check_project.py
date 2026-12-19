#!/usr/bin/env python3
"""一致性檢查。用法：check_project.py <專案>
問題分三級：阻擋（不可進下一階段）、重要（交付前要處理）、建議。
結束碼：有阻擋時 1，否則 0。
通用規則由 shared/agent_spec.json 的 tables、refs、positive 驅動；
領域專屬的規則寫在 domain_checks()。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CATEGORIES, DISCIPLINES, SPEC, STAGES, TABLES, is_done, load_project, num, parse_date, read_table

LEVELS = ["阻擋", "重要", "建議"]


def domain_checks(project, rows, add):
    """建築設計的領域檢查。add(level, stage, msg)。"""
    def need(key, stage, fields, level):
        for r in rows[key]:
            lack = [lab for k, lab in fields.items() if not r.get(k)]
            if lack:
                add(level, stage, f"{TABLES[key]['path']} {r.get('code', '')} 缺{'、'.join(lack)}")

    # 圖面清單：閘門要求圖名、版次、比例
    need("drawings", "extract", {"title": "圖名", "revision": "版次", "scale": "比例"}, "阻擋")
    for r in rows["drawings"]:
        if r.get("date") and not parse_date(r["date"]):
            add("重要", "extract", f"圖面 {r.get('code')} 日期「{r['date']}」不合法")
        if r.get("discipline") and r["discipline"] not in DISCIPLINES + ["景觀", "綜合"]:
            add("建議", "extract", f"圖面 {r.get('code')} 專業「{r['discipline']}」不在常用清單")
    for r in rows["annotations"]:
        if not r.get("value"):
            add("重要", "extract", f"標註 {r.get('code')} 沒有內容")
        if r.get("confidence") in ("低", "待確認"):
            add("建議", "extract", f"標註 {r.get('code')} 辨識信心{r['confidence']}，請人工核對")

    # 構件：類別與專業必須在清單內
    for r in rows["elements"]:
        if r.get("category") not in CATEGORIES:
            add("阻擋", "classify", f"構件 {r.get('code')} 類別「{r.get('category', '')}」不在 {'、'.join(CATEGORIES)}")
        if r.get("discipline") not in DISCIPLINES:
            add("阻擋", "classify", f"構件 {r.get('code')} 專業「{r.get('discipline', '')}」不在 {'、'.join(DISCIPLINES)}")
        if not r.get("unit"):
            add("重要", "classify", f"構件 {r.get('code')} 沒有單位")

    # 工作拆解：五個必填欄位
    need("tasks", "tasks", {"owner": "負責人", "due": "完成期限", "priority": "優先級",
                            "deliverable": "交付成果", "acceptance": "驗收條件"}, "阻擋")
    for r in rows["tasks"]:
        if r.get("due") and not parse_date(r["due"]):
            add("重要", "tasks", f"工作 {r.get('code')} 期限「{r['due']}」不是日期")

    # 審查意見：閉環欄位；阻擋級未關閉要在交付前處理
    need("comments", "review", {"text": "意見原文", "revision": "版次", "location": "位置", "issue_type": "問題類型",
                                "assignee": "處理人", "reviewer": "複核人"}, "阻擋")
    for r in rows["comments"]:
        if r.get("level") == "阻擋" and not is_done(r.get("status")):
            add("重要", "review", f"審查意見 {r.get('code')} 為阻擋級，尚未複核關閉")
        if is_done(r.get("status")) and r.get("assignee") and r.get("assignee") == r.get("reviewer"):
            add("建議", "review", f"審查意見 {r.get('code')} 處理人與複核人相同")
    dw_rev = {r.get("code"): r.get("revision") for r in rows["drawings"]}

    # 版本比對：人工複核
    for r in rows["changes"]:
        if r.get("verified") != "是":
            add("重要", "compare", f"變更 {r.get('code')} 尚未人工複核")
        if r.get("from_rev") and r.get("from_rev") == r.get("to_rev"):
            add("阻擋", "compare", f"變更 {r.get('code')} 新舊版次相同")
        cur = dw_rev.get(r.get("drawing_id")) or ""
        if len(r.get("to_rev", "")) == 1 and len(cur) == 1 and r["to_rev"].isalpha() == cur.isalpha() and r["to_rev"] > cur:
            add("重要", "compare", f"變更 {r.get('code')} 的新版次 {r['to_rev']} 比圖面清單的 {cur} 還新")

    # 構件資料卡：待確認要標出；與構件表不一致
    el = {r.get("code"): r for r in rows["elements"]}
    for r in rows["cards"]:
        if r.get("pending"):
            add("建議", "catalog", f"資料卡 {r.get('code')} 待確認：{r['pending'].replace('|', '、')}")
        e = el.get(r.get("element_id"))
        if e:
            for k, lab in (("size", "尺寸"), ("material", "材質"), ("drawing_id", "圖號")):
                if e.get(k) and r.get(k) not in ("", "待確認", e[k]):
                    add("重要", "catalog", f"資料卡 {r.get('code')} 的{lab}「{r[k]}」與構件表「{e[k]}」不同")

    # 資料來源
    for r in rows["sources"]:
        if r.get("approved") not in ("是", "否"):
            add("建議", "search", f"資料來源 {r.get('code')} 未標示是否核定")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    project = sys.argv[1]
    data = load_project(project)
    issues = []

    def add(level, stage, msg):
        issues.append((level, stage, msg))

    rows = {k: read_table(project, k) for k in TABLES}
    stage_of = {k: t.get("stage", "") for k, t in TABLES.items()}

    # 1. 編碼：必填、不重複、前綴
    for k, t in TABLES.items():
        seen = {}
        for i, r in enumerate(rows[k], 2):
            c = r.get("code", "")
            if "code" not in t["header"].split(","):
                break
            if not c:
                add("阻擋", stage_of[k], f"{t['path']} 第 {i} 列缺 code")
                continue
            if c in seen:
                add("重要", stage_of[k], f"{t['path']} 編碼重複：{c}（第 {seen[c]}、{i} 列）")
            seen.setdefault(c, i)
            if t.get("prefix") and not c.startswith(t["prefix"]):
                add("建議", stage_of[k], f"{t['path']} {c} 不符前綴 {t['prefix']}")

    # 2. 引用：欄位值必須存在於目標表（可用 | 分隔多值）
    for ref in SPEC.get("refs", []):
        codes = {r.get("code") for r in rows.get(ref["to"], [])}
        for r in rows.get(ref["table"], []):
            for v in filter(None, (x.strip() for x in r.get(ref["column"], "").split("|"))):
                if v not in codes:
                    add(ref.get("level", "重要"), stage_of.get(ref["table"], ""),
                        f"{TABLES[ref['table']]['path']} {r.get('code', '')} 的 {ref['column']}={v} 在 {ref['to']} 找不到")

    # 3. 數值必須大於 0
    for pos in SPEC.get("positive", []):
        for r in rows.get(pos["table"], []):
            v = num(r.get(pos["column"]))
            if v is None or v <= 0:
                add(pos.get("level", "重要"), stage_of.get(pos["table"], ""),
                    f"{TABLES[pos['table']]['path']} {r.get('code', '')} 的 {pos['column']} 應大於 0（現為「{r.get(pos['column'], '')}」）")

    # 4. 階段狀態
    st = data.get("stages", {})
    for s in STAGES:
        if st.get(s) == "stale":
            add("重要", s, f"階段 {s} 標為 stale，需重做")
    for s in SPEC["stages"]:
        if st.get(s["id"]) == "done":
            for d in s.get("deps", []):
                if st.get(d) not in ("done",):
                    add("重要", s["id"], f"{s['id']} 已完成，但上游 {d} 狀態為 {st.get(d, '未設定')}")

    domain_checks(project, rows, add)

    issues.sort(key=lambda x: (LEVELS.index(x[0]), STAGES.index(x[1]) if x[1] in STAGES else 99))
    for lv in LEVELS:
        for _, s, m in (i for i in issues if i[0] == lv):
            print(f"[{lv}] {s or '-'}　{m}")
    cnt = {lv: sum(1 for i in issues if i[0] == lv) for lv in LEVELS}
    print("結果：" + "、".join(f"{lv} {cnt[lv]}" for lv in LEVELS))
    sys.exit(1 if cnt["阻擋"] else 0)


if __name__ == "__main__":
    main()
