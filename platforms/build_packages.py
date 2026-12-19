#!/usr/bin/env python3
"""由 skills/ 產生網頁版平台的安裝包，輸出到 dist/。

  dist/agent-skill/<name>.zip   單一技能包（ChatGPT「技能」、Claude.ai 等支援 Agent Skills 的平台）
  dist/custom-gpt/              ChatGPT 自訂 GPT：instructions.md、knowledge/
  dist/gemini-gem/              Gemini Gem：instructions.md、knowledge/

技能只在 skills/ 維護；修改後重新執行本腳本。階段順序與名稱取自 shared/agent_spec.json。
platforms/chatgpt/instructions.md、platforms/gemini/instructions.md 若存在就沿用，否則自動產生。
"""
import json, os, re, shutil, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(ROOT, "shared", "agent_spec.json"), encoding="utf-8-sig") as _f:
    SPEC = json.load(_f)
NAME, P, TITLE = SPEC["name"], SPEC["prefix"], SPEC["title"]
ORDER = ["orchestrator"] + [s["id"] for s in SPEC["stages"]]
ZH = {"orchestrator": "總控", **{s["id"]: s["label"] for s in SPEC["stages"]}}
SCRIPTS = sorted(f for f in os.listdir(os.path.join(ROOT, "scripts")) if f.endswith(".py"))
SHARED = sorted(f for f in os.listdir(os.path.join(ROOT, "shared")) if f.endswith(".md"))
DATA = sorted(f for f in os.listdir(os.path.join(ROOT, "shared")) if f.endswith((".csv",)) or f == "mcp-optional.json")
PATH_NOTE = re.compile(r"\n> 路徑：`\$\{CLAUDE_PLUGIN_ROOT\}`[^\n]*\n")
GPT_LIMIT = 8000  # 自訂 GPT 指示欄位上限（字元）


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def skill(k):
    """回傳 (description, body)；body 已去除 frontmatter 與路徑註記。"""
    s = read(os.path.join(ROOT, "skills", f"{P}-{k}", "SKILL.md"))
    m = re.match(r"---\n(.*?)\n---\n", s, re.S)
    if not m:
        raise SystemExit(f"skills/{P}-{k}/SKILL.md 缺 frontmatter")
    d = re.search(r"^description:\s*(.+)$", m.group(1), re.M)
    if not d:
        raise SystemExit(f"skills/{P}-{k}/SKILL.md 缺 description")
    return d.group(1).strip(), PATH_NOTE.sub("\n", s[m.end():]).strip() + "\n"


def localize(body, scripts_prefix, shared_prefix):
    body = body.replace("${CLAUDE_PLUGIN_ROOT}/scripts/", scripts_prefix)
    return body.replace("${CLAUDE_PLUGIN_ROOT}/shared/", shared_prefix)


def handbook(scripts_prefix, shared_prefix, title):
    parts = [f"# {title}\n", f"本手冊收錄{TITLE}的 {len(ORDER)} 個技能。每節是一個技能的完整工作規則。\n", "## 目錄\n"]
    parts += [f"{i:02d}. {P}-{k}（{ZH[k]}）" for i, k in enumerate(ORDER)]
    for i, k in enumerate(ORDER):
        desc, body = skill(k)
        body = localize(body, scripts_prefix, shared_prefix)
        body = re.sub(r"^## ", "### ", body, flags=re.M)
        body = re.sub(r"^# ", "## ", body, count=1, flags=re.M)
        parts.append(f"\n---\n\n<!-- 技能 {i:02d} -->\n{body}\n**何時使用：**{desc}\n")
    return "\n".join(parts)


def shared_text():
    return "\n\n---\n\n".join(read(os.path.join(ROOT, "shared", f)) for f in SHARED)


def samples():
    ex = os.path.join(ROOT, "examples")
    return [os.path.join(ex, d) for d in sorted(os.listdir(ex))
            if os.path.isdir(os.path.join(ex, d, "01_extract"))] if os.path.isdir(ex) else []


def sample_text():
    out = [f"# {TITLE} 示範專案\n"]
    for src in samples():
        for base, _, fs in sorted(os.walk(src)):
            for f in sorted(fs):
                if f.endswith(".dxf"):
                    continue  # 圖檔太長，知識檔只收表格與報告
                p = os.path.join(base, f)
                try:
                    txt = read(p)
                except UnicodeDecodeError:
                    continue
                out.append(f"\n## {os.path.relpath(p, os.path.dirname(src))}\n\n```\n{txt.rstrip()}\n```\n")
    return "\n".join(out)


def default_instructions(platform):
    rows = "\n".join(f"- {P}-{k}（{ZH[k]}）" for k in ORDER)
    kn = "知識檔中的技能手冊" if platform == "gpt" else "知識檔 01 的技能手冊"
    return f"""你是「{TITLE}」。依{kn}作業，每個階段開始前先讀該節規則，依其流程、產出格式與閘門執行。

進入方式：
- 完整案子或跨兩個以上階段：從總控開始，一次只推進一個閘門，閘門未過就說明缺什麼並詢問使用者。
- 只改一項：直接用對應階段的規則，完成後依專案模型的依賴表說明哪些下游要重做。

階段：
{rows}

規則：
- 全案只有一份資料，以編碼互相引用；表格與產出不一致時以表格為準。
- 數量、金額、檢查交給腳本計算；不能執行程式時逐項列式手算，並註明為手算。
- 資料不足時列出缺什麼並詢問，不自行假設。
- 每回合結束輸出進度看板：階段｜狀態｜下一步｜待使用者決定的事項。
"""


