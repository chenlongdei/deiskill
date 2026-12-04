#!/usr/bin/env python3
"""看片听审：成片按 34 秒一段（前后重叠 2 秒）交给能直接看视频、听音频的模型（默认 Gemini，经 Antigravity CLI `agy`），
专查活动回顾片最常见的毛病。结果写进 审片意见_<版本>.md。每一条都要回素材核实再改（references/review.md），不照单全收。

用法：
  python3 scripts/review.py <工程> --video 成片/活动回顾_v1_16x9.mp4
  python3 scripts/review.py <工程> --video ... --range 40,75
上传前提：视频会发给 Google（用户自己的账号）。第一次用要先问用户；拍到的人、单位名称敏感的不审。
"""
import argparse, pathlib, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project, config, ffdur, fmt, die, resolve

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--video", required=True)
ap.add_argument("--range", default="")
ap.add_argument("--chunk", type=float, default=32)
a = ap.parse_args()
d, proj = project(a.project)
c = config()
agy = c.get("reviewer_cli") or shutil.which("agy")
if not agy:
    die("没有审片工具：装 Antigravity CLI（agy）并登录，或在 config.json 的 reviewer_cli 填路径（见 references/review.md）")
video = resolve(d, a.video)
total = ffdur(video)
lo, hi = (map(float, a.range.split(","))) if a.range else (0, total)
folder = d / "work/review"; folder.mkdir(parents=True, exist_ok=True)

PROMPT = """你是资深纪实短片剪辑师和审片人。这是一条活动回顾片（官方账号发布）的片段，对应成片 {a:.1f}–{b:.1f} 秒。
片子的结构：快切钩子（大字）→ 标题页 → 分场（旁白 + 现场原声 + 纯音乐空镜）→ 高潮混剪 → 学员 / 观众原声 → 片尾。
请真正观看并收听（包括音频），逐条指出：
1. 剪辑点与音画同步：画面里的人在说话却没有声音、或说话声配的是别人的画面；人还没说完话就切走 / 被掐断；
   旁白压在一个正在说话的人的近景上；切点没有落在音乐节拍上；同一镜头重复出现；
2. 声音：旁白和现场原声、不同人之间音量不一致；配乐盖住人声或太小太闷；现场声和旁白打架；字幕和原声说的不一样；
   一句话开头有残字、气口、杂音；
3. 画面：画面被拉伸变形；太暗、阴影太重；屏幕 / 灯频闪；大字或人名条挡脸、贴边、离说话人太远；字太小看不清；
4. 节奏与吸引力：哪里拖、哪里像流水账、哪里信息重复，开头能不能留住人。
每条写：成片时间（片段内秒数 + {a:.1f}）、问题、建议怎么改。没有问题就说没有。
片段开头结尾的截断是我切片造成的，不要报。最后一行说明你是直接理解了视频音频，还是用工具间接分析的。用中文，简短。"""

name = pathlib.Path(a.video).stem
notes = [f"# 审片意见（{name}，Gemini 经 agy）", "", "每条都要回素材核实再改（references/review.md）；片段边界的截断不算。", ""]
t = lo
while t < hi - 1:
    s, e = max(0, t - 1), min(hi, t + a.chunk + 1)
    clip = folder / f"片段_{int(s)}-{int(e)}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-to", str(e), "-i", str(video), "-vf", "scale=-2:720",
                    "-c:v", "libx264", "-crf", "24", "-c:a", "aac", str(clip)], check=True)
    print(f"审 {fmt(s)}–{fmt(e)} …", flush=True)
    r = subprocess.run([agy, "-p", f"请看 {clip.name}。" + PROMPT.format(a=s, b=e), "--print-timeout", c.get("reviewer_timeout", "900s")],
                       cwd=str(folder), capture_output=True, text=True, encoding="utf-8", errors="replace")
    notes += [f"## {fmt(s)}–{fmt(e)}", "", (r.stdout or r.stderr).strip(), ""]
    t += a.chunk
out = d / f"审片意见_{name}.md"
out.write_text("\n".join(notes) + "\n", encoding="utf-8")
print("写好了：", out)
