#!/usr/bin/env python3
"""一键演示台：按 PPT 顺序把每个 Demo 排成卡片，现场按数字键直接打开；指令一键复制；本地服务亮灯；每张卡带备用录屏。
用法：python3 launcher.py <演示台.json>      → 生成 <输出目录>/00_一键演示台.html 和 一键启动演示.command
演示台.json：
{
  "title": "一键演示台 · <活动名>", "out": "<demo 目录>", "manual": "<手册.md，可选>",
  "services": [{"name": "开单服务", "port": 8765, "cwd": "<相对 out 的目录>", "cmd": "python3 server.py"}],
  "cards": [{"tag": "案例 ①", "title": "…", "tip": "现场怎么点、讲什么（一句）",
             "buttons": [{"label": "打开页面", "href": "相对 out 的路径或 http 地址"},
                         {"label": "复制指令", "copy_manual": 1},      # 手册里第 1 个 ```text 代码块（手册改了重新生成即可）
                         {"label": "复制聊天记录", "copy_file": "相对 out 的路径"},
                         {"label": "复制那句话", "copy": "文本"}],
             "video": "相对 out 的 mp4 路径（备用录屏）"}]
}
"""
import json, html, re, sys, os, stat
from pathlib import Path
cfg_path = Path(sys.argv[1]).resolve(); C = json.loads(cfg_path.read_text(encoding="utf-8"))
OUT = (cfg_path.parent / C.get("out", ".")).resolve()
blocks = re.findall(r"```text\n(.*?)```", Path(C["manual"]).read_text(encoding="utf-8"), re.S) if C.get("manual") else []
TXT, cards = {}, []
for i, c in enumerate(C["cards"], 1):
    bs = []
    for j, b in enumerate(c.get("buttons", [])):
        k = f"t{i}_{j}"
        if "copy" in b: TXT[k] = b["copy"]
        elif "copy_manual" in b: TXT[k] = blocks[b["copy_manual"] - 1].strip()
        elif "copy_file" in b: TXT[k] = (OUT / b["copy_file"]).read_text(encoding="utf-8").strip()
        if k in TXT: bs.append(f'<button onclick="cp(\'{k}\',this)">{html.escape(b["label"])}</button>')
        else: bs.append(f'<a class="go" href="{html.escape(b["href"])}" target="_blank">{html.escape(b["label"])}</a>')
    if c.get("video"): bs.append(f'<a class="vid" href="{html.escape(c["video"])}" target="_blank">▶ 备用录屏</a>')
    cards.append(f'<div class="c" id="c{i}"><div class="n">{i}</div><div class="tag">{html.escape(c["tag"])}</div><h2>{html.escape(c["title"])}</h2><p>{html.escape(c.get("tip", ""))}</p><div class="b">{"".join(bs)}</div></div>')
svc = C.get("services", [])
pills = "".join(f'<b id="s{s["port"]}">{html.escape(s["name"])} {s["port"]}</b>' for s in svc)
pings = ";".join(f"ping({s['port']})" for s in svc)
page = f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>{html.escape(C["title"])}</title>
<style>*{{box-sizing:border-box}}body{{margin:0;background:#fff;color:#1a1a1a;font-family:"Source Han Sans SC","PingFang SC",sans-serif}}
header{{display:flex;align-items:center;gap:18px;padding:22px 40px;border-bottom:1px solid #e6e6e6}}header h1{{font-size:26px;margin:0}}header span{{color:#8a8a8a;font-size:15px}}
.st{{margin-left:auto;display:flex;gap:10px}}.st b{{font-size:13px;padding:5px 12px;border-radius:20px;background:#f2f2f2;color:#8a8a8a}}.st b.ok{{background:#1a1a1a;color:#fff}}
main{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;padding:26px 40px}}.c{{position:relative;background:#f2f2f2;border-radius:14px;padding:22px 22px 18px}}
.c .n{{position:absolute;right:18px;top:14px;font-size:40px;font-weight:800;color:#d6d6d6}}.tag{{display:inline-block;background:#1a1a1a;color:#fff;font-size:12px;font-weight:700;padding:3px 12px;border-radius:12px}}
h2{{font-size:22px;margin:12px 0 8px}}p{{font-size:14.5px;line-height:1.6;color:#555;margin:0 0 14px;min-height:46px}}.b{{display:flex;flex-wrap:wrap;gap:8px}}
.b a,.b button{{font:inherit;font-size:14px;font-weight:700;border:0;border-radius:8px;padding:9px 14px;cursor:pointer;text-decoration:none}}.go,button{{background:#1a1a1a;color:#fff}}
.vid{{background:#fff;color:#1a1a1a;border:1px solid #c8c8c8!important}}button.done{{background:#2e9e4f}}footer{{padding:0 40px 30px;color:#8a8a8a;font-size:13px}}</style></head><body>
<header><h1>{html.escape(C["title"])}</h1><span>按 PPT 顺序排好 · 键盘按数字 1—9 直接打开 · 每个都有备用录屏</span><div class="st">{pills}</div></header>
<main>{"".join(cards)}</main><footer>服务没亮黑？双击同一文件夹里的「一键启动演示.command」。现场断网时，点卡片上的“备用录屏”。</footer>
<script>const T={json.dumps(TXT, ensure_ascii=False)};
function cp(k,b){{navigator.clipboard.writeText(T[k]).then(()=>{{const o=b.textContent;b.textContent='已复制 ✓';b.classList.add('done');setTimeout(()=>{{b.textContent=o;b.classList.remove('done')}},1500)}})}}
addEventListener('keydown',e=>{{const n=+e.key;if(n>=1&&n<=9){{const a=document.querySelector('#c'+n+' a.go');if(a)a.click()}}}});
async function ping(p){{const el=document.getElementById('s'+p);try{{await fetch('http://127.0.0.1:'+p+'/',{{mode:'no-cors'}});el.classList.add('ok')}}catch(e){{el.classList.remove('ok')}}}}
function st(){{{pings}}}st();setInterval(st,4000);</script></body></html>'''
(OUT / "00_一键演示台.html").write_text(page, encoding="utf-8")
cmd = ['#!/bin/zsh', '# 双击：启动本地 Demo 服务，再打开一键演示台。关掉这个终端窗口即全部停止。', 'DIR="$(cd "$(dirname "$0")" && pwd)"']
for s in svc:
    cmd.append(f'lsof -iTCP:{s["port"]} -sTCP:LISTEN >/dev/null || (cd "$DIR/{s.get("cwd", ".")}" && {s["cmd"]}) &')
cmd += ['sleep 2', 'open "$DIR/00_一键演示台.html"', 'echo "演示服务已启动，演示完关掉这个窗口即可"', 'wait']
p = OUT / "一键启动演示.command"; p.write_text("\n".join(cmd) + "\n", encoding="utf-8"); p.chmod(p.stat().st_mode | stat.S_IEXEC)
print("ok", OUT / "00_一键演示台.html", "|", p)
