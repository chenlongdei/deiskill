#!/usr/bin/env python3
"""图形层 + 渲染：读 work/timeline.json，生成 HyperFrames 工程 hf_<h|v>/（画面 + 声音 + 字幕 + 标题图形），出关键帧或渲染成片。

用法：
  python3 scripts/overlay.py <工程> --format h --snap 3,20.5,61          出关键帧到 work/snap_h/，逐张看
  python3 scripts/overlay.py <工程> --format h --render 活动回顾_v1_16x9   渲染到 成片/<名字>.mp4（不覆盖已有文件）
  --format v：竖版 1080×1920 黑底，上标题、中间 3:4 画框、下字幕
风格：墨黑 + 一个亮色点缀（project.json 的 brand.accent），标题宋体、正文黑体；动画只用淡入、位移、字距收拢。
"""
import argparse, html, json, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import SKILL, project, config, expand, hf, die, FORMATS, lufs, ffdur, open_file

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--format", default="h", choices=["h", "v"])
ap.add_argument("--snap", default="")
ap.add_argument("--render", default="")
ap.add_argument("--open", action="store_true")
a = ap.parse_args()
d, proj = project(a.project)
W = d / "work"
TL = json.loads((W / "timeline.json").read_text(encoding="utf-8"))
TOTAL = TL["total"]
F = FORMATS[a.format]; V = a.format == "v"
B = dict(series="", sub="", tagline="", end_lines=[], credit="", accent="#C8FF2E", ink="#0B0C0A")
B.update(proj.get("brand", {}))
ACC, INK = B["accent"], B["ink"]
aroll = W / f"aroll_{a.format}.mp4"
for f in (aroll, W / "mix.wav"):
    if not f.is_file():
        die(f"没有 {f.name}：先跑 cut.py --format {a.format}")

HF = d / f"hf_{a.format}"
(HF / "assets/fonts").mkdir(parents=True, exist_ok=True)
for f in ("hyperframes.json", "package.json"):
    shutil.copy2(SKILL / "templates/hf" / f, HF / f)
(HF / "meta.json").write_text(json.dumps({"id": f"recap-{a.format}", "name": f"recap-{a.format}"}), encoding="utf-8")
c = config()
FONTS = {}
for key, fam, fn in (("font_bold", "PH700", "Bold"), ("font_black", "PH900", "Black"), ("font_number", "DY", "Number"), ("font_serif", "SR", "Serif")):
    p = expand(c.get(key) or "")
    if p and p.is_file():
        dst = f"{fn}{p.suffix.lower()}"
        shutil.copy2(p, HF / "assets/fonts" / dst)
        FONTS[fam] = dst
    else:
        print(f"⚪ 没配字体 {key}，用系统字体（换电脑会变样）")
for src, dst in ((aroll, "aroll.mp4"), (W / "mix.wav", "mix.wav")):
    t = HF / "assets" / dst
    if not t.exists() or t.stat().st_mtime < src.stat().st_mtime or t.stat().st_size != src.stat().st_size:
        shutil.copy2(src, t)

els, js = [], []
n = [0]
def nid(p):
    n[0] += 1
    return f"{p}{n[0]}"
def A(t, sel, frm, to, dur=.4, ease="power3.out"):
    js.append(f'tl.fromTo("{sel}",{json.dumps(frm)},{json.dumps({**to, "duration": dur, "ease": ease})},{max(t, 0):.3f});')
def T(t, sel, to, dur=.3, ease="power2.in"):
    js.append(f'tl.to("{sel}",{json.dumps({**to, "duration": dur, "ease": ease})},{max(t, 0):.3f});')
def esc(x):
    return html.escape(str(x))
def hi(text, word):
    t = esc(text)
    return t.replace(esc(word), f"<b>{esc(word)}</b>", 1) if word else t

