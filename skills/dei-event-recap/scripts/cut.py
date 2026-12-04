#!/usr/bin/env python3
"""执行工程里的 edit.py：出时间线（含检查）→ 剪画面（每个镜头单独渲染、补帧、核对帧数）→ 混声音（旁白 / 原声按 LUFS 统一，
现场环境声垫底，配乐说话时闪避）。

用法：
  python3 scripts/cut.py <工程> --plan            只出时间线和检查（几秒钟，改 edit.py 时反复跑这个）
  python3 scripts/cut.py <工程>                   横版画面 + 声音
  python3 scripts/cut.py <工程> --format v        竖版画面（3:4 画框）；声音和横版共用
  python3 scripts/cut.py <工程> --format hv       两版画面都出
  --no-audio / --no-video                          只出一半
产出：work/timeline.json、时间线.md、work/aroll_<h|v>.mp4、work/mix.wav、work/人声响度.txt
"""
import argparse, json, pathlib, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import grade_filter, project, resolve, find_media, probe, crop_expr, run, lufs, count_frames, fmt, die, FORMATS, read_srt
import recap

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--plan", action="store_true")
ap.add_argument("--format", default="h")
ap.add_argument("--no-audio", action="store_true")
ap.add_argument("--no-video", action="store_true")
a = ap.parse_args()
d, proj = project(a.project)
W = d / "work"; W.mkdir(exist_ok=True)
FPS = int(proj.get("fps", 30))
AU = dict(speech_lufs=-19.0, final_lufs=-13.0, duck_music_db=-16.0, duck_room_db=-14.0, music_rms_db=-17.0, room_rms_db=-29.0)
AU.update(proj.get("audio", {}))

# ================= 1 时间线 =================
beats_json = W / "beats.json"
if not beats_json.is_file():
    die("没有 work/beats.json：先跑 beats.py 量配乐的拍点")
recap._init(d, proj, beats_json)
code = (d / "edit.py").read_text(encoding="utf-8")
g = {"__name__": "__edit__"}
exec(compile("from recap import *\n" + code, str(d / "edit.py"), "exec"), g)
S = recap.S
TOTAL = round(S["t"], 2)
shots = S["shots"] + [[TOTAL, None]]
caps = sorted(S["caps"], key=lambda c: c["start"])
for x in S["audio"]:
    if x["kind"] == "live" and x.get("target") is None:
        x["target"] = AU["speech_lufs"]
