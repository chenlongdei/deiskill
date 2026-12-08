#!/usr/bin/env python3
"""IconPark 图标（字节跳动，Apache-2.0，可商用）：按中文搜，下成指定颜色的透明 PNG，放进 PPT。

  python3 icons.py search 海报 打印 二维码            # 按中文名 / 标签 / 英文名搜，列出 name 和中文名
  python3 icons.py get picture printer qrcode --out PPT/assets/icons [--color 111111] [--size 512] [--stroke 4]
  python3 icons.py get picture --out ... --color FFFFFF   # 黑底卡片上用白色

- 图标清单（2658 个，带中文名和标签）和 SVG 源文件走 jsDelivr 拿 GitHub 上的 bytedance/IconPark，缓存在 ~/.cache/dei-ppt/iconpark/。
- 一律转成线性单色（outline）：原图的蓝色、白色填充去掉，线条换成 --color。黑白版默认 111111。
- 输出 <name>.png（透明底、正方形），同目录放一份许可说明。内容文件里用 pic(s, "icons/picture.png", x, y, d, d)。
- 用法上的规矩见 references/images.md：图标只当「标记」用（卡片角标、步骤编号旁），不拿图标凑页面；同一页大小、颜色、线宽统一。
依赖：pip install playwright && python3 -m playwright install chromium
"""
import argparse, asyncio, json, os, re, sys, urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CDN = "https://cdn.jsdelivr.net/gh/bytedance/IconPark@master"
CACHE = os.path.expanduser("~/.cache/dei-ppt/iconpark")
LICENSE = "IconPark 图标：https://github.com/bytedance/IconPark ，Apache License 2.0，可商用，保留本说明即可。\n"


def fetch(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with urllib.request.urlopen(url, timeout=30) as r:
            open(path, "wb").write(r.read())
    return open(path, encoding="utf-8").read()


def catalog():
    return json.loads(fetch(CDN + "/packages/svg/icons.json", os.path.join(CACHE, "icons.json")))


def search(words):
    cat = catalog()
    for w in words:
        hits = [i for i in cat if w.lower() in i["name"] or w in i["title"] or any(w in t for t in i.get("tag", []))]
        hits.sort(key=lambda i: (w != i["title"], w not in i["title"], len(i["title"])))
        print(f"\n「{w}」{len(hits)} 个：")
        for i in hits[:15]:
            print(f"  {i['name']:<24} {i['title']}　（{i['categoryCN']}；{'、'.join(i.get('tag', [])[:5])}）")


def outline(svg, color, stroke):
    svg = re.sub(r'\swidth="[^"]*"', ' width="100%"', svg, count=1)
    svg = re.sub(r'\sheight="[^"]*"', ' height="100%"', svg, count=1)
    # 线条：所有非 none 的 stroke 换成目标色
    svg = re.sub(r'stroke="(?!none)[^"]*"', f'stroke="#{color}"', svg)
    # 填充：黑色实心保留为目标色（如实心圆点），其余颜色（蓝、白）去掉，变成线性图标
    def fill(m):
        v = m.group(1).lower()
        return f'fill="#{color}"' if v in ("black", "#000", "#000000", "#333", "#333333") else 'fill="none"'
    svg = re.sub(r'fill="(?!none)([^"]*)"', fill, svg)
    svg = svg.replace('<svg ', '<svg fill="none" ', 1) if 'fill="none"' not in svg.split(">")[0] else svg
    if stroke:
        svg = re.sub(r'stroke-width="[^"]*"', f'stroke-width="{stroke}"', svg)
    return svg


async def render(jobs, size):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": size, "height": size})
        for svg, out in jobs:
            await pg.set_content(f'<html><body style="margin:0;background:transparent">'
                                 f'<div style="width:{size}px;height:{size}px">{svg}</div></body></html>')
            await pg.screenshot(path=out, omit_background=True, clip={"x": 0, "y": 0, "width": size, "height": size})
        await b.close()


def get(names, out, color, size, stroke):
    cat = {i["name"]: i for i in catalog()}
    os.makedirs(out, exist_ok=True)
    jobs = []
    for n in names:
        if n not in cat:
            print(f"没有 {n}：先 search 一下"); continue
        i = cat[n]
        raw = fetch(f"{CDN}/source/{i['category']}/{n}.svg", os.path.join(CACHE, "svg", f"{n}.svg"))
        jobs.append((outline(raw, color.lstrip("#").upper(), stroke), os.path.join(out, f"{n}.png")))
        print(f"  {n} → {i['title']}")
    if jobs:
        asyncio.run(render(jobs, size))
        open(os.path.join(out, "LICENSE_IconPark.txt"), "w").write(LICENSE)
        print(f"{len(jobs)} 个图标 → {out}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search"); s.add_argument("words", nargs="+")
    g = sp.add_parser("get"); g.add_argument("names", nargs="+"); g.add_argument("--out", required=True)
    g.add_argument("--color", default="111111"); g.add_argument("--size", type=int, default=512); g.add_argument("--stroke", type=float, default=0)
    a = ap.parse_args()
    if a.cmd == "search":
        search(a.words)
    else:
        get(a.names, a.out, a.color, a.size, a.stroke)


if __name__ == "__main__":
    main()