full = []   # 标题页、片尾时间段：竖版顶部常驻标题让位
for g in TL["gfx"]:
    s, e, k = g["a"], g["b"], g["kind"]; i = nid("g")
    if k == "kinetic":
        els.append(f'<div id="{i}" class="kin"><div class="vig"></div><div class="kt">{hi(g["text"], g.get("hi", ""))}</div></div>')
        A(s, f"#{i}", {"opacity": 0}, {"opacity": 1}, .12, "none")
        A(s, f"#{i} .kt", {"opacity": 0, "y": 26, "letterSpacing": "0.35em"}, {"opacity": 1, "y": 0, "letterSpacing": "0.04em"}, .45)
        T(e - .14, f"#{i}", {"opacity": 0}, .14)
    elif k == "title":
        full.append((s, e))
        t3 = g.get("tagline", B["tagline"])
        els.append(f'<div id="{i}" class="ttl"><div class="t1">{esc(g.get("series", B["series"]))}</div><i class="ln"></i>'
                   f'<div class="t2">{esc(g.get("sub", B["sub"]))}</div>' + (f'<div class="t3">{esc(t3)}</div>' if t3 else "") + "</div>")
        A(s, f"#{i} .t1", {"opacity": 0, "y": 30, "letterSpacing": "0.25em"}, {"opacity": 1, "y": 0, "letterSpacing": "0.06em"}, .7)
        A(s + .45, f"#{i} .ln", {"scaleX": 0}, {"scaleX": 1}, .6, "power2.inOut")
        A(s + .7, f"#{i} .t2", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, .5)
        if t3:
            A(s + 2.2, f"#{i} .t3", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, .5)
        T(e - .3, f"#{i}", {"opacity": 0, "y": -20}, .3)
    elif k == "chapter":
        els.append(f'<div id="{i}" class="chp"><div class="shade"></div><div class="cn">{esc(g["n"])}</div><div class="cb">'
                   f'<div class="ct">{esc(g["title"])}</div><div class="cm">{esc(g.get("meta", ""))}</div></div></div>')
        A(s, f"#{i} .shade", {"opacity": 0}, {"opacity": 1}, .4, "none")
        A(s, f"#{i} .cn", {"opacity": 0, "x": -40}, {"opacity": 1, "x": 0}, .5)
        A(s + .15, f"#{i} .ct", {"opacity": 0, "x": -30}, {"opacity": 1, "x": 0}, .5)
        A(s + .35, f"#{i} .cm", {"opacity": 0}, {"opacity": 1}, .5, "none")
        T(e - .3, f"#{i}", {"opacity": 0}, .3)
    elif k in ("chips", "steps"):
        inner = "".join(f'<span class="chip" id="{i}c{j}">' + (f"<em>{j + 1}</em>" if k == "steps" else "") + f"{esc(x)}</span>"
                        for j, x in enumerate(g["items"]))
        els.append(f'<div id="{i}" class="chips">{inner}</div>')
        for j in range(len(g["items"])):
            A(s + j * (.4 if k == "steps" else .55), f"#{i}c{j}", {"opacity": 0, "y": 18}, {"opacity": 1, "y": 0}, .35)
        T(e - .25, f"#{i}", {"opacity": 0}, .25)
    elif k == "big":
        els.append(f'<div id="{i}" class="big"><div class="bn">{esc(g["num"])}</div><div class="bs">{esc(g.get("sub", ""))}</div></div>')
        A(s, f"#{i} .bn", {"opacity": 0, "scale": .7}, {"opacity": 1, "scale": 1}, .45, "back.out(1.6)")
        A(s + .2, f"#{i} .bs", {"opacity": 0}, {"opacity": 1}, .4, "none")
        T(e - .25, f"#{i}", {"opacity": 0}, .25)
    elif k == "speaker":
        # 人名条放在说话人的右侧 / 右下；横版给 x, y（画面像素），竖版给 vx, vy（3:4 画框内像素），没给就放画框右下
        if V:
            pos = f'left:{g["vx"]}px;top:{g["vy"]}px' if "vx" in g else "right:48px;bottom:150px"
        elif g.get("pos") == "lowleft":
            pos = "left:120px;top:820px"
        else:
            pos = f'left:{g["x"]}px;top:{g["y"]}px' if "x" in g else "right:140px;bottom:240px"
        els.append(f'<div id="{i}" class="spk" style="{pos}"><i></i><div><div class="sn">{esc(g["name"])}</div><div class="sr">{esc(g.get("role", ""))}</div></div></div>')
        A(s, f"#{i}", {"opacity": 0, "x": -24}, {"opacity": 1, "x": 0}, .45)
        T(e - .25, f"#{i}", {"opacity": 0}, .25)
    elif k == "end":
        full.append((s, e))
        lines = "<br>".join(esc(x) for x in g.get("lines", B["end_lines"]))
        credit = g.get("credit", B["credit"])
        els.append(f'<div id="{i}" class="end"><div class="e1">{esc(B["series"])}</div><i class="ln"></i><div class="e2">{esc(B["sub"])}</div>'
                   + (f'<div class="e3">{lines}</div>' if lines else "") + (f'<div class="e4">{esc(credit)}</div>' if credit else "") + "</div>")
        A(s + .1, f"#{i} .e1", {"opacity": 0, "y": 24}, {"opacity": 1, "y": 0}, .6)
        A(s + .4, f"#{i} .ln", {"scaleX": 0}, {"scaleX": 1}, .6, "power2.inOut")
        A(s + .6, f"#{i} .e2", {"opacity": 0}, {"opacity": 1}, .5, "none")
        A(s + 1.0, f"#{i} .e3", {"opacity": 0}, {"opacity": 1}, .6, "none")
        A(s + 1.6, f"#{i} .e4", {"opacity": 0}, {"opacity": 1}, .6, "none")
    else:
        die(f"不认识的图形 {k}")

