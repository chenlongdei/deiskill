#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""活动人物卡：把 people.json 里每个人渲染成 3:4 卡片（纯色版 / 插画版），并生成朋友圈话术.md 和总览图。

用法（Windows 上 python3 通常换成 python）：
  python3 scripts/cards.py <卡片文件夹>                 两版都出，外加话术和总览
  python3 scripts/cards.py <卡片文件夹> --only 04_嘉木   只出一个人
  python3 scripts/cards.py <卡片文件夹> --style plain    只出纯色版（plain / illustrated / both）
  python3 scripts/cards.py --check                      自检依赖

<卡片文件夹> 里要有 event.json 和 people.json（格式见 templates/）。插画版的底图放在 插画底图/<id>.png，
没有底图的人跳过插画版。输出：纯色版/、插画版/、总览_纯色版.png、总览_插画版.png、朋友圈话术.md。
每张卡都量一次「故事段、原话」最后一行的宽度，小于一半就在结尾列出来，改 people.json 的字再重跑。
"""
import os, sys, json, html, pathlib

os.environ.setdefault("PYTHONUTF8", "1")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = pathlib.Path(__file__).resolve().parent


def check():
    ok = True
    for mod, pip in (("playwright", "playwright"), ("PIL", "pillow")):
        try:
            __import__(mod)
            print(f"✅ {mod}")
        except ImportError:
            ok = False
            print(f"❌ 缺 {mod}：pip install {pip}" + ("，然后 python3 -m playwright install chromium" if mod == "playwright" else ""))
    return ok


THEME = {  # 默认雾紫；event.json 的 theme 可以覆盖任意一项
    "ink": "#1E1B24", "sub": "#57516A", "accent": "#6E5FC0", "line": "#B9AEE8", "border": "#D9DDF7",
    "paper": "#F7F6FC", "head_font": "Source Han Sans SC", "serif_font": "Source Han Serif CN",
}


def css(t, illustrated):
    bg_rule = (".bg{position:absolute;inset:0;background:url('BG') center bottom/cover}" if illustrated else
               ".bg{position:absolute;left:50%;top:50%;width:1440px;height:1080px;transform:translate(-50%,-50%) rotate(90deg);background:url('BG') center/cover}")
    veil = ("rgba(255,255,255,.30) 0%,rgba(255,255,255,.45) 45%,rgba(255,255,255,0) 70%" if illustrated else
            "rgba(255,255,255,.05) 0%,rgba(255,255,255,.38) 40%,rgba(255,255,255,.62) 100%")
    glow = "text-shadow:0 0 14px rgba(255,255,255,.95),0 0 4px rgba(255,255,255,.85)" if illustrated else ""
    sizes = dict(tag=76, name=150, words=44, rule=44, quote=28) if illustrated else dict(tag=110, name=176, words=70, rule=76, quote=40)
    story = (f".story{{margin-top:30px;font-size:27px;line-height:1.8;color:#2c2836;background:rgba(255,255,255,.62);backdrop-filter:blur(14px);border-radius:20px;padding:22px 30px}}"
             if illustrated else f".story{{margin-top:36px;font-size:30px;line-height:1.85;color:#3a3546}}")
    seen_bg = ("background:rgba(255,255,255,.72);backdrop-filter:blur(14px);border:1px solid rgba(255,255,255,.8)" if illustrated
               else f"background:rgba(255,255,255,.78);border:1px solid {t['border']}")
    foot_color = f"color:#3a3546;{glow}" if illustrated else f"color:{t['sub']}"
    return f"""
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1440px}}
body{{font-family:'{t['head_font']}';color:{t['ink']};position:relative;overflow:hidden;background:{t['paper']}}}
{bg_rule}
.veil{{position:absolute;inset:0;background:linear-gradient(180deg,{veil})}}
.wrap{{position:relative;height:100%;padding:72px 84px 60px;display:flex;flex-direction:column}}
.top{{display:flex;align-items:center;gap:28px}}
.top img{{height:44px}}
.top .y{{margin-left:auto;font-family:'{t['serif_font']}','Songti SC',serif;font-size:40px;letter-spacing:2px}}
.tag{{margin-top:{sizes['tag']}px;font-size:24px;letter-spacing:6px;color:{t['accent']}}}
.name{{margin-top:18px;font-weight:300;font-size:{sizes['name']}px;line-height:1.05;letter-spacing:8px}}
.role{{margin-top:22px;font-size:27px;color:{t['sub']};line-height:1.5}}
.words{{margin-top:{sizes['words']}px;display:flex;align-items:center}}
.words .w{{font-weight:300;letter-spacing:4px;white-space:nowrap}}
.words .d{{width:2px;height:44px;background:{t['line']};margin:0 30px}}
.rule{{width:64px;height:2px;background:{t['ink']};margin:{sizes['rule']}px 0 0}}
.quote{{margin-top:{sizes['quote']}px;font-size:40px;line-height:1.6;color:{t['accent']}}}
{story}
.seen{{margin-top:auto;{seen_bg};border-radius:22px;padding:26px 34px;display:flex;align-items:baseline;gap:26px}}
.seen .l{{font-size:22px;color:{t['accent']};letter-spacing:3px;white-space:nowrap}}
.seen .s{{font-size:30px;font-weight:500}}
.foot{{margin-top:34px;display:flex;justify-content:space-between;font-family:'{t['serif_font']}','Songti SC',serif;font-size:20px;letter-spacing:3px;{foot_color}}}
.foot i{{font-style:italic}}
.tag,.name,.role,.words,.quote{{{glow}}}
"""


def page(p, ev, root, bg, illustrated):
    e = html.escape
    t = {**THEME, **(ev.get("theme") or {})}
    kw = p.get("words") or []  # 自我介绍里的关键词，可以没有
    n = sum(len(w) for w in kw)
    fs = 64 if n <= 9 else 52 if n <= 12 else 44  # 字多时缩小，保证一行
    words = '<span class="d"></span>'.join(f'<span class="w" style="font-size:{fs}px">{e(w)}</span>' for w in kw)
    logos = "".join(f'<img src="{(root / l["file"]).as_uri()}" style="height:{l.get("height", 44)}px">' for l in ev.get("logos", []))
    quote = e(p["quote"]).replace("\n", "<br>")
    side = e(ev.get("footer_side", "PERSONALITY"))
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{css(t, illustrated).replace("BG", bg.as_uri())}</style></head><body>
<div class="bg"></div><div class="veil"></div>
<div class="wrap">
 <div class="top">{logos}<span class="y">{e(str(ev.get('year', '')))}</span></div>
 <div class="tag">{e(ev['tag'])}</div>
 <div class="name">{e(p['name'])}</div>
 <div class="role">{e(p['role'])}</div>
 {'<div class="words">' + words + '</div>' if kw else ''}
 <div class="rule"></div>
 <div class="quote">「{quote}」</div>
 <div class="story">{e(p['story'])}</div>
 {f'<div class="seen"><span class="l">{e(p["seen_label"])}</span><span class="s">{e(p["seen"])}</span></div>' if p.get("seen") else '<div style="margin-top:auto"></div>'}
 <div class="foot"><span>{side}</span><i>{e(ev.get('date_place', ''))}</i><span>{side}</span></div>
</div></body></html>"""


