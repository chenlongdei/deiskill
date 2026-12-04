#!/usr/bin/env python3
"""素材盘点：把 project.json 里每个素材文件夹的视频和照片过一遍，出「看得见、听得见」的清单，给分类和写方案用。

每条视频：时长、分辨率、横竖、帧率、有没有声音；三帧缩略图（拼成 work/inventory/<source>_NN.jpg 联系表）；
有人说话的转写（带素材内时间，找老师金句和学员原声）；说话人声音高低（男声约 85–180 Hz、女声约 165–300 Hz，
用来确认「这句是不是这个人说的」）；亮度抖动分（大屏、LED 灯在镜头里会频闪，分高的要肉眼看）。
结果：素材清单.md（人看）+ work/inventory.json（脚本用）。跑过的文件有缓存，加素材后再跑只处理新的。

用法：python3 scripts/inventory.py <工程> [--no-asr] [--asr-max 900] [--only cam]
"""
import argparse, json, pathlib, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project, resolve, probe, to16k, transcribe, VIDEO_EXT, IMAGE_EXT, fmt, run, config, expand

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--no-asr", action="store_true")
ap.add_argument("--asr-max", type=float, default=900, help="超过这么长的视频只转写前 N 秒")
ap.add_argument("--only", default="")
a = ap.parse_args()
d, proj = project(a.project)
out = d / "work/inventory"; out.mkdir(parents=True, exist_ok=True)
cache_p = d / "work/inventory.json"
cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.is_file() else {}
names = proj.get("asr_names", "")
# whisper 在几秒的嘈杂片段上常「听出」不存在的话：片尾套话、自己的提示词。这些直接丢掉
HALLU = ("简体中文普通话", "点赞", "订阅", "打赏", "字幕", "明镜", "栏目", "谢谢观看", "Amara")


def thumbs(f, dur, key):
    ims = []
    for i, r in enumerate((.15, .5, .85)):
        p = out / f"_{key}_{i}.jpg"
        if not p.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur * r:.2f}", "-i", str(f), "-frames:v", "1",
                            "-vf", "scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2", str(p)])
        if p.exists():
            ims.append(p)
    return ims


def flicker(f, dur):
    """取中间 2 秒，32×18 灰度逐帧平均亮度，二阶差分的波动（%）。镜头运动是慢变化，频闪是逐帧跳"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(dur / 2 - 1, 0):.2f}", "-t", "2", "-i", str(f),
                          "-vf", "scale=32:18,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.uint8)
    if len(x) < 576 * 10:
        return 0.0
    m = x[: len(x) // 576 * 576].reshape(-1, 576).mean(1)
    return round(float(np.std(np.diff(m, 2)) / (m.mean() + 1e-6) * 100), 2)


def pitch(wav, segs):
    """说话段的中位基频（Hz），简单自相关；只作参考，拿不准就听"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
    y = np.frombuffer(raw, np.float32)
    f0 = []
    for s, e, _ in segs:
        z = y[int(s * 16000):int(e * 16000)]
        for i in range(0, len(z) - 1024, 512):
            fr = z[i:i + 1024] * np.hanning(1024)
            if np.sqrt(np.mean(fr ** 2)) < .02:
                continue
            ac = np.correlate(fr, fr, "full")[1023:]
            lo, hi = 16000 // 400, 16000 // 70
            k = lo + int(np.argmax(ac[lo:hi]))
            if ac[k] > .3 * ac[0]:
                f0.append(16000 / k)
    return round(float(np.median(f0))) if len(f0) > 10 else None