tl = dict(total=TOTAL, shots=shots, audio=S["audio"], caps=caps, gfx=S["gfx"], bar=4 * S["per"], fps=FPS)
(W / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")

warn = []
iv = sorted((x["at"], x["at"] + (x["dur"] if x["kind"] == "vo" else x["b"] - x["a"]), x.get("k") or x["name"]) for x in S["audio"])
for p, q in zip(iv, iv[1:]):
    if q[0] < p[1] + .2:
        warn.append(f"人声重叠 / 太挤：{p[2]} 到 {fmt(p[1])}，{q[2]} 从 {fmt(q[0])} 开始")
for (t0, sp), (t1, _) in zip(shots, shots[1:]):
    if t1 - t0 < .4:
        warn.append(f"镜头太短 {t1 - t0:.2f}s @ {fmt(t0)}")
    if sp["t"] == "video":
        f = find_media(d, proj, sp["src"], sp["name"])
        pr = probe(f)
        need = sp["at"] + (t1 - t0) * sp.get("speed", 1)
        if need > pr["dur"] + .05:
            warn.append(f"{sp['name']} 只有 {pr['dur']:.1f}s，镜头要到 {need:.1f}s（会定格补帧）@ {fmt(t0)}")
    elif sp["t"] in ("photo", "page") and not resolve(d, sp["path"]).is_file():
        warn.append(f"找不到图片 {sp['path']}")
for x in S["audio"]:
    if x["kind"] == "live":
        pr = probe(find_media(d, proj, x["src"], x["name"]))
        if not pr["audio"]:
            warn.append(f"{x['name']} 没有音轨")
        if x["b"] > pr["dur"]:
            warn.append(f"{x['name']} 原声到 {x['b']}s，素材只有 {pr['dur']:.1f}s")

# 人看的时间线
rows = ["# 时间线（cut.py 生成，别手改；改 edit.py）", "", f"总长 {fmt(TOTAL)}，{len(shots) - 1} 个镜头，一小节 {4 * S['per']:.2f} 秒", "",
        "| 成片 | 长 | 画面 | 声音 / 字幕 |", "| --- | --- | --- | --- |"]
for (t0, sp), (t1, _) in zip(shots, shots[1:]):
    pic = {"video": lambda s: f"{s['src']}:{s['name']} @{s['at']:.1f}", "photo": lambda s: "照片 " + pathlib.Path(s["path"]).name,
           "page": lambda s: "课件 " + pathlib.Path(s["path"]).name, "black": lambda s: "黑场"}[sp["t"]](sp)
    snd = [f"旁白 {x['k']}" if x["kind"] == "vo" else f"原声 {x['name']}" for x in S["audio"] if t0 - .01 <= x["at"] < t1 - .01]
    cap = [c["text"] for c in caps if t0 - .01 <= c["start"] < t1 - .01]
    rows.append(f"| {fmt(t0)} | {t1 - t0:.1f} | {pic} | {'；'.join(snd + cap)} |")
if S["notes"]:
    rows += ["", "## 为什么这么剪", ""] + [f"- {n}" for n in S["notes"]]
(d / "时间线.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
print(f"时间线：总长 {fmt(TOTAL)}，镜头 {len(shots) - 1}，人声 {len(S['audio'])} 段，字幕 {len(caps)} 条，图形 {len(S['gfx'])} 个 → 时间线.md")
for w in warn:
    print("⚠", w)
(d / "work").mkdir(exist_ok=True)
(d / "work/plan_check.json").write_text(json.dumps({"warn": warn, "format": a.format}, ensure_ascii=False), encoding="utf-8")
if a.plan:
    sys.exit()


# ================= 2 画面 =================
def zoom(z, N, w, h):
    if z == "in":
        return f"zoompan=z='1+0.05*on/{N}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={FPS}"
    if z == "out":
        return f"zoompan=z='1.05-0.05*on/{N}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={FPS}"
    return None


def still(sp, out, fw, fh):
    src = resolve(d, sp["path"])
    if sp["t"] == "photo":
        im = Image.open(src).convert("RGB")
        w0, h0 = im.size
        c = crop_expr(w0, h0, fw, fh, sp.get("cx", .5), sp.get("cy", .5)).split("=")[1].split(":")
        cw, ch, x, y = map(int, c)
        im.crop((x, y, x + cw, y + ch)).resize((fw * 2, fh * 2), Image.LANCZOS).save(out)
        return
    W2, H2 = fw * 2, fh * 2
    pg = Image.open(src).convert("RGB")
    pw = int(W2 * (.66 if fw > fh else .86)); ph = int(pw * pg.height / pg.width)
    if ph > H2 * .8:
        ph = int(H2 * .8); pw = int(ph * pg.width / pg.height)
    pg = pg.resize((pw, ph), Image.LANCZOS)
    bg = Image.new("RGB", (W2, H2), (8, 9, 8))
    x0, y0 = (W2 - pw) // 2, (H2 - ph) // 2 + H2 // 40
    sh = Image.new("L", (W2, H2), 0); ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 30, x0 + pw, y0 + ph + 30], 40, fill=150)
    bg.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(50)))
    m = Image.new("L", (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], 36, fill=255)
    bg.paste(pg, (x0, y0), m); bg.save(out)


def grade(sp):
    return grade_filter(d, proj, sp)


