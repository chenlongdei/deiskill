"""剪辑素材包：让字体、whisper 模型、配乐库、样片在任何一台电脑上都找得到。

三个剪辑 Skill（dei-talking-head / dei-event-recap / dei-shop-video）共用同一份，改了要三处同步。
找素材包的顺序：
  1. 环境变量 DEI_MEDIA_KIT
  2. config.json 的 media_kit
  3. 各个挂载的盘：<盘>/03_资源/06_剪辑素材库/素材包.json（Mac 的 Volumes 下每块盘，Windows D:–Z:，Linux 的 media、mnt 下）
  4. ~/deiskill-素材包、~/.deiskill/素材包
config.json 里配的路径存在就用它；不存在（换了电脑）就用素材包里的同名项。
"""
import json, os, pathlib, string, sys

MANIFEST = "素材包.json"
REL = pathlib.Path("03_资源") / "06_剪辑素材库"


def _candidates(cfg):
    env = os.environ.get("DEI_MEDIA_KIT", "").strip()
    if env:
        yield pathlib.Path(os.path.expanduser(env))
    if cfg.get("media_kit"):
        yield pathlib.Path(os.path.expanduser(cfg["media_kit"]))
    roots = []
    if sys.platform == "darwin":
        roots = sorted(pathlib.Path("/Volumes").glob("*"))
    elif sys.platform.startswith("win"):
        roots = [pathlib.Path(f"{c}:/") for c in string.ascii_uppercase[3:]]
    else:
        roots = sorted(pathlib.Path("/media").glob("*/*")) + sorted(pathlib.Path("/mnt").glob("*"))
    for r in roots:
        yield r / REL
    yield pathlib.Path.home() / "deiskill-素材包"
    yield pathlib.Path.home() / ".deiskill" / "素材包"


def find_kit(cfg=None):
    for d in _candidates(cfg or {}):
        try:
            if (d / MANIFEST).is_file():
                return d
        except OSError:
            continue
    return None


def manifest(kit):
    return json.loads((kit / MANIFEST).read_text(encoding="utf-8")) if kit else {}


def _exists(p):
    return bool(p) and pathlib.Path(os.path.expanduser(str(p))).is_file()


def apply_kit(cfg):
    """config.json 里路径缺失或不存在的字体、模型，用素材包补上。补过的键记在 cfg["_from_kit"]。"""
    kit = find_kit(cfg)
    cfg["_kit"] = str(kit) if kit else ""
    cfg["_from_kit"] = []
    if not kit:
        return cfg
    m = manifest(kit)
    items = dict(m.get("fonts", {}))
    if m.get("whisper_model"):
        items["whisper_model"] = m["whisper_model"]
    for k, rel in items.items():
        if _exists(cfg.get(k)):
            continue
        p = kit / rel
        if p.is_file():
            cfg[k] = str(p)
            cfg["_from_kit"].append(k)
    if m.get("bgm_library") and not (cfg.get("bgm_library") and pathlib.Path(os.path.expanduser(cfg["bgm_library"])).is_dir()):
        p = kit / m["bgm_library"]
        if p.is_dir():
            cfg["bgm_library"] = str(p)
    # ElevenLabs key 的约定位置：每台电脑都放 ~/.config/elevenlabs/key，config 不用改
    std = pathlib.Path.home() / ".config" / "elevenlabs" / "key"
    if not cfg.get("elevenlabs_api_key") and not _exists(cfg.get("elevenlabs_key_file")) and std.is_file():
        cfg["elevenlabs_key_file"] = str(std)
    lib = cfg.get("music_library")
    if not (lib and pathlib.Path(os.path.expanduser(lib)).is_dir()) and cfg.get("bgm_library"):
        cfg["music_library"] = cfg["bgm_library"]
    return cfg


def benchmark_dir(skill_name, cfg=None):
    kit = find_kit(cfg)
    rel = manifest(kit).get("benchmarks", {}).get(skill_name) if kit else None
    p = kit / rel if rel else None
    return p if p and p.is_dir() else None


# ---------------- 自检结果：doctor.py 写，new.py / 出片前读 ----------------
def _stamp_path(skill_name):
    return pathlib.Path.home() / ".deiskill" / "doctor" / f"{skill_name}.json"


def write_stamp(skill_name, mode, missing, cfg):
    """mode：full（质量项全齐）/ lite（用户同意降级）/ broken（必需项缺）。"""
    import datetime, platform
    p = _stamp_path(skill_name)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"mode": mode, "missing": missing, "kit": cfg.get("_kit", ""),
                             "machine": platform.node(), "time": datetime.datetime.now().isoformat(timespec="seconds")},
                            ensure_ascii=False, indent=1), encoding="utf-8")


def read_stamp(skill_name):
    p = _stamp_path(skill_name)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


class Doctor:
    """三档：need（没有就跑不了）、quality（能跑但成片会变差：字体、大模型、配乐库、听审，默认也算不通过）、optional。
    --lite：用户明确同意这台电脑出降级版时才加，质量项缺了不拦，但会记下来，出片时写进工程 README。"""

    def __init__(self, skill_name, lite=False):
        self.skill, self.lite = skill_name, lite
        self.broken, self.missing = [], []

    def line(self, name, good, hint="", level="need"):
        mark = "✅ " if good else {"need": "❌ ", "quality": "🟠 ", "optional": "⚪ "}[level]
        print(mark + name + ("" if good else f"\n   → {hint}"))
        if not good:
            (self.broken if level == "need" else self.missing if level == "quality" else []).append(name)

    def finish(self, cfg):
        kit = cfg.get("_kit")
        print("\n素材包：" + (kit if kit else "没找到。插上外接盘，或把「剪辑素材包」拷到 ~/deiskill-素材包，或设 DEI_MEDIA_KIT"))
        if self.broken:
            mode, msg, code = "broken", "有必需项没装好，按上面的提示补齐（安装前先问用户）", 1
        elif self.missing and not self.lite:
            mode, code = "broken", 2
            msg = ("能跑，但会剪出降级版（🟠 项）：" + "、".join(self.missing) +
                   "\n先补齐；用户明确说「这台电脑先凑合剪」时，才用 --lite 重跑，并告诉用户哪里会变差")
        else:
            mode, code = ("lite" if self.missing else "full"), 0
            msg = "全部就绪" if mode == "full" else "降级模式（用户已同意）：" + "、".join(self.missing)
        write_stamp(self.skill, mode, self.missing, cfg)
        print(msg)
        sys.exit(code)
