#!/usr/bin/env python3
"""无版权实拍图（CC0 / 公有领域）：走 Openverse 公开接口搜，挑好再下原图，自动写来源清单。

  python3 cc0.py search "printing shop poster" <工作目录> [--n 24] [--source rawpixel,stocksnap,wikimedia] [--min-w 1200] [--orient tall|wide|square]
  python3 cc0.py get <工作目录> 3 7 12 --out PPT/assets/photos

- search：只搜 cc0 + pdm（公有领域）两种许可；默认只要 rawpixel、StockSnap、Wikimedia 三个来源
  （Flickr 上常有人把电影海报、商标图标成 CC0，不可信，要用加 --source all 并逐张核对）。
  结果写进 <工作目录>/cc0_catalog.json，缩略图拼成 cc0_sheet.jpg（带序号），挑图看这张。
- get：按序号下原图到 --out，文件名 cc0_<序号>_<来源>.jpg，追加写 --out/来源.md（标题、作者、许可、原页面）。
- 关键词用英文搜得多；搜中文场景（菜市场、社区活动）先翻成英文。

为什么不直接爬图库网站：Unsplash、Pexels 拦自动化，之前直接抓页面触发过风控。
Openverse 是 WordPress 基金会的公开检索接口，匿名可用但有频率限制：遇到 429 就停，隔一阵再来，不换 IP、不伪装。
"""
import argparse, json, os, sys, time, urllib.parse, urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

API = "https://api.openverse.org/v1/images/"
UA = {"User-Agent": "dei-ppt/1.0 (classroom slides; CC0 image search)"}


def http(url, path=None):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 429:
            sys.exit("Openverse 返回 429（请求太频繁）：停一阵再搜，不要绕过。")
        raise
    if path:
        open(path, "wb").write(data)
    return data


def search(a):
    os.makedirs(a.dir, exist_ok=True)
    q = {"q": a.query, "license": "cc0,pdm", "page_size": min(a.n * 2, 80), "mature": "false"}
    if a.source != "all":
        q["source"] = a.source
    if a.orient:
        q["aspect_ratio"] = a.orient
    d = json.loads(http(API + "?" + urllib.parse.urlencode(q)))
    rows = [r for r in d.get("results", []) if (r.get("width") or 0) >= a.min_w][: a.n]
    if not rows:
        sys.exit(f"没搜到（共 {d.get('result_count', 0)} 条，过滤后 0）：换个英文关键词，或放宽 --min-w / --source all")
    cat = []
    tdir = os.path.join(a.dir, "cc0_thumbs"); os.makedirs(tdir, exist_ok=True)
    for i, r in enumerate(rows):
        no = f"{i:02d}"
        t = os.path.join(tdir, no + ".jpg")
        try:
            http(r.get("thumbnail") or r["url"], t)
        except Exception as e:
            print("缩略图失败", no, e); t = None
        cat.append({"no": no, "title": r.get("title"), "creator": r.get("creator"), "license": r.get("license"),
                    "license_url": r.get("license_url"), "source": r.get("source"), "page": r.get("foreign_landing_url"),
                    "url": r.get("url"), "w": r.get("width"), "h": r.get("height"), "thumb": t})
        time.sleep(0.3)
    json.dump({"query": a.query, "items": cat}, open(os.path.join(a.dir, "cc0_catalog.json"), "w"), ensure_ascii=False, indent=1)
    sheet(cat, os.path.join(a.dir, "cc0_sheet.jpg"))
    for c in cat:
        print(f"  {c['no']}  {c['w']}×{c['h']}  {c['source']:<10} {c['license']}  {(c['title'] or '')[:50]}")
    print(f"→ 看 {os.path.join(a.dir, 'cc0_sheet.jpg')} 挑图，再 get")


def sheet(cat, out):
    from PIL import Image, ImageDraw, ImageFont
    th, cols = 320, 6
    W = cols * (th + 10); H = ((len(cat) + cols - 1) // cols) * (th + 10)
    s = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(s)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
    except Exception:
        font = ImageFont.load_default()
    for i, c in enumerate(cat):
        x, y = (i % cols) * (th + 10), (i // cols) * (th + 10)
        if c["thumb"]:
            try:
                im = Image.open(c["thumb"]).convert("RGB"); im.thumbnail((th, th))
                s.paste(im, (x + (th - im.width) // 2, y + (th - im.height) // 2))
            except Exception:
                pass
        d.rectangle([x, y, x + 56, y + 40], fill="black"); d.text((x + 8, y + 4), c["no"], fill="white", font=font)
    s.save(out, quality=80)


def get(a):
    cat = {c["no"]: c for c in json.load(open(os.path.join(a.dir, "cc0_catalog.json")))["items"]}
    os.makedirs(a.out, exist_ok=True)
    log = os.path.join(a.out, "来源.md")
    new = not os.path.exists(log)
    with open(log, "a") as f:
        if new:
            f.write("# 图片来源（CC0 / 公有领域，经 Openverse 检索）\n\n| 文件 | 标题 | 作者 | 许可 | 原页面 |\n|---|---|---|---|---|\n")
        for n in a.nos:
            c = cat.get(f"{int(n):02d}")
            if not c:
                print("没有序号", n); continue
            fn = f"cc0_{c['no']}_{c['source']}.jpg"
            try:
                http(c["url"], os.path.join(a.out, fn))
            except Exception as e:
                print("下载失败", n, e); continue
            f.write(f"| {fn} | {c['title']} | {c['creator'] or '—'} | {c['license']} | {c['page']} |\n")
            print("  ✓", fn)
            time.sleep(0.5)
    print(f"→ {a.out}（来源写在 来源.md；用之前逐张看一遍，图要和页上说的东西对得上）")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search"); s.add_argument("query"); s.add_argument("dir")
    s.add_argument("--n", type=int, default=24); s.add_argument("--source", default="rawpixel,stocksnap,wikimedia")
    s.add_argument("--min-w", type=int, default=1200); s.add_argument("--orient", choices=["tall", "wide", "square"])
    g = sp.add_parser("get"); g.add_argument("dir"); g.add_argument("nos", nargs="+"); g.add_argument("--out", required=True)
    a = ap.parse_args()
    search(a) if a.cmd == "search" else get(a)


if __name__ == "__main__":
    main()