def picture(fmt_key):
    F = FORMATS[fmt_key]; fw, fh = F["fw"], F["fh"]
    seg = W / f"seg_{fmt_key}"; seg.mkdir(exist_ok=True)
    outs = []
    for k, ((t0, sp), (t1, _)) in enumerate(zip(shots, shots[1:])):
        N = round(t1 * FPS) - round(t0 * FPS); out = seg / f"{k:03d}.mp4"; outs.append((out, N))
        enc = ["-frames:v", N, "-an", "-c:v", "libx264", "-crf", "15", "-preset", "fast", "-r", FPS, "-pix_fmt", "yuv420p", out]
        z = zoom(sp.get("z"), N, fw, fh)
        if sp["t"] == "black":
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={fw}x{fh}:r={FPS}", *enc])
        elif sp["t"] in ("photo", "page"):
            png = seg / f"{k:03d}.png"; still(sp, png, fw, fh)
            run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", FPS, "-i", png, "-vf", z or f"scale={fw}:{fh}", *enc])
        else:
            f = find_media(d, proj, sp["src"], sp["name"]); pr = probe(f); spd = sp.get("speed", 1)
            vf = grade(sp)
            if spd != 1:
                vf += f",setpts={1 / spd}*PTS"
            vf += f",fps={FPS},tpad=stop_mode=clone:stop_duration=30,{crop_expr(pr['w'], pr['h'], fw, fh, sp.get('cx', .5), sp.get('cy', .5))}"
            vf += f",scale={fw * 2}:{fh * 2}:flags=lanczos,{z}" if z else f",scale={fw}:{fh}:flags=lanczos"
            if sp.get("dim"):
                vf += f",eq=brightness=-{sp['dim'] * .25:.2f}:saturation=.8"
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(sp['at'], 0):.3f}", "-t", f"{(t1 - t0) * spd + .6:.3f}", "-i", f, "-vf", vf, *enc])
        print(f"  [{fmt_key}] {k:03d} {fmt(t0)} {sp.get('name') or sp['t']}", flush=True)
    for k, (o, N) in enumerate(outs):
        got = count_frames(o)
        if got != N:
            die(f"镜头 {k} 帧数 {got} ≠ {N}（画面会和声音错位）")
    (seg / "list.txt").write_text("".join(f"file '{o.as_posix()}'\n" for o, _ in outs), encoding="utf-8")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", seg / "list.txt", "-c", "copy", W / f"aroll_{fmt_key}.mp4"])
    print(f"画面 {fmt_key} 完成，帧数全部对齐 → work/aroll_{fmt_key}.mp4")


if not a.no_video:
    for k in a.format:
        if k not in FORMATS:
            die(f"--format 只认 h / v / hv")
        picture(k)

# ================= 3 声音 =================
if a.no_audio:
    sys.exit()
CHAIN = ("highpass=f=90,afftdn=nr=10:nf=-50:tn=1,equalizer=f=280:t=q:w=1.2:g=-2.5,equalizer=f=3800:t=q:w=0.9:g=3,"
         "deesser=i=0.3,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:knee=4")
SR = 48000; Nn = int(TOTAL * SR) + SR


def norm(raw, out, target):
    """按实测 LUFS 加固定增益，迭代到 ±0.4 LU；单遍 loudnorm 对几秒的短句不准"""
    g = target - (lufs(raw) or target)
    for _ in range(4):
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"volume={g:.2f}dB,alimiter=limit=0.89:attack=2:release=40:level=false", out])
        dlt = target - (lufs(out) or target)
        if abs(dlt) < .4:
            break
        g += dlt
    return lufs(out)


