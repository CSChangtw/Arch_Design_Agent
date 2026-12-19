#!/usr/bin/env python3
"""由構件表產生構件資料卡草稿。用法：make_cards.py <專案> [--only E-xxx,E-yyy]

- 每個還沒有資料卡的構件產生一張（K-<構件編碼去掉 E->），已有的卡不覆蓋。
- 名稱、尺寸、材質、圖號照構件表；類型＝類別＋專業；功能用類別的通用說明（見 FUNCTION）。
- 任何空白欄位寫進 pending（例：材質|尺寸），並在欄位填「待確認」。不推定、不補數字。
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import header_of, load_project, read_table, table_path, write_csv

FUNCTION = {
    "牆體": "區隔空間、圍護；結構牆另承受側向力",
    "門窗": "出入、採光、通風與防火防盜區劃",
    "柱梁": "承載與傳遞結構載重",
    "樓板": "承載樓層載重並傳遞至梁柱",
    "樓梯": "垂直動線與避難",
}
FIELDS = {"name": "名稱", "size": "尺寸", "material": "材質", "drawing_id": "圖號來源"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    load_project(a.project)
    elements = read_table(a.project, "elements")
    if not elements:
        sys.exit("構件表是空的，請先完成構件分類（arch-classify）")
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    codes = {e["code"] for e in elements}
    if only - codes:
        sys.exit("這些構件編碼不在構件表：" + "、".join(sorted(only - codes)))
    cards = read_table(a.project, "cards")
    have = {c.get("element_id") for c in cards}
    new = []
    for e in elements:
        if e["code"] in have or (only and e["code"] not in only):
            continue
        name = e.get("name", "")
        if name.startswith("DXF:"):
            name = ""  # 圖層名不是構件名稱
        card = {"code": "K-" + e["code"][2:] if e["code"].startswith("E-") else "K-" + e["code"],
                "element_id": e["code"], "name": name, "type": "／".join(filter(None, [e.get("category"), e.get("discipline")])),
                "size": e.get("size", ""), "material": e.get("material", ""),
                "function": FUNCTION.get(e.get("category"), ""), "drawing_id": e.get("drawing_id", "")}
        pend = [lab for k, lab in list(FIELDS.items()) + [("function", "功能")] if not card[k]]
        for k in list(FIELDS) + ["function"]:
            card[k] = card[k] or "待確認"
        card["pending"] = "|".join(pend)
        new.append(card)
    write_csv(table_path(a.project, "cards"), header_of("cards"), cards + new)
    pend = sum(1 for c in new if c["pending"])
    print(f"新增資料卡 {len(new)} 張（已存在 {len(cards)} 張未動），其中 {pend} 張有待確認欄位")


if __name__ == "__main__":
    main()
