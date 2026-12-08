#!/usr/bin/env python3
"""抖音视频进 PPT：按关键词搜（或给分享链接），挑好下载 mp4 + 封面，内容文件里用 k.video() 插进去。

  python3 douyin_clip.py search "AI 海报" <工作目录> [--n 20] [--sort 1] [--days 0]
  python3 douyin_clip.py get <工作目录> 3 7 --out PPT/assets/video
  python3 douyin_clip.py link "https://v.douyin.com/xxxx/" --out PPT/assets/video

- 走 TikHub 接口（计费，按次扣）。Token 读取顺序：环境变量 TIKHUB_TOKEN → ~/.deiskill/config.json 的 tikhub.token。
  没配就停下，告诉讲者去 tikhub.io 拿 token；401 / 余额不足也停，不换接口硬试。
- search：结果写 <工作目录>/dy_catalog.json（标题、作者、点赞、评论、时长、链接），封面拼成 dy_sheet.jpg（带序号）挑图用。
  --sort：0 综合 / 1 最多点赞 / 2 最新；--days：0 不限 / 1 / 7 / 180。
- get / link：下无水印 mp4（dy_<序号>.mp4）和封面（dy_<序号>_cover.jpg），追加写 --out/来源.md。
- 用法规矩（references/images.md §6）：别人的视频只做课堂示范，页上署「抖音 @作者」，讲稿里说出处；
  只截要讲的那几秒（ffmpeg -ss -t），不整条放；PPT 要公开发布前换掉。
"""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

API = "https://api.tikhub.io"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126 Safari/537.36"


def token():
    t = os.environ.get("TIKHUB_TOKEN")
    if not t:
        try:
            c = json.load(open(os.path.expanduser("~/.deiskill/config.json"), encoding="utf-8"))
            t = (c.get("tikhub") or {}).get("token")
        except Exception:
            t = None
    if not t:
        sys.exit("没有 TikHub Token：设环境变量 TIKHUB_TOKEN，或写进 ~/.deiskill/config.json 的 tikhub.token（tikhub.io 注册后拿）。")
    return t


