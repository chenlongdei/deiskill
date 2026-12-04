#!/usr/bin/env python3
"""3:4 封面（1080×1440）：上半亮色整块 + 黑色大标题（「3 个晚上 / 家门口学 AI」这种具体结果），
下半几条现场全景（每场一条，带编号、主题、日期地点），底部一行主办单位。按 project.json 的 cover 生成。

用法：python3 scripts/cover.py <工程> [--name 封面_3x4_v1]
帧来源写成 "cam:C9268@2.5"（素材 + 秒数，按 source 调色后抽帧）或图片路径。
选帧规则：用全景、人多、亮的现场，不用某个学员的正脸特写，不用闭眼、张嘴的瞬间（用户原话：「用人家女孩的不合适」「你截得人家丑图」）。
"""
import argparse, pathlib, re, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project, resolve, find_media, grade_filter, run, config, expand, die

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--name", default="封面_3x4_v1")
a = ap.parse_args()
d, proj = project(a.project)
C = proj.get("cover") or die("project.json 里没有 cover（见 templates/project.example.json）")
B = proj.get("brand", {})
cfg = config()
def font(key, size, fallback="font_black"):
    for k in (key, fallback, "font_bold"):
        p = expand(cfg.get(k) or "")
        if p and p.is_file():
            return ImageFont.truetype(str(p), size)
    for p in ("/System/Library/Fonts/PingFang.ttc", "C:/Windows/Fonts/msyhbd.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"):
        if pathlib.Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()
def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

W, H = 1080, 1440
ACC, INK = rgb(B.get("accent", "#C8FF2E")), rgb(B.get("ink", "#0B0C0A"))
im = Image.new("RGB", (W, H), INK); dr = ImageDraw.Draw(im)
f_t, f_n = font("font_title", 182), font("font_number", 250)
f_b, f_m, f_l, f_ln, f_s, f_f = font("font_black", 38), font("font_bold", 30), font("font_black", 44), font("font_number", 64), font("font_bold", 24), font("font_bold", 25)

TOPH = 650
dr.rectangle([0, 0, W, TOPH], fill=ACC)
dr.text((72, 66), C.get("kicker", B.get("series", "")), font=f_b, fill=INK)
dr.text((74, 118), C.get("kicker2", B.get("sub", "")), font=f_m, fill=INK)
dr.line([(72, 176), (W - 72, 176)], fill=INK, width=4)
lines = C["headline"]; hl = C.get("highlight", "")
y = 196
for li, text in enumerate(lines[:2]):
    x = 60
    m = re.match(r"^(\d+)\s*(.*)$", text)
    if m:   # 开头的数字用大号数字字体
        dr.text((x, y), m.group(1), font=f_n, fill=INK)
        x += dr.textlength(m.group(1), font=f_n) + 14; text = m.group(2); ty = y + 54
    else:
        ty = y + 38
    if hl and hl in text and li == len(lines[:2]) - 1:
        pre = text[:text.index(hl)].rstrip()
        dr.text((x, ty), pre, font=f_t, fill=INK); x += dr.textlength(pre, font=f_t)
        bw = dr.textlength(hl, font=f_t) + 44
        dr.rounded_rectangle([x + 16, ty + 22, x + 16 + bw, ty + 196], 20, fill=INK)
        dr.text((x + 38, ty), hl, font=f_t, fill=ACC)
    else:
        dr.text((x, ty), text, font=f_t, fill=INK)
    y += 234

work = d / "work/cover"; work.mkdir(parents=True, exist_ok=True)
def frame(spec, k):
    if "@" in spec and ":" in spec.split("@")[0] and not resolve(d, spec).is_file():
        ref, at = spec.rsplit("@", 1); src, name = ref.split(":", 1)
        f = find_media(d, proj, src, name); out = work / f"{k}.png"
        run(["ffmpeg", "-v", "error", "-y", "-ss", at, "-i", f, "-frames:v", "1", "-vf", grade_filter(d, proj, dict(src=src)), out])
        return out
    return resolve(d, spec)
rows = C.get("rows", [])
if rows:
    h = (H - TOPH - 10 - 70) // len(rows) - 10
    y = TOPH + 10
    for k, r in enumerate(rows):
        p = Image.open(frame(r["frame"], k)).convert("RGB"); pw, ph = p.size
        bh = int(pw * h / W)
        if bh > ph:
            bh = ph; bwid = int(ph * W / h); x0 = int(max(0, min(pw - bwid, r.get("cx", .5) * pw - bwid / 2))); box = (x0, 0, x0 + bwid, ph)
        else:
            y0 = int(max(0, min(ph - bh, r.get("cy", .5) * ph - bh / 2))); box = (0, y0, pw, y0 + bh)
        im.paste(ImageEnhance.Brightness(p.crop(box).resize((W, h), Image.LANCZOS)).enhance(r.get("bright", .9)), (0, y))
        lw = 300
        dr.rectangle([0, y + h - 96, lw + 40, y + h], fill=INK)
        dr.text((40, y + h - 92), r.get("n", ""), font=f_ln, fill=ACC)
        nx = 40 + dr.textlength(r.get("n", ""), font=f_ln) + 18
        dr.text((nx, y + h - 88), r.get("t", ""), font=f_l, fill=(255, 255, 255))
        dr.text((nx, y + h - 38), r.get("meta", ""), font=f_s, fill=(205, 210, 198))
        y += h + 10
if C.get("footer"):
    dr.text((72, H - 50), C["footer"], font=f_f, fill=(170, 175, 165))
out = d / "成片" / f"{a.name}.png"; out.parent.mkdir(exist_ok=True)
if out.exists():
    die(f"{out} 已存在：换名字")
im.save(out); print("封面 →", out)
