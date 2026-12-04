#!/usr/bin/env python3
"""PPT 用的证据截图：自己去截，截完做成圆角 PNG。

  python3 shot.py page <网址> <输出.png> [--browser chrome|edge|brave|dia|firefox|safari] [--selector CSS] [--full] [--width 1440 --height 900] [--wait 3]
  python3 shot.py round <输入图> <输出.png> [--crop x0,y0,x1,y1] [--radius 28] [--max 2400]

- page：用 Playwright 打开网页截图。要登录的页面（社交账号、云文档、问卷后台）加 --browser，借讲者日常浏览器的登录态
  （需要 `pip install yt-dlp` 读取 cookies；macOS 第一次会弹钥匙串授权）。cookies 只在本机内存里用，不写盘、不外传。
- round：裁剪 + 圆角透明 PNG。截图里有他人姓名、手机号、头像的，先用 --crop 裁掉。
依赖：pip install playwright pillow && python3 -m playwright install chromium
"""
import argparse, os, sys, time
from urllib.parse import urlparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def browser_cookies(name, url):
    try:
        import yt_dlp.cookies as yc
    except ImportError:
        sys.exit("读登录态需要 yt-dlp：pip install yt-dlp")
    name = name.lower()
    if name == "dia":  # Dia 是 Chromium 内核，yt-dlp 不认识，按 Chrome 的读法换目录
        if sys.platform != "darwin":
            sys.exit("Dia 目前只支持 macOS")
        orig = yc._get_chromium_based_browser_settings
        def patched(n):
            if n == "chrome":
                return {"browser_dir": os.path.expanduser("~/Library/Application Support/Dia/User Data"), "keyring_name": "Dia", "supports_profiles": True}
            return orig(n)
        yc._get_chromium_based_browser_settings = patched
        name = "chrome"
    jar = yc.extract_cookies_from_browser(name)
    host = urlparse(url).hostname or ""
    root = ".".join(host.split(".")[-2:])
    out = []
    for c in jar:
        d = c.domain.lstrip(".")
        if not (host.endswith(d) or d.endswith(root)):
            continue
        item = {"name": c.name, "value": c.value, "domain": c.domain, "path": c.path or "/", "secure": bool(c.secure), "httpOnly": False, "sameSite": "Lax"}
        if c.expires:
            item["expires"] = float(c.expires)
        out.append(item)
    print(f"从 {name} 读到 {len(out)} 条 {root} 的 cookies")
    return out


def page(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": a.width, "height": a.height}, device_scale_factor=a.scale, locale="zh-CN")
        if a.browser:
            ctx.add_cookies(browser_cookies(a.browser, a.url))
        pg = ctx.new_page()
        pg.goto(a.url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(a.wait)
        if a.selector:
            pg.locator(a.selector).first.screenshot(path=a.out)
        else:
            pg.screenshot(path=a.out, full_page=a.full)
        b.close()
    print("截图：", a.out)


def round_(a):
    from PIL import Image, ImageDraw
    im = Image.open(a.src).convert("RGBA")
    if a.crop:
        im = im.crop(tuple(int(v) for v in a.crop.split(",")))
    if max(im.size) > a.max:
        k = a.max / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    r = a.radius if a.radius > 0 else round(min(im.size) * 0.035)
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=r, fill=255)
    im.putalpha(m)
    im.save(a.out)
    print(f"圆角图：{a.out}（{im.width}×{im.height}）")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("page"); s.add_argument("url"); s.add_argument("out")
    s.add_argument("--browser"); s.add_argument("--selector"); s.add_argument("--full", action="store_true")
    s.add_argument("--width", type=int, default=1440); s.add_argument("--height", type=int, default=900)
    s.add_argument("--scale", type=float, default=2); s.add_argument("--wait", type=float, default=3)
    r = sub.add_parser("round"); r.add_argument("src"); r.add_argument("out")
    r.add_argument("--crop"); r.add_argument("--radius", type=int, default=0); r.add_argument("--max", type=int, default=2400)
    a = ap.parse_args()
    page(a) if a.cmd == "page" else round_(a)


if __name__ == "__main__":
    main()