def build_agent_skill():
    out = os.path.join(DIST, "agent-skill")
    shutil.rmtree(out, ignore_errors=True)
    rows = [f"| {ZH[k]} | `references/{k}.md` | {skill(k)[0].split('。')[0]} |" for k in ORDER]
    desc = SPEC.get("skill_description") or SPEC.get("description", TITLE)
    skill_md = f"""---
name: {NAME}
description: {desc}
---

# {TITLE}

各階段的工作規則在 `references/`。**執行任一階段前，先讀該階段的規則檔**，依其流程與產出格式作業。

## 進入方式
- 完整案子或跨兩個以上階段：先讀 `references/orchestrator.md`。
- 只改單一項目：直接讀對應階段的規則檔，完成後依 `references/PROJECT_MODEL.md` 的依賴說明受影響的階段。

## 階段與規則檔
| 階段 | 規則檔 | 負責 |
|---|---|---|
{chr(10).join(rows)}

## 腳本
{chr(10).join(f'- `scripts/{s}`' for s in SCRIPTS)}

路徑以本技能資料夾為基準。不能執行程式時，依規則檔中的公式逐項列式計算，並註明為手算。
"""
    files = {"SKILL.md": skill_md, "LICENSE": read(os.path.join(ROOT, "LICENSE"))}
    for f in SHARED:
        files[f"references/{f}"] = read(os.path.join(ROOT, "shared", f))
    files["references/agent_spec.json"] = read(os.path.join(ROOT, "shared", "agent_spec.json"))
    for f in DATA:
        files[f"references/{f}"] = read(os.path.join(ROOT, "shared", f))
    for k in ORDER:
        d, body = skill(k)
        files[f"references/{k}.md"] = f"> 何時使用：{d}\n\n" + localize(body, "scripts/", "references/")
    for s in SCRIPTS:
        # 網頁包裡 scripts 與 references 同層：common.py 讀 shared/agent_spec.json，改讀 references/
        files[f"scripts/{s}"] = read(os.path.join(ROOT, "scripts", s))  # common.py 會自動找 references/
    folder = os.path.join(out, NAME)
    for rel, txt in files.items():
        write(os.path.join(folder, rel), txt)
    zpath = os.path.join(out, f"{NAME}.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(files):
            z.write(os.path.join(folder, rel), f"{NAME}/{rel}")
    return zpath


def build_web(kind):
    out = os.path.join(DIST, "custom-gpt" if kind == "gpt" else "gemini-gem")
    shutil.rmtree(out, ignore_errors=True)
    kn = os.path.join(out, "knowledge")
    if kind == "gpt":
        # 自訂 GPT 知識檔數量有限（2026-12 查為 20 個），腳本與資料檔打成一個 zip，在程式碼解譯器中解壓使用
        write(os.path.join(kn, f"{P}-skills-handbook.md"),
              handbook(f"/mnt/data/{P}/scripts/", "/mnt/data/shared.md 中的 ", f"{TITLE} 技能手冊（ChatGPT 版）"))
        write(os.path.join(kn, "shared.md"), shared_text())
        with zipfile.ZipFile(os.path.join(kn, f"{P}-scripts.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for s in SCRIPTS:
                z.write(os.path.join(ROOT, "scripts", s), f"scripts/{s}")
            for f in ["agent_spec.json"] + DATA:
                z.write(os.path.join(ROOT, "shared", f), f"shared/{f}")
            z.write(os.path.join(ROOT, "examples", "make_sample_dxf.py"), "examples/make_sample_dxf.py")
    else:
        write(os.path.join(kn, "01-skills-handbook.txt"), handbook("scripts/", "02-shared.txt 中的 ", f"{TITLE} 技能手冊（Gemini 版）"))
        write(os.path.join(kn, "02-shared.txt"), shared_text())
        code = [f"# {TITLE} 腳本原始碼\n\n可執行 Python 時，把下列檔案存成同名檔案後執行；不能執行時依程式邏輯逐項列式計算。\n"]
        code += [f"\n\n######## 檔案：scripts/{s} ########\n\n" + read(os.path.join(ROOT, "scripts", s)) for s in SCRIPTS]
        for f in ["agent_spec.json"] + DATA:
            code.append(f"\n\n######## 檔案：shared/{f} ########\n\n" + read(os.path.join(ROOT, "shared", f)))
        write(os.path.join(kn, "03-scripts.txt"), "".join(code))
    if samples():
        write(os.path.join(kn, ("sample-project.md" if kind == "gpt" else "04-sample-project.txt")), sample_text())
    src = os.path.join(HERE, "chatgpt" if kind == "gpt" else "gemini")
    ins = os.path.join(src, "instructions.md")
    write(os.path.join(out, "instructions.md"), read(ins) if os.path.exists(ins) else default_instructions(kind))
    if os.path.isdir(src):
        for f in os.listdir(src):
            if f != "instructions.md":
                shutil.copy(os.path.join(src, f), os.path.join(out, f))
    return out


if __name__ == "__main__":
    print("單一技能包:", os.path.relpath(build_agent_skill(), ROOT))
    for kind, label in (("gpt", "自訂 GPT"), ("gem", "Gemini Gem")):
        out = build_web(kind)
        n = len(read(os.path.join(out, "instructions.md")))
        warn = f"（超過自訂 GPT 上限 {GPT_LIMIT}，請精簡）" if kind == "gpt" and n > GPT_LIMIT else ""
        print(f"{label}: {os.path.relpath(out, ROOT)}　instructions.md {n} 字元{warn}")
