#!/usr/bin/env python3
"""成片核对（交付前必跑）：时长、分辨率、整体响度；每段人声（旁白 / 原声）在成片里转写一遍，和该出的字幕并排，
查读错字、被掐断、声音没进来；再按时间线抽每段人声开头的一帧，看画面里是不是该出现的人。

用法：python3 scripts/verify.py <工程> --video 成片/活动回顾_v1_16x9.mp4
产出：work/verify/（抽帧）和 成片核对_<版本>.md
"""
import argparse, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project, resolve, ffdur, lufs, probe, to16k, transcribe, fmt, run

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--video", required=True)
a = ap.parse_args()
d, proj = project(a.project)
video = resolve(d, a.video)
TL = json.loads((d / "work/timeline.json").read_text(encoding="utf-8"))
out = d / "work/verify"; out.mkdir(parents=True, exist_ok=True)
pr = probe(video); dur = ffdur(video); L = lufs(video)
md = [f"# 成片核对（{video.name}）", "", f"- 时长 {dur:.2f}s（时间线 {TL['total']}s）  分辨率 {pr['w']}×{pr['h']}  响度 {L} LUFS", ""]
if abs(dur - TL["total"]) > .2:
    md.append(f"- ⚠ 时长和时间线差 {dur - TL['total']:.2f}s")
md += ["| 成片 | 人声 | 该出的字幕 | 成片里听到的 |", "| --- | --- | --- | --- |"]
for k, x in enumerate(TL["audio"]):
    s = x["at"]; e = s + (x["dur"] if x["kind"] == "vo" else x["b"] - x["a"])
    wav = out / f"_{k:02d}.wav"
    to16k(video, wav, ss=max(s - .1, 0), dur=e - s + .3)
    heard = "".join(t for _, _, t in transcribe(wav, out / f"_{k:02d}"))
    want = "".join(c["text"] for c in TL["caps"] if s - .2 <= c["start"] < e + .1)
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s + .3:.2f}", "-i", video, "-frames:v", "1", "-vf", "scale=640:-2", out / f"{k:02d}_{s:.1f}.jpg"])
    who = f"旁白 {x['k']}" if x["kind"] == "vo" else f"原声 {x['name']}"
    md.append(f"| {fmt(s)} | {who} | {want or '（无字幕）'} | {heard} |")
    wav.unlink(missing_ok=True)
md += ["", "抽帧在 work/verify/：原声那几张，画面里应该是说话的人（onscreen）或现场（offscreen 的设计）。"]
p = d / f"成片核对_{video.stem}.md"
p.write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md[:4])); print("写好了：", p)
