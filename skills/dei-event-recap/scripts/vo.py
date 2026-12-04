#!/usr/bin/env python3
"""旁白：project.json 的 voice.lines（键 → 一句话）→ ElevenLabs 生成 vo/<键>.mp3 / .wav / .srt（逐字对齐断句，给字幕和卡点用）。

用法：
  python3 scripts/vo.py <工程>                       生成全部还没有的句子
  python3 scripts/vo.py <工程> --only h0,c1 --force   重新生成这几句（旧文件移到 vo/_old/）
  python3 scripts/vo.py <工程> --audition <voice_id,voice_id...> --text "试听用的一句"   → 配音试听/
  python3 scripts/vo.py <工程> --voices               列出账号里能用的音色
写法：旁白少而短，一句只讲一件事；数字写成读法（「七十多名」），字幕里再用 cut 的 fix 换回「70 多名」。
"""
import argparse, base64, json, pathlib, shutil, sys, urllib.error, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project, eleven_key, run, die, read_srt

API = "https://api.elevenlabs.io"
ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--only", default="")
ap.add_argument("--force", action="store_true")
ap.add_argument("--audition", default="")
ap.add_argument("--text", default="")
ap.add_argument("--voices", action="store_true")
a = ap.parse_args()
d, proj = project(a.project)
KEY = eleven_key()


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"xi-api-key": KEY, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        die(f"ElevenLabs 报错 {e.code}: {e.read().decode(errors='ignore')[:300]}")


if a.voices:
    for v in call("GET", "/v2/voices?page_size=100").get("voices", []):
        lb = v.get("labels") or {}
        print(v["voice_id"], v["name"], v.get("category", ""), lb.get("language", ""), lb.get("gender", ""), lb.get("age", ""), sep="\t")
    sys.exit()

VC = dict(model="eleven_v4", stability=.5, similarity=.75, speed=1.0)
VC.update(proj.get("voice", {}))


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def to_srt(chars, st, en, max_len=14):
    """按标点断句，一条不超过 max_len 字；标点不进字幕"""
    cues, buf, t0, last = [], "", None, 0
    for ch, s, e in zip(chars, st, en):
        if ch in "，。！？!?；;,、：:\n" or len(buf) >= max_len:
            if buf.strip():
                cues.append((t0, last, buf.strip()))
            buf, t0 = "", None
            if ch in "，。！？!?；;,、：:\n":
                continue
        if t0 is None and ch.strip():
            t0 = s
        buf += ch; last = e
    if buf.strip():
        cues.append((t0, last, buf.strip()))
    return "\n".join(f"{i}\n{srt_time(x)} --> {srt_time(y)}\n{t}\n" for i, (x, y, t) in enumerate(cues, 1))


def say(text, voice, out_mp3, speed=None):
    body = {"text": text, "model_id": VC["model"],
            "voice_settings": {"stability": VC["stability"], "similarity_boost": VC["similarity"], "speed": speed or VC["speed"]}}
    r = call("POST", f"/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128", body)
    out_mp3.write_bytes(base64.b64decode(r["audio_base64"]))
    al = r.get("alignment") or {}
    return al.get("characters", []), al.get("character_start_times_seconds", []), al.get("character_end_times_seconds", [])


if a.audition:
    text = a.text or next(iter(VC.get("lines", {}).values()), "")
    if not text:
        die("--text 给一句试听用的话")
    out = d / "配音试听"; out.mkdir(exist_ok=True)
    for v in a.audition.split(","):
        say(text, v.strip(), out / f"{v.strip()}.mp3")
        print("试听 →", out / f"{v.strip()}.mp3")
    sys.exit()

voice = VC.get("voice_id") or die("project.json 的 voice.voice_id 还没填：先 --voices 看音色，--audition 试听，让用户选")
lines = VC.get("lines") or die("project.json 的 voice.lines 还没写旁白")
only = [x.strip() for x in a.only.split(",") if x.strip()]
vd = d / "vo"; vd.mkdir(exist_ok=True)
for k, item in lines.items():
    if only and k not in only:
        continue
    text, spd = (item, None) if isinstance(item, str) else (item["text"], item.get("speed"))
    mp3 = vd / f"{k}.mp3"
    if mp3.exists() and not (a.force or only):
        continue
    if mp3.exists():
        old = vd / "_old"; old.mkdir(exist_ok=True)
        for ext in (".mp3", ".wav", ".srt"):
            if (vd / f"{k}{ext}").exists():
                shutil.move(str(vd / f"{k}{ext}"), str(old / f"{k}{ext}"))
    chars, st, en = say(text, voice, mp3, spd)
    (vd / f"{k}.srt").write_text(to_srt(chars, st, en), encoding="utf-8")
    run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ar", 48000, "-ac", 1, vd / f"{k}.wav"])
    cues = read_srt(vd / f"{k}.srt")
    print(f"{k}  {cues[-1][1]:.2f}s  {' / '.join(c[2] for c in cues)}")
print("旁白在 vo/；整片做完用 verify.py 转写核对有没有读错字")
