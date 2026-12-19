#!/usr/bin/env python3
"""把 template.html 中的 {{img:名稱}} 換成 base64 data URI，輸出 ../report/index.html。"""
import base64, os, re
H = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(H, "template.html"), encoding="utf-8").read()
MIME = {".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml"}


def sub(m):
    name = m.group(1)
    for ext, mime in MIME.items():
        p = os.path.join(H, "img", name + ext)
        if os.path.exists(p):
            with open(p, "rb") as f:
                return f"data:{mime};base64," + base64.b64encode(f.read()).decode()
    raise SystemExit(f"找不到圖片：img/{name}.*")


left = re.findall(r"【[^】]*】", src)
if left:
    print(f"提醒：還有 {len(left)} 處【待填】，例如 {left[0]}")
out = re.sub(r"\{\{img:([\w-]+)\}\}", sub, src)
dst = os.path.join(H, "..", "report", "index.html")
os.makedirs(os.path.dirname(dst), exist_ok=True)
with open(dst, "w", encoding="utf-8") as f:
    f.write(out)
print(f"已輸出 {os.path.normpath(dst)}（{len(out) // 1024} KB）")
