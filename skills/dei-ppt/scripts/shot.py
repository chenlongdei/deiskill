#!/usr/bin/env python3
"""PPT 用的证据截图：自己去截，截完做成圆角 PNG。

  python3 shot.py page <网址> <输出.png> [--browser chrome|edge|brave|dia|firefox|safari] [--selector CSS] [--full] [--width 1440 --height 900] [--wait 3]
  python3 shot.py round <输入图> <输出.png> [--crop x0,y0,x1,y1] [--radius 28] [--max 2400]
  python3 shot.py quote <网址> <输出前缀> "<原文里的一句话>" [--title h1] [--no-mark] [--browser ...]

- quote：数字证据页用。打开原报道，把那句话标黄，截它所在的整段（<前缀>_para.png），
  再单独截文章标题（<前缀>_title.png）。找不到这句话就报错：说明引文和原文对不上，先核对，不要改字凑。
  403 / 要验证的网站不绕过，改用 web-fetch 读原文核对文字，页面上只放文字引用。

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


MARK_JS = """([key, mark]) => {
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
  while ((n = w.nextNode())) { const i = n.data.indexOf(key); if (i < 0) continue;
    const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + key.length);
    const m = document.createElement('mark'); m.id = '__q';
    m.style.background = mark ? '#FFE14D' : 'transparent'; m.style.color = 'inherit'; m.style.padding = '0 2px';
    r.surroundContents(m);
    let p = m.parentElement; while (p && p.getBoundingClientRect().height < 40) p = p.parentElement;
    p.scrollIntoView({ block: 'center' }); return true; }
  return false; }"""
BOX_JS = """() => { let p = document.getElementById('__q').parentElement;
  while (p && p.getBoundingClientRect().height < 40) p = p.parentElement;
  const b = p.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; }"""


def quote(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": a.width, "height": 900}, device_scale_factor=2, locale="zh-CN")
        if a.browser:
            ctx.add_cookies(browser_cookies(a.browser, a.url))
        pg = ctx.new_page()
        pg.goto(a.url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(a.wait)
        try:
            pg.locator(a.title).first.screenshot(path=a.out + "_title.png")
            print("标题：", a.out + "_title.png")
        except Exception as e:
            print("没截到标题（换个 --title 选择器）：", e)
        if not pg.evaluate(MARK_JS, [a.key, not a.no_mark]):
            b.close()
            sys.exit(f"原文里找不到「{a.key}」：引文和原文对不上，先核对原话（注意全角半角、空格）")
        time.sleep(0.5)
        x, y, w, h = pg.evaluate(BOX_JS)
        pg.screenshot(path=a.out + "_para.png", clip={"x": max(0, x - 16), "y": max(0, y - 12), "width": w + 32, "height": h + 24})
        print("原文段落：", a.out + "_para.png")
        b.close()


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
    q = sub.add_parser("quote"); q.add_argument("url"); q.add_argument("out"); q.add_argument("key")
    q.add_argument("--title", default="h1"); q.add_argument("--no-mark", action="store_true"); q.add_argument("--browser")
    q.add_argument("--width", type=int, default=1100); q.add_argument("--wait", type=float, default=3)
    a = ap.parse_args()
    {"page": page, "round": round_, "quote": quote}[a.cmd](a)


if __name__ == "__main__":
    main()
