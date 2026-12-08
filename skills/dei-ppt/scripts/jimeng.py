#!/usr/bin/env python3
"""从即梦「探索」抓公开作品：图（或视频）+ 作者 + 原提示词，做 PPT 示范图用。

  python3 jimeng.py <输出目录> [--tab 平面设计] [--sub 海报] [--n 40] [--video] [--min-fav 0] [--scroll 6]

- 打开 https://jimeng.jianying.com/ai-tool/explore（不登录），点分类标签，往下滚，
  从页面自己发的 get_explore 接口里读数据：标题、作者、收藏数、模型、原提示词、原图地址。
- 输出：
    jm_<序号>.jpg / .mp4      原图（或视频），序号按收藏数从高到低
    catalog.json             全部字段（id、作者、提示词、模型、收藏、宽高、文件名）
    authors.json             序号 → 作者，内容文件里署名用
    来源与原提示词.md          给讲者看的清单
    sheet.jpg                带序号的缩略图拼图，挑图用
- 下一步：挑中的用 `shot.py round jm_013.jpg r/jm_013.png --radius 28` 做成圆角，放进 PPT/assets/r/。

规矩（2026-12-07 嘉欣海报课定下）：
- 只抓公开展示的作品，每张图在 PPT 上署「@作者」，清单里写「即梦公开作品，课堂示范用」。PPT 要公开发布，先换成讲者自己的图。
- 签名地址原样用，不改参数（改了会 403）。
- 只开一个浏览器、正常滚动；被要求登录、验证或返回空数据就停下说明，不换 UA、不绕风控。
依赖：pip install playwright pillow && python3 -m playwright install chromium
"""
import argparse, asyncio, json, os, sys, urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

URL = "https://jimeng.jianying.com/ai-tool/explore"


def find_video(o):
    """视频作品里找一个能下的 mp4 地址（字段名各版本不一样，按值找）"""
    best = None
    def walk(v, k=""):
        nonlocal best
        if isinstance(v, dict):
            for kk, vv in v.items():
                walk(vv, kk)
        elif isinstance(v, list):
            for vv in v:
                walk(vv, k)
        elif isinstance(v, str) and v.startswith("http") and ("video" in k.lower() or "mp4" in v) and "cover" not in k.lower():
            if best is None or ("origin" in k.lower() and "origin" not in best[0]):
                best = (k.lower(), v)
    walk(o)
    return best[1] if best else None


def parse(item, video):
    ca, au = item.get("common_attr") or {}, item.get("author") or {}
    aip = item.get("aigc_image_params") or {}
    p = aip.get("text2image_params") or aip.get("text2video_params") or {}
    vp = item.get("aigc_video_params") or {}
    prompt = p.get("prompt") or aip.get("reference_prompt") or ""
    if not prompt:  # 视频作品的提示词在别处
        for key in ("text_to_video_params", "video_gen_inputs"):
            v = vp.get(key)
            if isinstance(v, dict):
                prompt = v.get("prompt") or ""
                gi = v.get("video_gen_inputs") or []
                if not prompt and gi and isinstance(gi, list):
                    prompt = gi[0].get("prompt", "")
    model = ((p.get("model_config") or {}).get("model_name")) or ""
    imgs = (item.get("image") or {}).get("large_images") or []
    src = find_video(item.get("video") or {}) if video else (imgs[0].get("image_url") if imgs else None)
    src = src or ca.get("cover_url")
    w = (imgs[0].get("width") if imgs else 0) or ca.get("cover_width") or 0
    h = (imgs[0].get("height") if imgs else 0) or ca.get("cover_height") or 0
    return {
        "id": ca.get("id"), "title": ca.get("title", ""), "author": au.get("name", ""),
        "favorite": (item.get("statistic") or {}).get("favorite_num", 0), "model": model,
        "prompt": prompt, "src": src, "cover": ca.get("cover_url"), "w": w, "h": h,
        "kind": "video" if video and src and src != ca.get("cover_url") else "image",
    }


