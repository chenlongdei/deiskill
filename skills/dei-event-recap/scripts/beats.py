#!/usr/bin/env python3
"""量配乐的拍点：BPM、每一拍、强拍（4 拍一组里重音最大的相位），写进 work/beats.json，cut.py 按它把镜头切在拍点上。
同时打印每 4 秒的响度，方便挑「从哪里开始最有劲」。

用法：python3 scripts/beats.py <工程>                 读 project.json 的 music.file
     python3 scripts/beats.py <工程> --file 曲子.mp3    换曲子（会写回 project.json）
需要 librosa：pip install librosa；不想装进系统 Python 可以 `uv run --with librosa --with numpy python scripts/beats.py <工程>`
"""
import argparse, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project, save_project, resolve, die

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--file", default="")
a = ap.parse_args()
d, proj = project(a.project)
if a.file:
    proj.setdefault("music", {})["file"] = a.file
    proj["music"]["first_beat"] = None
    save_project(d, proj)
f = resolve(d, proj.get("music", {}).get("file"))
if not f or not f.is_file():
    die(f"找不到配乐 {f}：在 project.json 的 music.file 填路径")
try:
    import librosa, numpy as np
except ImportError:
    die("缺 librosa：pip install librosa，或 uv run --with librosa --with numpy python scripts/beats.py <工程>")
y, sr = librosa.load(str(f), sr=22050)
tempo, b = librosa.beat.beat_track(y=y, sr=sr)
bt = librosa.frames_to_time(b, sr=sr)
oenv = librosa.onset.onset_strength(y=y, sr=sr)
ph = int(np.argmax([oenv[b[i::4]].mean() for i in range(4)]))
down = bt[ph::4]
tempo = float(np.atleast_1d(tempo)[0])
out = dict(file=str(f), tempo=round(tempo, 2), beats=[round(float(x), 3) for x in bt], down=[round(float(x), 3) for x in down],
           first=round(float(down[0]), 3))
(d / "work").mkdir(exist_ok=True)
(d / "work/beats.json").write_text(json.dumps(out), encoding="utf-8")
rms = librosa.feature.rms(y=y)[0]; t = librosa.frames_to_time(np.arange(len(rms)), sr=sr)
print(f"{f.name}：{tempo:.1f} BPM，一小节 {4 * 60 / tempo:.2f} 秒，第一个强拍 {out['first']} 秒（成片 0 秒对齐这里）")
print("每 4 秒响度 dB：" + " ".join(f"{s}s:{20 * np.log10(rms[(t >= s) & (t < s + 4)].mean() + 1e-9):.0f}" for s in range(0, int(len(y) / sr), 4)))
print("想从更有劲的地方开始：把 project.json 的 music.first_beat 改成 down 里的某个强拍")