items = []
for src, s in proj["sources"].items():
    if a.only and src != a.only:
        continue
    root = resolve(d, s["dir"])
    files = sorted(f for f in root.rglob("*") if f.is_file() and not f.name.startswith(".") and f.suffix.lower() in VIDEO_EXT | IMAGE_EXT)
    print(f"{src}：{root}，{len(files)} 个文件", flush=True)
    for f in files:
        key = f"{src}:{f.relative_to(root).as_posix()}"
        st = f.stat()
        c = cache.get(key)
        if c and c.get("size") == st.st_size and (c.get("asr_done") or a.no_asr or c["kind"] == "photo"):
            items.append(c); continue
        tag = f"{src}_{f.stem}".replace(" ", "_")
        if f.suffix.lower() in IMAGE_EXT:
            im = Image.open(f); im.thumbnail((320, 180)); bg = Image.new("RGB", (320, 180)); bg.paste(im, ((320 - im.width) // 2, (180 - im.height) // 2))
            p = out / f"_{tag}_0.jpg"; bg.save(p)
            c = dict(key=key, src=src, name=f.stem, file=str(f), kind="photo", size=st.st_size, w=Image.open(f).width, h=Image.open(f).height)
            items.append(c); cache[key] = c; continue
        pr = probe(f)
        c = dict(key=key, src=src, name=f.stem, file=str(f), kind="video", size=st.st_size, **pr)
        thumbs(f, pr["dur"], tag)
        c["flicker"] = flicker(f, pr["dur"])
        if pr["audio"] and not a.no_asr:
            wav = out / f"_{tag}.wav"
            to16k(f, wav, dur=min(pr["dur"], a.asr_max))
            segs = transcribe(wav, out / f"_{tag}", names)
            segs = [x for x in segs if not x[2].startswith("[") and len(x[2]) > 1 and not any(h in x[2] for h in HALLU)]
            c["speech"] = [[round(x[0], 2), round(x[1], 2), x[2]] for x in segs]
            c["f0"] = pitch(wav, segs) if segs else None
            c["asr_done"] = True
            wav.unlink(missing_ok=True)
        items.append(c); cache[key] = c
        print(f"  {f.name}  {fmt(pr['dur'])}  {pr['w']}×{pr['h']}  说话 {len(c.get('speech', []))} 段", flush=True)
        cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

# 联系表：每个 source 一组，每张 8 行，每行一条素材的三帧
font = None
for fp in [config().get("font_bold") or ""] + ["/System/Library/Fonts/PingFang.ttc", "C:/Windows/Fonts/msyh.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]:
    if fp and expand(fp).is_file():
        font = ImageFont.truetype(str(expand(fp)), 22); break
font = font or ImageFont.load_default()
sheets = []
by_src = {}
for c in items:
    by_src.setdefault(c["src"], []).append(c)
for src, lst in by_src.items():
    for n0 in range(0, len(lst), 8):
        rows = lst[n0:n0 + 8]
        sheet = Image.new("RGB", (220 + 3 * 330, len(rows) * 190 + 10), (16, 16, 16)); dr = ImageDraw.Draw(sheet)
        for r, c in enumerate(rows):
            tag = f"{src}_{c['name']}".replace(" ", "_")
            y = 10 + r * 190
            info = f"{c['name']}\n" + (f"{fmt(c['dur'])} {'竖' if c['h'] > c['w'] else '横'}" if c["kind"] == "video" else "照片")
            if c.get("speech"):
                info += f"\n说话 {len(c['speech'])} 段"
            if c.get("flicker", 0) > 1.5:
                info += "\n⚠ 亮度抖"
            dr.text((10, y + 10), info, fill=(230, 230, 230), font=font)
            for i in range(3):
                p = out / f"_{tag}_{i}.jpg"
                if p.exists():
                    sheet.paste(Image.open(p), (220 + i * 330, y))
        sp = out / f"{src}_{n0 // 8 + 1:02d}.jpg"; sheet.save(sp, quality=85); sheets.append(sp)

md = [f"# 素材清单（{len(items)} 个文件）", "",
      "联系表在 work/inventory/（每行一条素材的 15% / 50% / 85% 三帧），逐张看完再分类。",
      "转写只用来找原声，几秒的嘈杂片段转写常常不准；同名的 *_raw 和压缩版是同一条，用大的那个。",
      "声音高低：男声大约 85–180 Hz、女声大约 165–300 Hz，只作参考；用某句原声前回原片听，确认是谁说的。",
      "亮度抖 > 1.5 的可能拍到了 LED 大屏或灯的频闪，用之前看一眼；能不用就少用，用的话 source 开 deflicker。", ""]
for src, lst in by_src.items():
    md += [f"## {src}", "", "| 素材 | 时长 | 画面 | 说话 | 声音高低 | 亮度抖 |", "| --- | --- | --- | --- | --- | --- |"]
    for c in lst:
        if c["kind"] == "photo":
            md.append(f"| {c['name']} | 照片 | {c['w']}×{c['h']} | | | |"); continue
        sp = "；".join(x[2] for x in c.get("speech", []))[:60]
        md.append(f"| {c['name']} | {fmt(c['dur'])} | {c['w']}×{c['h']} {'竖' if c['h'] > c['w'] else '横'} | {sp} | {c.get('f0') or ''} | {c.get('flicker', '')} |")
    md.append("")
md += ["## 原声逐句（素材内秒数，live() 直接用）", ""]
for c in items:
    if c.get("speech"):
        md.append(f"### {c['src']}:{c['name']}")
        md += [f"- {x[0]:.2f}–{x[1]:.2f} {x[2]}" for x in c["speech"]]
        md.append("")
(d / "素材清单.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"素材清单.md 写好了；联系表 {len(sheets)} 张在 work/inventory/")