MEASURE = """() => ['.story','.quote'].map(sel => { const el=document.querySelector(sel);
  const rg=document.createRange(); rg.selectNodeContents(el); const rs=[...rg.getClientRects()];
  const ys=[...new Set(rs.map(x=>Math.round(x.top)))]; const last=rs.filter(x=>Math.round(x.top)===ys[ys.length-1]);
  const cs=getComputedStyle(el); const inner=el.clientWidth-parseFloat(cs.paddingLeft)-parseFloat(cs.paddingRight);
  const w=Math.max(...last.map(x=>x.right))-el.getBoundingClientRect().left-parseFloat(cs.paddingLeft);
  return [ys.length, +(w/inner).toFixed(2)] })"""


def sheet(files, out):
    from PIL import Image
    if not files:
        return
    W, H, cols = 540, 720, 5
    rows = (len(files) + cols - 1) // cols
    im = Image.new("RGB", (W * min(cols, len(files)), H * rows), "white")
    for i, f in enumerate(files):
        im.paste(Image.open(f).convert("RGB").resize((W, H)), ((i % cols) * W, (i // cols) * H))
    im.save(out)


def write_md(root, ev, people):
    lines = [f"# {ev.get('title', '活动')} · 人物卡与朋友圈话术", "",
             "- 卡片和话术都是第一人称，给本人确认后由她自己转发",
             "- 改字只改 `people.json`，再运行 cards.py 重出", "", "## 每人一条（可直接复制）", ""]
    for p in people:
        flag = " ⚠" if p.get("flags") else ""
        lines += [f"### {p['id']}{flag}", ""]
        lines += ["\n>\n".join("> " + para for para in p.get("post", "（还没写）").split("\n\n")), ""]
    if ev.get("host_post"):
        lines += ["### 主理人收尾（配九宫格人物卡）", "", "\n>\n".join("> " + x for x in ev["host_post"].split("\n\n")), ""]
    lines += ["## 发之前要确认的", ""]
    flagged = [p for p in people if p.get("flags")]
    lines += [f"- **{p['name']}**：" + "；".join(p["flags"]) for p in flagged] or ["- 无"]
    for x in ev.get("open_questions", []):
        lines.append(f"- {x}")
    (root / "朋友圈话术.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__); sys.exit(1)
    root = pathlib.Path(args[0]).expanduser().resolve()
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    only = set(arg("--only", "").split(",")) - {""}
    style = arg("--style", "both")
    ev = json.loads((root / "event.json").read_text(encoding="utf-8"))
    people = json.loads((root / "people.json").read_text(encoding="utf-8"))
    from playwright.sync_api import sync_playwright

    plain_bg = root / ev["plain_background"] if ev.get("plain_background") else None
    jobs = []
    if style in ("plain", "both"):
        if plain_bg and plain_bg.exists():
            jobs.append(("纯色版", False))
        else:
            print("跳过纯色版：event.json 的 plain_background 没填或文件不存在")
    if style in ("illustrated", "both"):
        jobs.append(("插画版", True))

    short = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1440}, device_scale_factor=2)
        for folder, illus in jobs:
            out = root / folder
            (out / "_html").mkdir(parents=True, exist_ok=True)
            for p in people:
                if only and p["id"] not in only:
                    continue
                bg = (root / "插画底图" / f"{p['id']}.png") if illus else plain_bg
                if not bg.exists():
                    print(f"{folder} 跳过 {p['id']}：没有 {bg.name}")
                    continue
                f = out / "_html" / f"{p['id']}.html"
                f.write_text(page(p, ev, root, bg, illus), encoding="utf-8")
                pg.goto(f.as_uri()); pg.wait_for_timeout(300)
                pg.screenshot(path=str(out / f"{p['id']}.png"))
                (s_lines, s_w), (q_lines, q_w) = pg.evaluate(MEASURE)
                bad = (s_lines > 1 and s_w < 0.5) or (q_lines > 1 and q_w < 0.5)
                if bad:
                    short.append(f"{folder}/{p['id']}：故事 {s_lines} 行末行 {s_w}，原话 {q_lines} 行末行 {q_w}")
                print(f"{folder} ok {p['id']}" + ("  <-- 末行太短" if bad else ""))
            sheet(sorted(out.glob("[0-9]*.png")), root / f"总览_{folder}.png")
        b.close()
    write_md(root, ev, people)
    print(f"话术：{root / '朋友圈话术.md'}")
    if short:
        print("\n末行不到半行，改 people.json 里的字（加一句或删几个字）再重跑：\n" + "\n".join(short))


if __name__ == "__main__":
    main()
