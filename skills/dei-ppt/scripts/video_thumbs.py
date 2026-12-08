#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给素材目录里的视频生成 PPT 封面图：assets/thumb_<文件名>.jpg（bw_kit.vid 会自动用上）。
用法：python3 video_thumbs.py <素材目录> <PPT/assets>
macOS 用 qlmanage 取首帧，不需要 ffmpeg；其他系统有 ffmpeg 就用 ffmpeg。"""
import os, sys, glob, shutil, subprocess, tempfile
from PIL import Image

def main(media, assets):
    os.makedirs(assets, exist_ok=True); tmp = tempfile.mkdtemp()
    for v in sorted(glob.glob(os.path.join(media, "*.mp4"))):
        name = os.path.splitext(os.path.basename(v))[0]; out = os.path.join(assets, f"thumb_{name}.jpg")
        if os.path.exists(out): continue
        png = None
        if sys.platform == "darwin":
            subprocess.run(["qlmanage", "-t", "-s", "1280", "-o", tmp, v], capture_output=True)
            png = os.path.join(tmp, os.path.basename(v) + ".png")
        elif shutil.which("ffmpeg"):
            png = os.path.join(tmp, name + ".png"); subprocess.run(["ffmpeg", "-y", "-ss", "1", "-i", v, "-frames:v", "1", png], capture_output=True)
        if png and os.path.exists(png):
            im = Image.open(png).convert("RGB"); im.thumbnail((960, 960)); im.save(out, quality=82); print("✓", out, im.size)
        else: print("✗ 取不到首帧：", v)

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
