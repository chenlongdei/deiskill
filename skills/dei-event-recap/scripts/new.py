#!/usr/bin/env python3
"""建工程：project.json（素材文件夹、配乐、配音、品牌、响度）+ edit.py 骨架 + 文件夹。素材不复制，原地引用。

用法：
  python3 scripts/new.py <工程目录> --source cam=<相机素材文件夹> --source phone=<手机素材文件夹> [--music <曲子>] [--title "系列名"]
  一个 source = 一个文件夹 + 一套调色（相机 S-Log 要 LUT、拍到大屏要 deflicker）。同一文件夹要两套调色时登记两次、名字不同。
"""
import argparse, json, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import SKILL, die, save_project

ap = argparse.ArgumentParser()
ap.add_argument("project")
ap.add_argument("--source", action="append", default=[], help="名字=文件夹，可以多次")
ap.add_argument("--music", default="")
ap.add_argument("--title", default="")
a = ap.parse_args()
d = pathlib.Path(a.project).resolve()
if (d / "project.json").exists():
    die(f"{d} 已经是工程了（有 project.json）")
for sub in ("vo", "work", "成片", "素材"):
    (d / sub).mkdir(parents=True, exist_ok=True)
proj = json.loads((SKILL / "templates/project.example.json").read_text(encoding="utf-8"))
proj["sources"] = {}
for s in a.source:
    if "=" not in s:
        die(f"--source 写成 名字=文件夹：{s}")
    k, v = s.split("=", 1)
    if not pathlib.Path(v).expanduser().is_dir():
        die(f"文件夹不存在：{v}")
    proj["sources"][k.strip()] = dict(dir=str(pathlib.Path(v).expanduser().resolve()), lut="", deflicker=False, temperature=0,
                                      contrast=1.04, saturation=1.08)
if a.music:
    proj["music"]["file"] = str(pathlib.Path(a.music).expanduser().resolve())
if a.title:
    proj["brand"]["series"] = a.title
proj["name"] = d.name
save_project(d, proj)
shutil.copy2(SKILL / "templates/edit_skeleton.py", d / "edit.py")
print("工程建好了：", d)
print("下一步：inventory.py 盘点素材 → 写 剪辑方案.md 给用户确认 → beats.py → vo.py → 写 edit.py → cut.py --plan")