def load(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def place(buf, x, at):
    i = max(int(at * SR), 0); n = min(len(x), len(buf) - i)
    if n > 0:
        buf[i:i + n] += x[:n]


speech = np.zeros(Nn, np.float32); amb = np.zeros(Nn, np.float32)
rep = []
for k, x in enumerate(S["audio"]):
    raw = W / f"voice_{k:02d}_raw.wav"; out = W / f"voice_{k:02d}.wav"
    if x["kind"] == "vo":
        run(["ffmpeg", "-v", "error", "-y", "-i", d / "vo" / f"{x['k']}.wav", "-ac", 1, "-ar", SR, raw]); at = x["at"]; target = AU["speech_lufs"]
    else:
        f = find_media(d, proj, x["src"], x["name"]); dd = x["b"] - x["a"] + .12
        # 机头麦本来就响：不加固定增益（+12 dB 会削波成噪音），响度交给 LUFS 校准
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(x['a'] - .04, 0):.3f}", "-t", f"{dd:.3f}", "-i", f,
             "-af", f"pan=mono|c0=0.5*c0+0.5*c1,{CHAIN},afade=t=in:d=0.04,afade=t=out:st={dd - .1:.3f}:d=0.1", "-ar", SR, raw])
        at = x["at"] - .04; target = x["target"]
    got = norm(raw, out, target)
    rep.append(f"{x.get('k') or x['name']:10s} {got:6.1f} LUFS（目标 {target}）")
    place(speech, load(out), at)

spoken = {(x["src"], x["name"]) for x in S["audio"] if x["kind"] == "live"}
for (t0, sp), (t1, _) in zip(shots, shots[1:]):
    if not sp or sp["t"] != "video" or sp.get("speed", 1) != 1 or (sp["src"], sp["name"]) in spoken or sp.get("room", 1) <= 0:
        continue
    f = find_media(d, proj, sp["src"], sp["name"])
    if not probe(f)["audio"]:
        continue
    dd = t1 - t0; tmp = W / "_room.wav"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(sp['at'], 0):.3f}", "-t", f"{dd:.3f}", "-i", f,
         "-af", f"pan=mono|c0=0.5*c0+0.5*c1,highpass=f=150,afade=t=in:d=0.08,afade=t=out:st={max(dd - .12, 0):.3f}:d=0.12", "-ar", SR, tmp])
    y = load(tmp); rms = np.sqrt(np.mean(y ** 2)) + 1e-9
    place(amb, y * (10 ** (AU["room_rms_db"] / 20) / rms) * sp.get("room", 1), t0)

music = resolve(d, proj["music"]["file"])
mus = load(music)[int(S["first"] * SR):][:Nn]
if len(mus) < Nn:
    print(f"⚠ 配乐比成片短 {(Nn - len(mus)) / SR:.1f} 秒，结尾会没音乐")
    mus = np.concatenate([mus, np.zeros(Nn - len(mus), np.float32)])
hop = SR // 20
env = np.sqrt(np.convolve(speech ** 2, np.ones(hop) / hop, "same"))[::hop]
talk = np.convolve((env > 10 ** (-40 / 20)).astype(float), np.ones(9), "same") > 0
gdb = np.where(talk, AU["duck_music_db"], 0.0)
gdb = np.convolve(np.pad(gdb, 8, mode="edge"), np.ones(17) / 17, "valid")
tt = np.arange(Nn) / SR; tg = np.arange(len(gdb)) / 20
gm = 10 ** (np.interp(tt, tg, gdb) / 20)
gr = 10 ** (np.interp(tt, tg, np.where(gdb < -1, AU["duck_room_db"], 0.0)) / 20)
m_rms = np.sqrt(np.mean(mus[: int(60 * SR)] ** 2)) + 1e-9
mus = mus * (10 ** (AU["music_rms_db"] / 20) / m_rms)
fade = np.clip((TOTAL - tt) / 2.5, 0, 1)
mix = speech + amb * gr + mus * gm * fade
mix = mix / max(np.abs(mix).max(), 1) * .95
with wave.open(str(W / "mix_raw.wav"), "wb") as wv:
    wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(SR)
    wv.writeframes((np.clip(mix[:int(TOTAL * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
run(["ffmpeg", "-v", "error", "-y", "-i", W / "mix_raw.wav", "-af",
     f"acompressor=threshold=-16dB:ratio=2:attack=10:release=200,loudnorm=I={AU['final_lufs']}:TP=-1.2:LRA=9", "-ar", SR, "-ac", 2, W / "mix.wav"])
(W / "人声响度.txt").write_text("\n".join(rep) + "\n", encoding="utf-8")
print("声音完成 → work/mix.wav；人声响度：\n" + "\n".join(rep))