def api(path, params):
    req = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(params), headers={"Authorization": "Bearer " + token(), "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read()[:300].decode("utf-8", "ignore")
        if e.code in (401, 402, 403):
            sys.exit(f"TikHub 拒绝（{e.code}）：token 失效或余额不足，先处理再来。{body}")
        raise RuntimeError(f"{e.code} {body}")


def awemes(o):
    """接口返回里找出所有 aweme 对象（不同端点包的层数不一样）"""
    out = []
    def walk(v):
        if isinstance(v, dict):
            if v.get("aweme_id") and isinstance(v.get("video"), dict):
                out.append(v); return
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(o)
    return out


def first(urls):
    return (urls or {}).get("url_list", [None])[0] if isinstance(urls, dict) else None


def parse(a):
    v, st, au = a.get("video") or {}, a.get("statistics") or {}, a.get("author") or {}
    play = first(v.get("play_addr")) or ""
    br = v.get("bit_rate") or []
    if br:  # 码率最高的那档
        best = max(br, key=lambda b: b.get("bit_rate") or 0)
        play = first(best.get("play_addr")) or play
    return {"id": a.get("aweme_id"), "title": (a.get("desc") or "").strip(), "author": au.get("nickname", ""),
            "likes": st.get("digg_count", 0), "comments": st.get("comment_count", 0),
            "duration": round((v.get("duration") or 0) / 1000, 1), "w": v.get("width"), "h": v.get("height"),
            "url": f"https://www.douyin.com/video/{a.get('aweme_id')}", "play": play.replace("playwm", "play"),
            "cover": first(v.get("origin_cover")) or first(v.get("cover"))}


def search(a):
    os.makedirs(a.dir, exist_ok=True)
    p = {"keyword": a.keyword, "offset": 0, "count": min(a.n, 20), "sort_type": a.sort, "publish_time": a.days, "filter_duration": 0}
    try:
        d = api("/api/v1/douyin/web/fetch_video_search_result", p)
    except RuntimeError as e:
        print("视频搜索接口失败，换综合搜索：", e)
        d = api("/api/v1/douyin/web/fetch_general_search_result", p)
    rows = [parse(x) for x in awemes(d)][: a.n]
    if not rows:
        sys.exit("没搜到：换个关键词，或去掉 --days 限制。")
    tdir = os.path.join(a.dir, "dy_thumbs"); os.makedirs(tdir, exist_ok=True)
    for i, r in enumerate(rows):
        r["no"] = f"{i:02d}"
        if r["cover"]:
            try:
                urllib.request.urlretrieve(r["cover"], os.path.join(tdir, r["no"] + ".jpg"))
            except Exception:
                pass
        print(f"  {r['no']}  赞 {r['likes']:>7}  {r['duration']:>5}s  @{r['author'][:10]:<10} {r['title'][:40]}")
    json.dump(rows, open(os.path.join(a.dir, "dy_catalog.json"), "w"), ensure_ascii=False, indent=1)
    sheet(rows, tdir, os.path.join(a.dir, "dy_sheet.jpg"))
    print(f"→ 看 {os.path.join(a.dir, 'dy_sheet.jpg')} 挑，再 get（播放地址有时效，挑完尽快下）")


def sheet(rows, tdir, out):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    th, cols = 300, 6
    s = Image.new("RGB", (cols * (th + 10), ((len(rows) + cols - 1) // cols) * (th + 10)), "white"); d = ImageDraw.Draw(s)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    except Exception:
        font = ImageFont.load_default()
    for i, r in enumerate(rows):
        x, y = (i % cols) * (th + 10), (i // cols) * (th + 10)
        f = os.path.join(tdir, r["no"] + ".jpg")
        if os.path.exists(f):
            im = Image.open(f).convert("RGB"); im.thumbnail((th, th)); s.paste(im, (x + (th - im.width) // 2, y + (th - im.height) // 2))
        d.rectangle([x, y, x + 52, y + 38], fill="black"); d.text((x + 8, y + 4), r["no"], fill="white", font=font)
    s.save(out, quality=80)


def save(r, out, no):
    os.makedirs(out, exist_ok=True)
    mp4, cov = os.path.join(out, f"dy_{no}.mp4"), os.path.join(out, f"dy_{no}_cover.jpg")
    req = urllib.request.Request(r["play"], headers={"User-Agent": UA, "Referer": "https://www.douyin.com/"})
    with urllib.request.urlopen(req, timeout=120) as f:
        open(mp4, "wb").write(f.read())
    if r.get("cover"):
        try:
            urllib.request.urlretrieve(r["cover"], cov)
        except Exception:
            pass
    log = os.path.join(out, "来源.md")
    new = not os.path.exists(log)
    with open(log, "a", encoding="utf-8") as f:
        if new:
            f.write("# 视频来源（抖音公开作品，课堂示范用；公开发布前换掉）\n\n| 文件 | 作者 | 标题 | 点赞 | 原链接 |\n|---|---|---|---|---|\n")
        f.write(f"| dy_{no}.mp4 | @{r['author']} | {r['title'][:40]} | {r['likes']} | {r['url']} |\n")
    print(f"  ✓ dy_{no}.mp4  {r['duration']}s  @{r['author']}")


def get(a):
    rows = {r["no"]: r for r in json.load(open(os.path.join(a.dir, "dy_catalog.json"), encoding="utf-8"))}
    for n in a.nos:
        r = rows.get(f"{int(n):02d}")
        if not r:
            print("没有序号", n); continue
        try:
            save(r, a.out, r["no"])
        except Exception as e:
            print("下载失败（地址可能过期，重新 search）：", n, e)
        time.sleep(0.5)


def link(a):
    d = api("/api/v1/douyin/app/v3/fetch_one_video_by_share_url", {"share_url": a.url})
    xs = awemes(d)
    if not xs:
        sys.exit("这个链接没解析出视频。")
    r = parse(xs[0])
    save(r, a.out, a.name or str(r["id"])[-6:])


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search"); s.add_argument("keyword"); s.add_argument("dir")
    s.add_argument("--n", type=int, default=20); s.add_argument("--sort", type=int, default=1, choices=[0, 1, 2]); s.add_argument("--days", type=int, default=0)
    g = sp.add_parser("get"); g.add_argument("dir"); g.add_argument("nos", nargs="+"); g.add_argument("--out", required=True)
    l = sp.add_parser("link"); l.add_argument("url"); l.add_argument("--out", required=True); l.add_argument("--name")
    a = ap.parse_args()
    {"search": search, "get": get, "link": link}[a.cmd](a)


if __name__ == "__main__":
    main()
