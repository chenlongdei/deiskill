#!/usr/bin/env python3
"""自检：Python 包、ffmpeg、whisper.cpp 和模型、Node/npx（HyperFrames）、librosa、字体、ElevenLabs key、审片工具 agy。
质量项（字体、large 模型、配乐库、听审）缺了能跑，但成片会变差，默认也算不通过。
用法：python3 scripts/doctor.py [--lite]   --lite 只在用户明确同意这台电脑先出降级版时用
结果记在 ~/.deiskill/doctor/dei-event-recap.json，gate.py 出片前读。"""
import argparse, shutil, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import config, eleven_key, hf, SKILL, expand
from media_kit import Doctor

ap = argparse.ArgumentParser()
ap.add_argument("--lite", action="store_true")
D = Doctor("dei-event-recap", ap.parse_args().lite)
def line(name, good, hint="", need=True, level=None):
    D.line(name, good, hint, level or ("need" if need else "optional"))

mac, win = sys.platform == "darwin", sys.platform.startswith("win")
c = config()
line(f"Python {sys.version.split()[0]}", sys.version_info >= (3, 9), "需要 Python 3.9+")
for mod, pkg in (("numpy", "numpy"), ("PIL", "pillow")):
    try:
        __import__(mod); line(pkg, True)
    except ImportError:
        line(pkg, False, f"{sys.executable} -m pip install numpy pillow")
try:
    __import__("librosa"); line("librosa（量配乐拍点）", True)
except ImportError:
    line("librosa（量配乐拍点）", bool(shutil.which("uv")), f"{sys.executable} -m pip install librosa；或装 uv 后用 uv run --with librosa", need=False)
line("ffmpeg / ffprobe", bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),
     "brew install ffmpeg" if mac else ("winget install Gyan.FFmpeg" if win else "sudo apt install ffmpeg"))
wc = c.get("whisper_cli") or shutil.which("whisper-cli") or shutil.which("whisper-cli.exe")
line("whisper.cpp（whisper-cli）", bool(wc), "brew install whisper-cpp；Windows 从 github.com/ggml-org/whisper.cpp 的 Releases 下载")
m = expand(c.get("whisper_model") or "~/.cache/whisper-models/ggml-large-v3-turbo.bin")
line(f"whisper 模型 {m.name}", m.is_file(), "素材包「模型/」里有；或下载 ggml-large-v3-turbo.bin（约 1.6 GB），见 references/setup.md")
if m.is_file():
    line("whisper 模型是 large 档（原声逐句、成片核对靠它）", "large" in m.name and m.stat().st_size > 1_000_000_000,
         "换 ggml-large-v3-turbo.bin（素材包里有）", level="quality")
npx = shutil.which("npx") or shutil.which("npx.cmd")
line("Node.js / npx", bool(npx), "brew install node" if mac else ("winget install OpenJS.NodeJS.LTS" if win else "sudo apt install nodejs npm"))
if npx:
    r = hf(["--version"], SKILL, capture=True)
    line("HyperFrames CLI", r.returncode == 0, "npx 第一次会自动下载；失败时检查网络")
for k in ("font_bold", "font_black", "font_number", "font_serif", "font_title"):
    p = expand(c.get(k) or "")
    line(f"字体 {k}" + ("（来自素材包）" if k in c.get("_from_kit", []) else ""), bool(c.get(k)) and p.is_file(),
         "插上素材包所在的盘；或 config.json 填字体文件路径（见 references/setup.md）。没有字体标题和人名条会退回系统字体", level="quality")
lib = c.get("music_library")
line("配乐库", bool(lib) and expand(lib).is_dir(), "素材包里的「口播配乐」或用户自己的可商用库；没有就只能临时现挑", level="quality")
line("ElevenLabs key（旁白，中文母语音色）", bool(eleven_key(required=False)),
     "~/.config/elevenlabs/key 或 config.json；没有就只能不配旁白，或让用户自己录旁白放进 vo/（同名 wav + srt）", level="quality")
line("审片工具 agy（Gemini 看片听审）", bool(c.get("reviewer_cli") or shutil.which("agy")),
     "装 Antigravity CLI 并登录 Google。没有它，声音一高一低、话被掐断没人能听出来", level="quality")
D.finish(c)