async def grab(a):
    from playwright.async_api import async_playwright
    items, seen = [], set()
    async with async_playwright() as p:
        b = await p.chromium.launch(headless=not a.headful)
        pg = await b.new_page(viewport={"width": 1440, "height": 900})

        async def on_resp(r):
            if "get_explore" not in r.url:
                return
            try:
                d = json.loads(await r.text())
            except Exception:
                return
            for it in (d.get("data") or {}).get("item_list") or []:
                x = parse(it, a.video)
                if x["id"] and x["id"] not in seen and x["src"]:
                    seen.add(x["id"]); items.append(x)
        pg.on("response", on_resp)
        await pg.goto(URL, wait_until="domcontentloaded")
        await pg.wait_for_timeout(5000)
        for name in [a.tab, a.sub]:
            if not name:
                continue
            try:
                await pg.get_by_text(name, exact=True).first.click(timeout=8000)
                await pg.wait_for_timeout(4000)
            except Exception:
                print(f"找不到标签「{name}」，按当前页继续（页面结构可能改了，可加 --headful 看一眼）")
        for _ in range(a.scroll):
            if len(items) >= a.n * 2:
                break
            await pg.mouse.wheel(0, 3000)
            await pg.wait_for_timeout(2500)
        await b.close()
    return items


def sheet(rows, out):
    from PIL import Image, ImageDraw, ImageFont
    th, cols = 360, 8
    tiles = []
    for r in rows:
        f = os.path.join(out, r["file"] if r["kind"] == "image" else r["thumb"])
        try:
            im = Image.open(f).convert("RGB")
        except Exception:
            continue
        im.thumbnail((th, th)); tiles.append((r["no"], im))
    if not tiles:
        return
    W = cols * (th + 10); H = ((len(tiles) + cols - 1) // cols) * (th + 10)
    s = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(s)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 34)
    except Exception:
        font = ImageFont.load_default()
    for i, (no, im) in enumerate(tiles):
        x, y = (i % cols) * (th + 10), (i // cols) * (th + 10)
        s.paste(im, (x + (th - im.width) // 2, y + (th - im.height) // 2))
        d.rectangle([x, y, x + 80, y + 44], fill="black"); d.text((x + 8, y + 4), no, fill="white", font=font)
    s.save(os.path.join(out, "sheet.jpg"), quality=80)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--tab", default="平面设计", help="探索页的一级标签，如 平面设计 / 插画 / 电商 / 视频")
    ap.add_argument("--sub", default="", help="二级标签，如 海报")
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--video", action="store_true", help="下视频（mp4）而不是图")
    ap.add_argument("--min-fav", type=int, default=0)
    ap.add_argument("--scroll", type=int, default=8)
    ap.add_argument("--headful", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    items = asyncio.run(grab(a))
    if not items:
        sys.exit("没抓到作品：可能要求登录或验证了。不要绕过，改用截图或换图源（见 references/images.md）。")
    items = [x for x in items if x["favorite"] >= a.min_fav and (x["kind"] == "video") == a.video]
    items.sort(key=lambda x: -x["favorite"])
    rows = []
    for i, x in enumerate(items[: a.n]):
        no = f"{i:03d}"
        ext = ".mp4" if x["kind"] == "video" else ".jpg"
        x.update(no=no, file=f"jm_{no}{ext}")
        try:
            urllib.request.urlretrieve(x["src"], os.path.join(a.out, x["file"]))
            if x["kind"] == "video" and x["cover"]:
                x["thumb"] = f"jm_{no}_cover.jpg"; urllib.request.urlretrieve(x["cover"], os.path.join(a.out, x["thumb"]))
        except Exception as e:
            print("下载失败", no, e); continue
        if x["kind"] == "image":
            try:
                from PIL import Image
                im = Image.open(os.path.join(a.out, x["file"]))
                if im.format != "JPEG":
                    im.convert("RGB").save(os.path.join(a.out, x["file"]), quality=92)
                x["w"], x["h"] = im.size
            except Exception:
                pass
        rows.append(x)
    json.dump(rows, open(os.path.join(a.out, "catalog.json"), "w"), ensure_ascii=False, indent=1)
    json.dump({r["no"]: r["author"] for r in rows}, open(os.path.join(a.out, "authors.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "来源与原提示词.md"), "w") as f:
        f.write(f"# 即梦公开作品（{a.tab}{' › ' + a.sub if a.sub else ''}）\n\n> 抓自 {URL}，课堂示范用，PPT 上每张署「@作者」。公开发布前换成自己的图。\n\n")
        for r in rows:
            f.write(f"## {r['file']}｜{r['title']}\n\n- 作者：@{r['author']}　收藏 {r['favorite']}　模型 {r['model']}　id {r['id']}\n- 尺寸：{r['w']}×{r['h']}\n\n```\n{r['prompt']}\n```\n\n")
    sheet(rows, a.out)
    print(f"抓到 {len(rows)} 个 → {a.out}（看 sheet.jpg 挑图，序号对应 jm_<序号>）")


if __name__ == "__main__":
    main()
