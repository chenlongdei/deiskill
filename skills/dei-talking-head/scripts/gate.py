#!/usr/bin/env python3
"""出片闸门：render.py 渲染前自动跑，也可以单独跑。流程里每一步都留了交接件，缺一样就说明有步骤被跳过了。

换一台电脑、换一个 Agent 剪得差，常见原因是步骤被省掉：没等用户确认删改清单、没写画面方案、没查重、
没看关键帧、没配乐、刀口没核对。这里逐项查文件，而不是相信 Agent 说「做过了」。

用法：python3 scripts/gate.py <工程>
退出码 0 = 可以出片；1 = 有 ❌，回去补。
确实要跳过某一项（用户明确同意）：在 plan.json 写 "gate_skip": {"项目名": "用户原话 / 理由"}，会写进交付说明。
"""
import json, sys
from common import project
from media_kit import read_stamp


def mtime(p):
    return p.stat().st_mtime if p.exists() else 0


def check(d, plan):
    """返回 [(项目名, 是否通过, 怎么补)]"""
    W = d / "work"
    scenes, layout = d / "scenes.py", W / "layout.json"
    R = []
    env = plan.get("env") or {}
    st = read_stamp("dei-talking-head") or {}
    mode = env.get("mode") or st.get("mode")
    R.append(("环境自检", mode in ("full", "lite"),
              "跑 python3 scripts/doctor.py；质量项缺了先补齐，用户同意降级才加 --lite"))
    R.append(("删改清单已由用户确认", bool(str(plan.get("confirmed", "")).strip()),
              "把删改清单讲给用户，确认后在 plan.json 写 \"confirmed\": \"日期 + 用户原话\""))
    R.append(("保留段不是草稿", not any("待定" in str(k[-1]) for k in plan.get("keep", []) if isinstance(k, list)),
              "读逐字稿，把 keep 改成真正的保留段"))
    R.append(("刀口核对（带核对跑过一次 cut.py）", mtime(d / "刀口核对.md") >= mtime(W / "edl.json") > 0,
              "删改定了以后不带 --no-verify 跑一次 cut.py，读 刀口核对.md"))
    fa = d / "画面方案.md"
    R.append(("画面方案.md 写在 scenes.py 之前", fa.is_file() and len(fa.read_text(encoding="utf-8").strip()) > 150,
              "按 references/scenes.md「先定画面方案」逐段写：在讲什么 → 选什么版式 → 为什么"))
    seq = json.loads(layout.read_text(encoding="utf-8")).get("seq", []) if layout.is_file() else []
    R.append(("build.py 跑过且是最新的 scenes.py", mtime(layout) >= mtime(scenes) > 0, "python3 scripts/build.py <工程> --snap auto"))
    R.append(("版式至少 3 种", len(set(seq)) >= 3, "回 画面方案.md 加版式（整屏图解 / 横条 / 贴纸 / 砸屏 / 空镜 / 纯人像留白）"))
    vj = W / "variety.json"
    v = json.loads(vj.read_text(encoding="utf-8")) if vj.is_file() else {}
    R.append(("variety.py 查重通过", mtime(vj) >= mtime(layout) and v.get("bad", 1) == 0,
              "python3 scripts/variety.py <工程>，报 ⚠ 就回画面方案换版式、顺序、钩子"))
    snaps = list((W / "snap").glob("contact-sheet*.jpg")) if (W / "snap").is_dir() else []
    R.append(("关键帧截过并且比 scenes.py 新", bool(snaps) and min(mtime(s) for s in snaps) >= mtime(scenes),
              "build.py --snap auto，逐张看：挡脸、出画、拥挤、对比看不看得懂"))
    bgm = plan.get("bgm")
    R.append(("配乐已选", bool(bgm) and __import__("pathlib").Path(bgm).expanduser().is_file(),
              "从配乐库按调性挑 3–5 首明亮大调给用户选，路径写进 plan.json 的 bgm"))
    R.append(("音效和混音是最新的", mtime(W / "mix.json") >= mtime(layout) > 0,
              "build 之后跑 sfx.py → mix.py"))
    fonts = list((d / "hf/assets/fonts").glob("*")) if (d / "hf/assets/fonts").is_dir() else []
    R.append(("工程里有字体文件（不是系统字体）", len(fonts) >= 2, "插上素材包所在的盘后重新复制字体：见 references/setup.md"))
    skip = plan.get("gate_skip") or {}
    return [(n, ok or n in skip, ("（用户同意跳过：" + skip[n] + "）") if (not ok and n in skip) else h) for n, ok, h in R]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    d, plan = project(sys.argv[1])
    res = check(d, plan)
    bad = [r for r in res if not r[1]]
    for n, ok, h in res:
        print(("✅ " if ok else "❌ ") + n + ("" if ok and not h.startswith("（用户同意") else f"\n   → {h}"))
    env = plan.get("env") or {}
    if env.get("mode") == "lite":
        print("⚠ 这条是降级环境剪的（" + "、".join(env.get("missing", [])) + "），交付时要告诉用户")
    print("\n" + ("可以出片" if not bad else f"有 {len(bad)} 项没做，先补齐再渲染"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
