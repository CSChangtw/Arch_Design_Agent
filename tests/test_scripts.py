#!/usr/bin/env python3
"""腳本邊界測試。用法：python3 tests/test_scripts.py
每個案例檢查：結束碼符合預期、沒有 Traceback、錯誤訊息含指定中文字。全部通過結束碼 0。"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "scripts")
T = tempfile.mkdtemp(prefix="arch-test-")
PY = sys.executable
results = []


def run(name, args, code, must=""):
    p = subprocess.run([PY, os.path.join(S, args[0])] + args[1:], capture_output=True, text=True, cwd=T)
    out = p.stdout + p.stderr
    ok = (p.returncode == code) and "Traceback" not in out and (must in out)
    results.append((ok, name, p.returncode, out.strip().splitlines()[-1] if out.strip() else ""))


def write(rel, text, mode="w"):
    path = os.path.join(T, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f:
        f.write(text)
    return path


def main():
    P = os.path.join(T, "p")
    # 專案資料夾
    run("專案不存在", ["check_project.py", os.path.join(T, "none")], 1, "找不到 project.json")
    write("bad/project.json", "{壞掉")
    run("project.json 壞掉", ["check_project.py", os.path.join(T, "bad")], 1, "格式錯誤")
    write("arr/project.json", "[1,2]")
    run("project.json 不是物件", ["check_project.py", os.path.join(T, "arr")], 1, "應為物件")
    run("建立專案", ["init_project.py", P, "--name", "測試"], 0)
    run("重複建立", ["init_project.py", P, "--name", "測試"], 1, "已存在")
    run("空專案檢查", ["check_project.py", P], 0, "阻擋 0")

    # DXF 輸入
    sub = subprocess.run([PY, os.path.join(ROOT, "examples", "make_sample_dxf.py"), os.path.join(T, "cad")], capture_output=True)
    A, B = os.path.join(T, "cad", "A1-01_A.dxf"), os.path.join(T, "cad", "A1-01_B.dxf")
    run("DXF 不存在", ["dxf_extract.py", P, os.path.join(T, "x.dxf"), "--drawing", "A1-01"], 1, "找不到檔案")
    run("DXF 空檔", ["dxf_extract.py", P, write("e.dxf", ""), "--drawing", "A1-01"], 1, "空檔")
    run("DWG 檔", ["dxf_extract.py", P, write("d.dwg", "AC1032\x00\x01binary", "w"), "--drawing", "A1-01"], 1, "DWG")
    run("二進位 DXF", ["dxf_extract.py", P, write("b.dxf", b"AutoCAD Binary DXF\r\n\x1a\x00rest", "wb"), "--drawing", "A1-01"], 1, "二進位")
    run("不是 DXF", ["dxf_extract.py", P, write("t.dxf", "hello\nworld\n"), "--drawing", "A1-01"], 1, "群組碼")
    run("圖號空白", ["dxf_extract.py", P, A, "--drawing", " "], 1, "圖號")
    run("擷取 A 版", ["dxf_extract.py", P, A, "--drawing", "A1-01"], 0, "擷取")
    run("擷取重跑不重複", ["dxf_extract.py", P, A, "--drawing", "A1-01", "--title", "一層平面圖", "--revision", "A", "--scale", "1/100"], 0)
    big5 = "  0\nSECTION\n  2\nHEADER\n  9\n$DWGCODEPAGE\n  3\nANSI_950\n  0\nENDSEC\n  0\nSECTION\n  2\nENTITIES\n  0\nTEXT\n  8\nA-AREA-IDEN\n 10\n0\n 20\n0\n 40\n250\n  1\n客廳\n  0\nENDSEC\n  0\nEOF\n"
    write("big5.dxf", big5.encode("cp950"), "wb")
    run("Big5 編碼 DXF", ["dxf_extract.py", P, os.path.join(T, "big5.dxf"), "--drawing", "Z1-01"], 0, "空間名稱 1")

    # 構件分類
    run("分類：圖號不在清單", ["classify_elements.py", P, A, "--drawing", "X9-99"], 1, "不在圖面清單")
    run("分類：沒給參數", ["classify_elements.py", P], 1, "--summary")
    run("分類 A 版", ["classify_elements.py", P, A, "--drawing", "A1-01"], 0, "產生 10 列")
    cm = write("cm.dxf", open(A, encoding="ascii").read().replace("$INSUNITS\n 70\n4", "$INSUNITS\n 70\n5"))
    run("分類：單位是 cm", ["classify_elements.py", P, cm, "--drawing", "A1-01"], 1, "cm")
    el = os.path.join(P, "02_classify", "elements.csv")
    with open(el, encoding="utf-8-sig") as f:
        txt = f.read()
    with open(el, "w", encoding="utf-8-sig") as f:
        f.write(txt + "E-A1-01-M01,A1-01,其他,裝修,手動,,,abc,個,\nE-A1-01-M02,A1-01,其他,裝修,手動,,,\"1,200\",個,\n")
    run("統計：非數字與千分位", ["classify_elements.py", P, "--summary"], 0, "1 列數量不是數字")
    run("檢查：數量非數字（Z1-01 缺圖名所以有阻擋）", ["check_project.py", P], 1, "應大於 0")

    # 版本比對
    run("比對：版次相同", ["compare_dxf.py", P, A, B, "--drawing", "A1-01", "--from", "2", "--to", "v2"], 1, "版次相同")
    run("比對：同一檔", ["compare_dxf.py", P, A, A, "--drawing", "A1-01", "--from", "A", "--to", "B"], 1, "同一個檔案")
    run("比對：單位不同", ["compare_dxf.py", P, A, cm, "--drawing", "A1-01", "--from", "A", "--to", "B"], 1, "單位不同")
    run("比對：tol 為 0", ["compare_dxf.py", P, A, B, "--drawing", "A1-01", "--from", "A", "--to", "B", "--tol", "0"], 1, "大於 0")
    run("比對 A→B", ["compare_dxf.py", P, A, B, "--drawing", "A1-01", "--from", "A", "--to", "B"], 0, "新增 1、刪除 2、修改 3")
    run("比對重跑不重複", ["compare_dxf.py", P, A, B, "--drawing", "A1-01", "--from", "A", "--to", "B"], 0, "新增 1、刪除 2、修改 3")

    # 編號檢核
    run("編號：沒有規則", ["check_numbering.py", P], 1, "沒有規則")
    rules = os.path.join(P, "07_numbering", "numbering_rules.csv")
    write(rules, "code,discipline,pattern,example,notes\nP-01,建築,A[0-9]-([0-9]{2},A1-01,\n")
    run("編號：壞正規式", ["check_numbering.py", P], 1, "不是合法正規式")
    write(rules, "code,discipline,pattern,example,notes\nP-01,建築,A[0-9]-[0-9]{2},A101,\n")
    run("編號：範例不符", ["check_numbering.py", P], 1, "不符合自己的 pattern")
    write(rules, "code,discipline,pattern,example,notes\nP-01,建築,A[0-9]-[0-9]{2},A1-01,\n")
    run("編號：專業沒規則", ["check_numbering.py", P], 1, "沒有編碼規則")

    # 其他腳本
    run("卡片：只產生不存在的編碼", ["make_cards.py", P, "--only", "E-NOPE"], 1, "不在構件表")
    run("卡片", ["make_cards.py", P], 0, "新增資料卡")
    run("卡片重跑不重複", ["make_cards.py", P], 0, "新增資料卡 0 張")
    run("檢索：未知資料表", ["search.py", P, "客廳", "--table", "nope"], 1, "沒有這些資料表")
    run("檢索", ["search.py", P, "客廳"], 0, "筆")
    run("進度：日期格式錯", ["status_report.py", P, "--today", "6/10"], 1, "格式不對")
    write(os.path.join(P, "03_tasks", "tasks.csv"),
          "code,item,discipline,owner,due,priority,deliverable,acceptance,drawing_id,status\nT-01,x,建築,,明天,高,,,,\n")
    run("進度：缺欄位與壞日期", ["status_report.py", P, "--today", "2026-06-10"], 1, "未過")
    run("說明書", ["build_spec.py", P], 0, "待補")
    run("簡報大綱", ["deck_outline.py", P], 0, "頁")
    run("標註：沒有意見", ["review_markup.py", P, "--drawing", "A1-01"], 1, "沒有審查意見")
    run("stale 預演", ["mark_stale.py", P, "extract", "--dry-run"], 0, "會影響")

    bad = [r for r in results if not r[0]]
    for ok, name, code, last in results:
        print(f"{'通過' if ok else '失敗'}　{name}（結束碼 {code}）　{last[:70]}")
    print(f"共 {len(results)} 案例，通過 {len(results) - len(bad)}，失敗 {len(bad)}")
    shutil.rmtree(T, ignore_errors=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
