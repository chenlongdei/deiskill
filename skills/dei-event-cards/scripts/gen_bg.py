#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给每个人生成一张专属插画底图（APIMart 的 GPT-Image），存到 <卡片文件夹>/插画底图/<id>.png。

用法（Windows 上 python3 通常换成 python）：
  python3 scripts/gen_bg.py <卡片文件夹>                    缺哪张生成哪张
  python3 scripts/gen_bg.py <卡片文件夹> --only 04_嘉木 --force   重画某个人
  可选：--quality medium|high（默认 high）  --model gpt-image-2.6-flare

提示词 = event.json 的 image_style（整体风格和构图硬性要求）+ people.json 每人的 scene（她的专属场景）。
key 读取顺序：环境变量 APIMART_API_KEY → 本 Skill 的 config.json 的 apimart_api_key → ~/.config/apimart/key。
每张约 2,500 tokens；开跑前把张数告诉用户。
"""
import os, sys, json, time, pathlib, urllib.request, urllib.error, concurrent.futures as cf

os.environ.setdefault("PYTHONUTF8", "1")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

API = "https://api.apimart.ai/v1"
HERE = pathlib.Path(__file__).resolve().parent


def key():
    k = os.environ.get("APIMART_API_KEY", "").strip()
    cfg = HERE.parent / "config.json"
    if not k and cfg.exists():
        k = (json.loads(cfg.read_text(encoding="utf-8")).get("apimart_api_key") or "").strip()
    alt = pathlib.Path.home() / ".config" / "apimart" / "key"
    if not k and alt.exists():
        k = alt.read_text(encoding="utf-8").strip()
    if not k:
        sys.exit("缺 APIMart key：设环境变量 APIMART_API_KEY，或写进本 Skill 的 config.json（apimart_api_key）")
    return k


def req(k, method, path, body=None):
    r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                               headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as f:
        return json.load(f)


def one(k, p, style, out, model, quality):
    path = out / f"{p['id']}.png"
    if path.exists() and "--force" not in sys.argv:
        return p["id"], "已存在，跳过"
    if not p.get("scene"):
        return p["id"], "people.json 里没有 scene，跳过"
    body = {"model": model, "prompt": style + "\n\n" + p["scene"], "size": "3:4", "resolution": "2k",
            "quality": quality, "n": 1, "output_format": "png"}
    try:
        tid = req(k, "POST", "/images/generations", body)["data"][0]["task_id"]
    except urllib.error.HTTPError as e:
        msg = e.read()[:300].decode("utf-8", "replace")
        return p["id"], f"提交失败 {e.code}（401 是 key 错，402/余额字样是余额不足）{msg}"
    for _ in range(120):
        time.sleep(4)
        d = req(k, "GET", f"/tasks/{tid}?language=zh")["data"]
        if d.get("status") == "completed":
            url = d["result"]["images"][0]["url"]
            urllib.request.urlretrieve(url[0] if isinstance(url, list) else url, path)
            return p["id"], f"ok tokens={d.get('usage', {}).get('total_tokens')}"
        if d.get("status") == "failed":
            return p["id"], f"失败 {d.get('error')}"
    return p["id"], f"超时 task={tid}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__); sys.exit(1)
    root = pathlib.Path(args[0]).expanduser().resolve()
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    only = set(arg("--only", "").split(",")) - {""}
    ev = json.loads((root / "event.json").read_text(encoding="utf-8"))
    people = [p for p in json.loads((root / "people.json").read_text(encoding="utf-8")) if not only or p["id"] in only]
    out = root / "插画底图"; out.mkdir(exist_ok=True)
    k = key()
    model, quality = arg("--model", "gpt-image-2.6-flare"), arg("--quality", "high")
    print(f"生成 {len(people)} 张，模型 {model}，质量 {quality}")
    with cf.ThreadPoolExecutor(4) as ex:
        for pid, msg in ex.map(lambda p: one(k, p, ev["image_style"], out, model, quality), people):
            print(pid, msg, flush=True)


if __name__ == "__main__":
    main()
