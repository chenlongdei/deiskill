#!/usr/bin/env python3
"""自检：Python、ffmpeg、Node/npx、HyperFrames CLI、Chrome、ElevenLabs key 和权限。
质量项（对标字体）缺了能跑，但成片会变差，默认也算不通过。
用法：python3 scripts/doctor.py [--lite]   --lite 只在用户明确同意这台电脑先出降级版时用
结果记在 ~/.deiskill/doctor/dei-shop-video.json，gate.py 出片前读。"""
import argparse, json, pathlib, shutil, subprocess, sys, urllib.request
from common import config, eleven_key, hf, SKILL
from media_kit import Doctor

ap = argparse.ArgumentParser()
ap.add_argument("--lite", action="store_true")
D = Doctor("dei-shop-video", ap.parse_args().lite)


def line(name, good, hint="", level="need"):
    D.line(name, good, hint, level)


def install_hint(pkg):
    if sys.platform == "darwin":
        return f"brew install {pkg}"
    if sys.platform.startswith("win"):
        return {"ffmpeg": "winget install Gyan.FFmpeg", "node": "winget install OpenJS.NodeJS.LTS"}.get(pkg, f"winget install {pkg}")
    return f"sudo apt install {pkg}"


line(f"Python {sys.version.split()[0]}", sys.version_info >= (3, 9), "需要 Python 3.9+")
line("ffmpeg / ffprobe", bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), install_hint("ffmpeg"))
line("Node.js / npx", bool(shutil.which("npx") or shutil.which("npx.cmd")), install_hint("node"))
if shutil.which("npx") or shutil.which("npx.cmd"):
    r = hf(["--version"], SKILL, capture=True)
    line("HyperFrames CLI " + (r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else ""), r.returncode == 0,
         "npx 第一次会自动下载 hyperframes；失败时检查网络，或运行 npx --yes hyperframes doctor")
key = eleven_key(required=False)
line("ElevenLabs key", bool(key), "config.json 填 elevenlabs_api_key 或设 ELEVENLABS_API_KEY；没有 key 只能用你自己录的配音")
if key:
    def get(url):
        req = urllib.request.Request(url, headers={"xi-api-key": key})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status
        except Exception as e:
            return getattr(e, "code", str(e))
    s = get("https://api.elevenlabs.io/v1/models")
    line("ElevenLabs 可用（模型列表）", s == 200, f"返回 {s}：key 无效或网络不通")
    s = get("https://api.elevenlabs.io/v1/shared-voices?page_size=1&language=zh")
    line("ElevenLabs 能搜音色（voices_read）", s == 200, "去 ElevenLabs → API Keys 给这个 key 勾上 Voices 读取；不勾也能配音，只是不能自动搜音色", level="optional")
c = config()
for k, what in (("font_caption", "字幕 / 花字：思源宋体 Heavy"), ("font_display", "大字：思源宋体 Heavy"), ("font_number", "数字：抖音美好体")):
    p = pathlib.Path(c.get(k) or "").expanduser()
    line(f"字体 {k}（{what}）" + ("（来自素材包）" if k in c.get("_from_kit", []) else ""), bool(c.get(k)) and p.is_file(),
         "插上素材包所在的盘；或 config.json 填字体文件路径。没有会退回系统字体，被用户评过「不合适」", level="quality")
print("\n当前配置：音色", c.get("voice_id"), "| 模型", c.get("tts_model"), "| HyperFrames", c.get("hyperframes_version"))
D.finish(c)
