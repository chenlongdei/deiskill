#!/usr/bin/env python3
"""出片闸门：finalize.py --out 渲染前自动跑，也可以单独跑。缺一样说明有步骤被跳过了。

换一台电脑、换一个 Agent 剪得差，常见原因是步骤被省掉：文案没给用户确认、没配音核对、音效缺、BGM 没有或来源不明、
没先 --snap-only 看关键帧、字体退回系统字体。
用法：python3 scripts/gate.py <工程>
确实要跳过某一项（用户明确同意）：project.json 写 "gate_skip": {"项目名": "用户原话 / 理由"}。
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project
from media_kit import read_stamp


def mtime(p):
    return p.stat().st_mtime if p.exists() else 0


def check(d, P):
    R = []
    st = read_stamp("dei-shop-video") or {}
    R.append(("环境自检", st.get("mode") in ("full", "lite"), "跑 python3 scripts/doctor.py；质量项缺了先补齐，用户同意降级才加 --lite"))
    R.append(("文案已由用户确认", bool(str(P.get("confirmed", "")).strip()),
              "文案（lines）给用户看，确认后在 project.json 写 \"confirmed\": \"日期 + 用户原话\"（用户没说确认就不填）"))
    lines = P.get("lines") or []
    vo_ok = bool(lines) and all((d / f"assets/audio/vo{i}.mp3").is_file() and (d / f"assets/audio/vo{i}.json").is_file() for i in range(1, len(lines) + 1))
    R.append(("每句配音都生成并带逐字时间", vo_ok, "python3 scripts/tts.py make <工程>（会自动核对，一致度 < 90% 的句子重做）"))
    sfx_dir = d / (P.get("sfx_dir") or "assets/audio/sfx")
    names = {s.get("name") for s in P.get("sfx", []) if isinstance(s, dict)} - {None}
    missing = [n for n in names if not any(sfx_dir.glob(f"{n}.*"))]
    R.append(("音效都在", bool(P.get("sfx")) and not missing, "python3 scripts/sfx.py <工程>" + (f"（缺 {', '.join(sorted(missing)[:5])}）" if missing else "")))
    b = P.get("bgm") or {}
    R.append(("BGM 有文件、有来源和许可", bool(b.get("file")) and (d / b["file"]).is_file() and bool(b.get("source")),
              "按 references/bgm.md 选曲，bgm.py --source \"曲名 / 作者 / 平台 / 许可\""))
    fonts = P.get("fonts") or {}
    R.append(("字体是对标字体（不是系统字体）", all((d / "assets/fonts" / fonts.get(k, "-")).is_file() for k in ("caption", "display", "number")),
              "插上素材包所在的盘重跑 new.py，或把思源宋体 Heavy、抖音美好体放进 assets/fonts 并写进 project.json 的 fonts"))
    snap = d / "work" / "snap_checked.json"
    R.append(("先用 --snap-only 看过关键帧（且之后没再改 project.json）", mtime(snap) >= mtime(d / "project.json"),
              "python3 scripts/finalize.py <工程> --snap-only，逐张看首帧钩子、出画、压招牌、团购卡、车牌和路人脸"))
    skip = P.get("gate_skip") or {}
    return [(n, ok or n in skip, ("（用户同意跳过：" + skip[n] + "）") if (not ok and n in skip) else h) for n, ok, h in R]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    d, P = project(sys.argv[1])
    res = check(d, P)
    bad = [r for r in res if not r[1]]
    for n, ok, h in res:
        print(("✅ " if ok else "❌ ") + n + ("" if ok and not h.startswith("（用户同意") else f"\n   → {h}"))
    st = read_stamp("dei-shop-video") or {}
    if st.get("mode") == "lite":
        print("⚠ 这台电脑是降级环境（" + "、".join(st.get("missing", [])) + "），交付时要告诉用户")
    print("\n" + ("可以出片" if not bad else f"有 {len(bad)} 项没做，先补齐再渲染"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
