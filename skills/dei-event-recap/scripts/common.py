"""dei-event-recap 各脚本共用：配置、工程读写、素材查找与探测、ffmpeg / whisper / HyperFrames 调用、响度、UTF-8 输出。"""
import json, os, pathlib, re, shutil, subprocess, sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
HF_VERSION_DEFAULT = "0.9.85"
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mts", ".mxf", ".avi", ".mkv"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"}

if os.environ.get("PYTHONUTF8") != "1":
    os.environ["PYTHONUTF8"] = "1"
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def die(msg, code=1):
    print("错误：" + msg, file=sys.stderr)
    sys.exit(code)


def config():
    """config.example.json ← config.json ← 剪辑素材包（config 里路径不存在的字体、模型用素材包补，见 media_kit.py）。"""
    base = json.loads((SKILL / "config.example.json").read_text(encoding="utf-8"))
    p = SKILL / "config.json"
    if p.is_file():
        base.update(json.loads(p.read_text(encoding="utf-8")))
    sys.path.insert(0, str(SKILL / "scripts"))
    from media_kit import apply_kit
    return apply_kit(base)


def expand(p):
    return pathlib.Path(os.path.expanduser(str(p))) if p else None


def eleven_key(required=True):
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    c = config()
    if not k:
        k = (c.get("elevenlabs_api_key") or "").strip()
    if not k and c.get("elevenlabs_key_file"):
        f = expand(c["elevenlabs_key_file"])
        if f.is_file():
            k = f.read_text(encoding="utf-8").strip()
    if not k and required:
        die("没有 ElevenLabs key：config.json 填 elevenlabs_api_key / elevenlabs_key_file，或设 ELEVENLABS_API_KEY")
    return k


# ---------------- 工程 ----------------
def project(path):
    d = pathlib.Path(path).resolve()
    pj = d / "project.json"
    if not pj.is_file():
        die(f"{d} 里没有 project.json（先运行 new.py 建工程）")
    return d, json.loads(pj.read_text(encoding="utf-8"))


def save_project(d, p):
    (d / "project.json").write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")


def resolve(d, p):
    """工程里写的路径：绝对路径原样用，相对路径相对工程目录"""
    if not p:
        return None
    q = expand(p)
    return q if q.is_absolute() else (d / q)


# ---------------- 素材 ----------------
_FIND = {}
def find_media(d, proj, src, name):
    """在 sources[src].dir 里按名字找文件：先找同名（任意扩展名），再找包含这个名字的；
    有多个时取最大的（同一条视频重新下载的高清原片往往更大，如 *_raw.mp4）"""
    key = (src, name)
    if key in _FIND:
        return _FIND[key]
    s = proj["sources"].get(src)
    if not s:
        die(f"project.json 的 sources 里没有「{src}」")
    root = resolve(d, s["dir"])
    if not root or not root.is_dir():
        die(f"素材文件夹不存在：{root}（{src}）")
    p = pathlib.Path(name)
    if p.suffix and (root / name).is_file():
        _FIND[key] = root / name
        return _FIND[key]
    ok = VIDEO_EXT | IMAGE_EXT
    cands = [f for f in root.rglob("*") if f.is_file() and f.suffix.lower() in ok and not f.name.startswith(".")]
    exact = [f for f in cands if f.stem == name]
    hit = exact or [f for f in cands if name in f.stem]
    if not hit:
        die(f"{src} 里找不到「{name}」（{root}）")
    _FIND[key] = max(hit, key=lambda f: f.stat().st_size)
    return _FIND[key]


_PROBE = {}
def probe(f):
    """视频的显示尺寸（已按旋转元数据转正）、时长、帧率、有没有声音"""
    f = str(f)
    if f in _PROBE:
        return _PROBE[f]
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", f],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    j = json.loads(out or "{}")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), None)
    a = any(s.get("codec_type") == "audio" for s in j.get("streams", []))
    if not v:
        die(f"不是视频：{f}")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(float(sd["rotation"]))
    rot = int(v.get("tags", {}).get("rotate", rot))
    if abs(rot) % 180 == 90:
        w, h = h, w
    fr = v.get("avg_frame_rate", "0/1").split("/")
    fps = float(fr[0]) / float(fr[1]) if len(fr) == 2 and float(fr[1]) else 0
    dur = float(j.get("format", {}).get("duration") or v.get("duration") or 0)
    _PROBE[f] = dict(w=w, h=h, dur=dur, fps=round(fps, 2), audio=a, rot=rot)
    return _PROBE[f]


def crop_expr(w, h, tw, th, cx=.5, cy=.5):
    """从 w×h 裁出 tw:th 比例的最大一块，中心尽量放在 (cx, cy)"""
    if w / h > tw / th:
        cw, ch = int(h * tw / th) // 2 * 2, h
    else:
        cw, ch = w, int(w * th / tw) // 2 * 2
    x = int(min(max(cx * w - cw / 2, 0), w - cw))
    y = int(min(max(cy * h - ch / 2, 0), h - ch))
    return f"crop={cw}:{ch}:{x}:{y}"


