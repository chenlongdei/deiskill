#!/usr/bin/env python3
"""自检：必需项（Python 包、ffmpeg、whisper.cpp、Node/npx）+ 质量项（字体、large 模型、配乐库、Gemini 听审）。
质量项缺了能跑，但剪出来是降级版（换电脑剪得差就是这么来的），默认也算不通过。

用法：python3 scripts/doctor.py          全部齐了才通过（退出码 0）；质量项缺 → 退出码 2
     python3 scripts/doctor.py --lite   用户明确同意这台电脑先出降级版时才用
结果记在 ~/.deiskill/doctor/dei-talking-head.json，new.py 和 gate.py 会读。
"""
import argparse, shutil, sys
from common import config, eleven_key, hf, SKILL, expand
from media_kit import Doctor

ap = argparse.ArgumentParser()
ap.add_argument("--lite", action="store_true")
a = ap.parse_args()
D = Doctor("dei-talking-head", a.lite)
line = D.line

mac, win = sys.platform == "darwin", sys.platform.startswith("win")
c = config()
line(f"Python {sys.version.split()[0]}", sys.version_info >= (3, 9), "需要 Python 3.9+")
for mod in ("jieba", "numpy", "soundfile"):
    try:
        __import__(mod); line(mod, True)
    except ImportError:
        line(mod, False, f"{sys.executable} -m pip install jieba numpy soundfile；系统 Python 不让装时用 uv：uv run --with jieba --with numpy --with soundfile python scripts/<脚本>.py ...（每台电脑同一种跑法）")
line("ffmpeg / ffprobe", bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),
     "brew install ffmpeg" if mac else ("winget install Gyan.FFmpeg" if win else "sudo apt install ffmpeg"))
wc = c.get("whisper_cli") or shutil.which("whisper-cli") or shutil.which("whisper-cli.exe")
line("whisper.cpp（whisper-cli）", bool(wc), "brew install whisper-cpp；Windows 从 github.com/ggml-org/whisper.cpp 的 Releases 下载")
m = expand(c.get("whisper_model") or "~/.cache/whisper-models/ggml-large-v3-turbo.bin")
line(f"whisper 模型 {m.name}", m.is_file(), "素材包「模型/」里有；或下载 ggml-large-v3-turbo.bin（约 1.6 GB），见 references/setup.md")
if m.is_file():
    line("whisper 模型是 large 档（刀口准不准全靠它）", "large" in m.name and m.stat().st_size > 1_000_000_000,
         "small / base 模型会漏字、时间戳飘，刀口核对就不可信；换 ggml-large-v3-turbo.bin（素材包里有）", level="quality")
npx = shutil.which("npx") or shutil.which("npx.cmd")
line("Node.js / npx", bool(npx), "brew install node" if mac else ("winget install OpenJS.NodeJS.LTS" if win else "sudo apt install nodejs npm"))
if npx:
    r = hf(["--version"], SKILL, capture=True)
    line("HyperFrames CLI（要联网，Codex 等沙箱里先放开网络）", r.returncode == 0,
         "npx 第一次会自动下载；失败时检查网络，Agent 在沙箱里跑就请用户允许联网")
for k in ("font_bold", "font_black", "font_number"):
    p = expand(c.get(k) or "")
    line(f"字体 {k}" + ("（来自素材包）" if k in c.get("_from_kit", []) else ""), bool(c.get(k)) and p.is_file(),
         "插上素材包所在的盘；或在 config.json 填字体文件路径（阿里巴巴普惠体 Bold / Black、抖音美好体）。没有字体会退回系统字体，字幕显得廉价", level="quality")
lib = c.get("bgm_library")
line("配乐库（测过大调、低频的推荐曲）", bool(lib) and expand(lib).is_dir(),
     "素材包里的「口播配乐」；没有就只能临时从 Mixkit 现挑，质量不稳", level="quality")
line("审片工具 agy（Gemini 听审）", bool(c.get("reviewer_cli") or shutil.which("agy")),
     "装 Antigravity CLI 并登录 Google。没有它，刀口卡顿、残音没人能听出来（Agent 只能抽帧和转写）", level="quality")
line("ElevenLabs key（生成音效）", bool(eleven_key(required=False)), "没有也行：sfx.py 自动用 Mixkit 免费可商用音效", level="optional")
D.finish(c)