caps = []
for cp in TL["caps"]:
    i = nid("c")
    caps.append(f'<div id="{i}" class="cap"><span>{esc(cp["text"])}</span></div>')
    js.append(f'tl.set("#{i}",{{visibility:"visible"}},{cp["start"]:.3f});tl.fromTo("#{i} span",{{opacity:0,y:8}},'
              f'{{opacity:1,y:0,duration:.16,ease:"power2.out"}},{cp["start"]:.3f});tl.set("#{i}",{{visibility:"hidden"}},{min(cp["end"], TOTAL - .05):.3f});')

head = ""
if V:   # 竖版顶部常驻标题，标题页和片尾时让位
    head = f'<div id="head"><div class="h1">{esc(B["series"])}</div><div class="h2">{esc(B["sub"])}</div></div>'
    A(0, "#head", {"opacity": 0}, {"opacity": 1}, .4, "none")
    for s, e in full:
        T(s, "#head", {"opacity": 0}, .3); A(e, "#head", {"opacity": 0}, {"opacity": 1}, .4, "none")

ff = "".join(f'@font-face{{font-family:"{fam}";src:url("assets/fonts/{fn}")}}' for fam, fn in FONTS.items())
BOLD, BLACK = '"PH700","PingFang SC","Microsoft YaHei",sans-serif', '"PH900","PH700","PingFang SC","Microsoft YaHei",sans-serif'
SERIF, NUM = '"SR","Songti SC","SimSun",serif', '"DY","PH900",sans-serif'
s_ = (lambda h, v: v if V else h)
CSS = f"""{ff}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{F['W']}px;height:{F['H']}px;overflow:hidden;background:#000}}
#aroll{{position:absolute;left:{F['fx']}px;top:{F['fy']}px;width:{F['fw']}px;height:{F['fh']}px;object-fit:cover}}
#fr{{position:absolute;left:{F['fx']}px;top:{F['fy']}px;width:{F['fw']}px;height:{F['fh']}px;overflow:hidden;font-family:{BOLD};color:#fff;z-index:5}}
#cv{{position:absolute;inset:0;font-family:{BOLD};color:#fff;z-index:6;pointer-events:none}}
b{{font-weight:400}}
.kin{{position:absolute;inset:0;opacity:0;display:flex;align-items:flex-end;justify-content:center;padding:0 40px {s_(150, 120)}px}}
.kin .vig{{position:absolute;left:0;right:0;bottom:0;height:{s_(400, 520)}px;background:linear-gradient(0deg,rgba(0,0,0,.38),rgba(0,0,0,0))}}
.kt{{position:relative;font-family:{SERIF};font-size:{s_(104, 58)}px;line-height:1.25;letter-spacing:.04em;text-align:center;text-shadow:0 6px 40px rgba(0,0,0,.55);white-space:nowrap}}
.kt b{{color:{ACC}}}
.ttl{{background:radial-gradient(ellipse at center,rgba(0,0,0,.28),rgba(0,0,0,0) 70%)}}
.ttl,.end{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px;text-align:center;padding:0 40px}}
.t1,.e1{{font-family:{SERIF};font-size:{s_(104, 68)}px;letter-spacing:.06em;line-height:1.2;text-shadow:0 6px 40px rgba(0,0,0,.6)}}
.ln{{display:block;width:{s_(420, 300)}px;height:3px;background:{ACC};transform-origin:50% 50%}}
.t2,.e2{{font-size:{s_(40, 32)}px;font-family:{BOLD};color:{ACC};letter-spacing:.3em}}
.t3{{font-size:{s_(38, 30)}px;letter-spacing:.08em;margin-top:28px;opacity:0;text-shadow:0 3px 14px rgba(0,0,0,.7)}}
.e3{{font-size:{s_(30, 26)}px;color:#cfd2c8;line-height:1.8;margin-top:34px;opacity:0}}
.e4{{font-size:{s_(24, 22)}px;color:#8f9389;letter-spacing:.06em;margin-top:26px;opacity:0}}
.chp{{position:absolute;inset:0}}
.chp .shade{{position:absolute;left:0;right:0;bottom:0;height:{s_(440, 560)}px;background:linear-gradient(0deg,rgba(0,0,0,.45),rgba(0,0,0,0))}}
.chp .cn{{position:absolute;left:{s_(110, 48)}px;bottom:{s_(150, 150)}px;font-family:{NUM};font-size:{s_(190, 130)}px;line-height:1;color:{ACC}}}
.chp .cb{{position:absolute;left:{s_(350, 220)}px;right:{s_('auto', '40px')};bottom:{s_(168, 162)}px;display:flex;flex-direction:column;gap:12px}}
.chp .ct{{font-family:{SERIF};font-size:{s_(84, 60)}px;line-height:1}} .chp .cm{{font-size:{s_(32, 22)}px;line-height:1.4;color:#dfe2d8;letter-spacing:.04em}}
.chips{{position:absolute;left:{s_(120, 40)}px;right:{s_('auto', '40px')};top:{s_(56, 40)}px;display:flex;flex-wrap:wrap;gap:{s_(18, 14)}px}}
.chip{{display:flex;align-items:center;gap:12px;font-size:{s_(38, 30)}px;padding:{s_('12px 26px', '10px 22px')};border:2px solid {ACC};border-radius:999px;background:rgba(0,0,0,.55);opacity:0}}
.chip em{{font-style:normal;font-family:{NUM};color:{INK};background:{ACC};width:{s_(44, 38)}px;height:{s_(44, 38)}px;border-radius:22px;display:flex;align-items:center;justify-content:center;font-size:{s_(30, 26)}px}}
.big{{position:absolute;right:{s_(120, 48)}px;top:{s_(110, 60)}px;display:flex;flex-direction:column;align-items:flex-end;gap:6px}}
.big .bn{{font-family:{NUM};font-size:{s_(200, 150)}px;line-height:1;color:{ACC};text-shadow:0 6px 30px rgba(0,0,0,.5)}} .big .bs{{font-size:{s_(38, 30)}px;text-shadow:0 3px 14px rgba(0,0,0,.7)}}
.spk{{position:absolute;display:flex;gap:16px;align-items:stretch;opacity:0}}
.spk i{{width:6px;background:{ACC};border-radius:3px}}
.spk .sn{{font-size:{s_(46, 40)}px;font-family:{BLACK};line-height:1.15;text-shadow:0 3px 14px rgba(0,0,0,.75)}} .spk .sr{{font-size:{s_(28, 24)}px;color:#e6e8df;text-shadow:0 3px 12px rgba(0,0,0,.8)}}
.cap{{position:absolute;left:0;right:0;top:{s_(950, F['fy'] + F['fh'] + 70)}px;text-align:center;visibility:hidden;padding:0 40px}}
.cap span{{display:inline-block;font-size:{s_(48, 46)}px;letter-spacing:.03em;line-height:1.3;text-shadow:0 2px 4px rgba(0,0,0,.8),0 0 24px rgba(0,0,0,.55)}}
#head{{position:absolute;left:0;right:0;top:0;height:{F['fy']}px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;opacity:0}}
#head .h1{{font-family:{SERIF};font-size:50px;letter-spacing:.06em}} #head .h2{{font-size:24px;color:{ACC};letter-spacing:.3em}}
"""
(HF / "index.html").write_text(f'''<!doctype html>
<html lang="zh-CN" data-resolution="{'portrait' if V else 'landscape'}">
<head><meta charset="UTF-8" /><meta name="viewport" content="width={F['W']}, height={F['H']}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{CSS}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{F['W']}" data-height="{F['H']}">
<video id="aroll" class="clip" src="assets/aroll.mp4" muted playsinline data-start="0" data-duration="{TOTAL}" data-track-index="0"></video>
<div id="fr">{"".join(els)}</div>
<div id="cv">{head}{"".join(caps)}</div>
<audio id="mix" class="clip" src="assets/mix.wav" data-start="0" data-duration="{TOTAL}" data-track-index="3" data-volume="1"></audio>
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
tl.set({{}},{{}},{TOTAL});
window.__timelines["main"] = tl;
</script></body></html>
''', encoding="utf-8")
print(f"hf_{a.format} 生成：图形 {len(TL['gfx'])}，字幕 {len(TL['caps'])}")

if a.snap:
    out = W / f"snap_{a.format}"
    r = hf(["snapshot", "--at", a.snap, "--no-end", "-o", str(out)], HF, capture=True)
    print((r.stdout or "")[-500:], (r.stderr or "")[-500:])
    print("关键帧 →", out)
if a.render:
    from gate import check
    bad = [(n, h) for n, ok, h in check(d, proj, a.format) if not ok]
    if bad:
        die("出片闸门没过，先补齐（python3 scripts/gate.py <工程> 看详情）：\n" + "\n".join(f"  ❌ {n} → {h}" for n, h in bad))
    out = d / "成片" / f"{a.render}.mp4"; out.parent.mkdir(exist_ok=True)
    if out.exists():
        die(f"{out} 已存在：换版本号，不覆盖旧版")
    r = hf(["render", "--quality", "delivery", "--output", str(out)], HF)
    if r.returncode or not out.is_file():
        die("渲染失败，看上面的报错")
    print(f"成片 {out}  时长 {ffdur(out):.2f}s  响度 {lufs(out)} LUFS")
    if a.open:
        open_file(out)