def grade_filter(d, proj, sp):
    """调色：source 的设置，镜头里同名参数覆盖。LUT（相机 Log 素材）→ 色温 → 去频闪 → 对比度 / 饱和度"""
    s = dict(proj["sources"][sp["src"]])
    s.update({k: sp[k] for k in ("lut", "deflicker", "temperature", "contrast", "saturation") if k in sp})
    f = []
    if s.get("lut"):
        # 单引号里的字符原样（Windows 的 C: 也行）；路径里本身有单引号时先闭合再转义
        lut = str(resolve(d, s["lut"])).replace("\\", "/").replace("'", "'\\''")
        f.append(f"lut3d='{lut}'")
    if s.get("temperature"):
        f.append(f"colortemperature=temperature={int(s['temperature'])}:mix=0.5")
    if s.get("deflicker"):
        f.append("deflicker=size=7:mode=pm")
    f.append(f"eq=contrast={s.get('contrast', 1.04)}:saturation={s.get('saturation', 1.08)}")
    return ",".join(f)


# ---------------- ffmpeg ----------------
def run(cmd, quiet=False):
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        if not quiet:
            print(" ".join(map(str, cmd))[:600], file=sys.stderr)
            print(r.stderr[-1500:], file=sys.stderr)
        sys.exit(1)
    return r


def ffdur(p):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                  text=True, encoding="utf-8", errors="replace")
    return float(out.strip())


def lufs(f):
    e = subprocess.run(["ffmpeg", "-nostats", "-i", str(f), "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)
    return float(m[-1]) if m else None


def count_frames(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames",
                        "-of", "csv=p=0", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return int(r.stdout.strip().strip(",") or 0)


def whisper_bin():
    b = config().get("whisper_cli") or shutil.which("whisper-cli") or shutil.which("whisper-cli.exe")
    if not b:
        die("找不到 whisper-cli（whisper.cpp），见 references/setup.md")
    return b


def whisper_model():
    m = expand(config().get("whisper_model") or "~/.cache/whisper-models/ggml-large-v3-turbo.bin")
    if not m.is_file():
        die(f"找不到 whisper 模型 {m}，见 references/setup.md")
    return m


def transcribe(wav16k, out_prefix, prompt=""):
    """whisper.cpp 中文转写 → [(start, end, text)]，秒"""
    cmd = [whisper_bin(), "-m", whisper_model(), "-l", "zh", "-f", wav16k, "--prompt", "以下是简体中文普通话。" + (prompt or ""),
           "-ojf", "-of", out_prefix]
    subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    p = pathlib.Path(str(out_prefix) + ".json")
    if not p.is_file():
        return []
    tr = json.loads(p.read_text(encoding="utf-8")).get("transcription", [])
    return [(s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000, s["text"].strip()) for s in tr if s["text"].strip()]


def to16k(src, dst, ss=None, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    run(cmd + ["-i", src, "-vn", "-ar", "16000", "-ac", "1", dst])


def hf(args, cwd, capture=False):
    """HyperFrames CLI：npx --yes hyperframes@<版本> <args>。Windows 上 npx 是 npx.cmd"""
    ver = config().get("hyperframes_version") or HF_VERSION_DEFAULT
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        die("找不到 npx：先装 Node.js 18+（见 references/setup.md）")
    cmd = [npx, "--yes", f"hyperframes@{ver}"] + list(args)
    if capture:
        return subprocess.run(cmd, cwd=str(cwd), text=True, encoding="utf-8", errors="replace", capture_output=True)
    return subprocess.run(cmd, cwd=str(cwd))


def open_file(p):
    p = str(p)
    if sys.platform == "darwin":
        subprocess.run(["open", p])
    elif sys.platform.startswith("win"):
        os.startfile(p)  # noqa
    else:
        subprocess.run(["xdg-open", p])


def fmt(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def read_srt(p):
    cues = []
    txt = pathlib.Path(p).read_text(encoding="utf-8")
    for m in re.finditer(r"(\d\d):(\d\d):(\d\d)[,.](\d+) --> (\d\d):(\d\d):(\d\d)[,.](\d+)\s*\n(.+)", txt):
        g = m.groups()
        a = int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000
        b = int(g[4]) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / 1000
        cues.append((a, b, g[8].strip()))
    return cues


FORMATS = {
    # 横版主片：整屏 16:9
    "h": dict(W=1920, H=1080, fw=1920, fh=1080, fx=0, fy=0),
    # 竖版：9:16 黑底，中间一个 3:4 画框（上标题、下字幕）
    "v": dict(W=1080, H=1920, fw=1080, fh=1440, fx=0, fy=200),
}
