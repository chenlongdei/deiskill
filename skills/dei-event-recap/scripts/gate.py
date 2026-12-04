#!/usr/bin/env python3
"""出片闸门：overlay.py --render 前自动跑，也可以单独跑。流程里每一步都留了交接件，缺一样说明有步骤被跳过了。

换一台电脑、换一个 Agent 剪得差，常见原因是步骤被省掉：没等用户确认方案、没看联系表、没量拍点、时间线的 ⚠ 没处理、没看关键帧。
用法：python3 scripts/gate.py <工程> [--format h|v]
确实要跳过某一项（用户明确同意）：project.json 写 "gate_skip": {"项目名": "用户原话 / 理由"}。
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import project
from media_kit import read_stamp


def mtime(p):
    return p.stat().st_mtime if p.exists() else 0


def check(d, proj, fmt="h"):
    W = d / "work"
    edit = d / "edit.py"
    R = []
    st = read_stamp("dei-event-recap") or {}
    R.append(("环境自检", st.get("mode") in ("full", "lite"), "跑 python3 scripts/doctor.py；质量项缺了先补齐，用户同意降级才加 --lite"))
    R.append(("素材盘点（素材清单.md）", (d / "素材清单.md").is_file(), "python3 scripts/inventory.py <工程>，逐张看联系表并写分类"))
    fa = d / "剪辑方案.md"
    R.append(("剪辑方案.md", fa.is_file() and len(fa.read_text(encoding="utf-8").strip()) > 200,
              "按 method.md 第 1 节写结构表、事实出处、配乐候选、旁白音色候选"))
    R.append(("剪辑方案已由用户确认", bool(str(proj.get("confirmed", "")).strip()),
              "讲给用户听，确认后在 project.json 写 \"confirmed\": \"日期 + 用户原话\"（用户没说确认就不填）"))
    mf = (proj.get("music") or {}).get("file")
    R.append(("配乐已选", bool(mf) and pathlib.Path(mf).expanduser().is_file(), "从配乐库挑 3–5 首给用户选，写进 music.file"))
    R.append(("拍点量过（beats.json 对得上这首曲子）",
              (W / "beats.json").is_file() and json.loads((W / "beats.json").read_text(encoding="utf-8")).get("file") == str(pathlib.Path(mf or "").expanduser()),
              "python3 scripts/beats.py <工程>"))
    pc = W / "plan_check.json"
    warn = json.loads(pc.read_text(encoding="utf-8")).get("warn", []) if pc.is_file() else ["没跑过"]
    R.append(("时间线检查没有 ⚠", mtime(pc) >= mtime(edit) and not warn, "python3 scripts/cut.py <工程> --plan，⚠ 全部处理完"))
    R.append(("画面和声音剪过且是最新的 edit.py", mtime(W / "mix.wav") >= mtime(edit) > 0, "python3 scripts/cut.py <工程>"))
    sd = W / f"snap_{fmt}"
    shots = list(sd.glob("*.jpg")) + list(sd.glob("*.png")) if sd.is_dir() else []
    R.append(("关键帧截过并且是最新的", bool(shots) and max(mtime(s) for s in shots) >= mtime(edit),
              f"python3 scripts/overlay.py <工程> --format {fmt} --snap ...，逐张看挡脸、贴边、太暗、拉伸"))
    skip = proj.get("gate_skip") or {}
    return [(n, ok or n in skip, ("（用户同意跳过：" + skip[n] + "）") if (not ok and n in skip) else h) for n, ok, h in R]


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    fmt = sys.argv[sys.argv.index("--format") + 1] if "--format" in sys.argv else "h"
    d, proj = project(args[0])
    res = check(d, proj, fmt)
    bad = [r for r in res if not r[1]]
    for n, ok, h in res:
        print(("✅ " if ok else "❌ ") + n + ("" if ok and not h.startswith("（用户同意") else f"\n   → {h}"))
    st = read_stamp("dei-event-recap") or {}
    if st.get("mode") == "lite":
        print("⚠ 这台电脑是降级环境（" + "、".join(st.get("missing", [])) + "），交付时要告诉用户")
    print("\n" + ("可以出片" if not bad else f"有 {len(bad)} 项没做，先补齐再渲染"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
