"""时间线 API：工程里的 edit.py 用 `from recap import *` 写剪辑（镜头、旁白、现场原声、图形），cut.py 执行它。

一条片子 = 一串镜头（画面轨）+ 一串人声（旁白 / 现场原声，同一时刻只有一段）+ 一串图形（标题、章节、标签、人名条…）。
时间单位都是成片秒数；镜头长度尽量写成 bars(n) / beats(n)，切点就落在配乐拍点上。
用法见 references/edit-api.md，完整例子见 templates/edit_example.py。
"""
import json, math, pathlib

S = dict(t=0.0, shots=[], audio=[], caps=[], gfx=[], beats=[], per=0.5, d=None, proj=None, notes=[])

# ---------------- 拍点 ----------------
def _init(d, proj, beats_json):
    S.update(t=0.0, shots=[], audio=[], caps=[], gfx=[], notes=[], d=d, proj=proj)
    b = json.loads(pathlib.Path(beats_json).read_text(encoding="utf-8"))
    first = proj.get("music", {}).get("first_beat")
    first = b["first"] if first in (None, "") else float(first)
    bt = [x - first for x in b["beats"] if x >= first - 1e-3]
    diffs = sorted(y - x for x, y in zip(bt, bt[1:]))
    per = diffs[len(diffs) // 2] if diffs else 60 / max(b.get("tempo", 120), 1)
    while len(bt) < 2000:
        bt.append(bt[-1] + per)
    S.update(beats=bt, per=per, first=first)


def beats(n=1):
    """n 拍的长度（秒）"""
    return n * S["per"]


def bars(n=1):
    """n 小节（4 拍）的长度"""
    return 4 * n * S["per"]


def upb(x):
    """x 之后（含）的第一个拍点"""
    return next(b for b in S["beats"] if b >= x - 1e-3)


def now():
    return S["t"]


def seek(x):
    """把时间线指针移到 x（通常是 seek(upb(now()))，让下一段从拍点开始）"""
    S["t"] = round(x, 3)


# ---------------- 画面 ----------------
def V(src, name, at=0.0, **kw):
    """一段视频素材：sources 里的 src 文件夹 + 文件名（可以只写文件名的一部分）。
    at=从素材第几秒开始；可选 cx / cy（裁切中心 0–1）、z='in'|'out'|None（缓推 / 缓拉 / 不动）、
    speed（0.5 = 慢放）、dim（压暗 0–1，标题页底图用 0.2）、room（现场声倍数，默认 1，0 = 不要现场声）、
    lut / deflicker / temperature（覆盖这个 source 的调色）"""
    return dict(t="video", src=src, name=name, at=at, **kw)


def P(path, **kw):
    """一张照片（相对工程目录或绝对路径），按画面比例裁切、缓推"""
    return dict(t="photo", path=str(path), **kw)


def PAGE(path, **kw):
    """一页课件 / 截图：缩小放在深色底上，圆角 + 阴影（不整屏铺白）"""
    return dict(t="page", path=str(path), **kw)


def BLACK():
    return dict(t="black")


def shot(spec, dur):
    """在当前时间放一个镜头，时长 dur；指针后移"""
    if dur <= 0:
        raise ValueError(f"镜头时长 ≤ 0：{spec}")
    spec = dict(spec)
    spec.setdefault("z", "in" if spec["t"] != "black" else None)
    S["shots"].append([round(S["t"], 3), spec])
    S["t"] = round(S["t"] + dur, 3)


def shots(specs, each):
    """一串镜头，每个 each 秒"""
    for sp in specs:
        shot(sp, each)


# ---------------- 声音 ----------------
def _vo_cues(k):
    from common import read_srt
    p = S["d"] / "vo" / f"{k}.srt"
    if not p.is_file():
        raise SystemExit(f"没有旁白 vo/{k}.srt：先在 project.json 的 voice.lines 写好这句，再跑 vo.py")
    return read_srt(p)


def vo_len(k):
    return _vo_cues(k)[-1][1]


def vo(k, at, caption=True, fix=None):
    """在成片 at 秒放旁白 k（vo/k.wav）；caption=False 时不出字幕（钩子大字已经写了同一句）。
    fix={'七十多名': '70 多名'} 改字幕里的写法。返回旁白结束的时间。"""
    cues = _vo_cues(k)
    S["audio"].append(dict(kind="vo", k=k, at=round(at, 3), dur=cues[-1][1]))
    if caption:
        for a, b, txt in cues:
            for x, y in (fix or {}).items():
                txt = txt.replace(x, y)
            S["caps"].append(dict(text=txt, start=round(at + a, 2), end=round(at + b, 2)))
    return at + cues[-1][1]


def live(src, name, a, b, lines, lead=.3, tail=.35, onscreen=True, target=None, **spec):
    """现场原声：素材 a–b 秒这句话（老师讲课、学员发言、喊口号）。
    lines=[(素材秒, 素材秒, '字幕'), ...]。onscreen=True 时画面就是说话的人：
    从开口前 lead 秒一直留到说完后 tail 秒，长度向上取到拍点——人说话时不切走。
    onscreen=False 时只放声音，画面自己用 shot() 接（先给 1–2 秒说话人，再切听的人 / 现场）。
    target=这段的响度（LUFS），默认 project.json 的 audio.speech_lufs；喊口号这类要突出的给高 3 dB。
    返回 (这段开始, 这段结束)。"""
    start = S["t"]
    end = upb(start + lead + (b - a) + tail)
    S["audio"].append(dict(kind="live", src=src, name=name, a=a, b=b, at=round(start + lead, 3), target=target))
    for la, lb, txt in lines:
        S["caps"].append(dict(text=txt, start=round(start + lead + la - a, 2), end=round(start + lead + lb - a, 2)))
    if onscreen:
        shot(V(src, name, at=a - lead, **spec), end - start)
    return start, end


# ---------------- 图形 ----------------
def G(kind, a, b, **kw):
    """图形层：kinetic（钩子大字 text, hi=高亮词）/ title（系列标题页）/ chapter（n, title, meta）/
    chips（items）/ steps（items，带序号）/ big（num, sub）/ speaker（name, role, x, y；竖版 vx, vy）/ end（片尾）"""
    S["gfx"].append(dict(kind=kind, a=round(a, 2), b=round(b, 2), **kw))


def note(text):
    """写进 剪辑方案 的一句说明（为什么这么剪）"""
    S["notes"].append(text)


__all__ = ["beats", "bars", "upb", "now", "seek", "V", "P", "PAGE", "BLACK", "shot", "shots", "vo", "vo_len", "live", "G", "note"]
