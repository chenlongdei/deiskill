# 配图：先找真的，再找无版权的，再用图标，最后才自己画

来历：2026-12-07 嘉欣社区「AI 海报设计实战」课。v1 留了一堆灰色占位框，讲者说「整体很 low」「图片不需要我再挂」；
v2 改成即梦上的真作品 + 原报道截图，讲者评价「这次做的 PPT 非常不错」「把图片这件事基本搞通了」「排版很有设计感」。

**原则：PPT 上的图全部自己准备好，不留给讲者补。** 只有现场才有的东西（群二维码、课上实时跑出来的图）才留占位框，并写进课前准备清单。

**每个图、视频槽的优先级**（2026-12 两台电脑分别从海报课和一次企业分享得出同一结论，合并于此）：
真实结果 / 真作品 > 预制结果（自己先跑一遍截图；跑不了就用 HTML 写中性样式页面、无头浏览器截，`node scripts/redact/shoot.js 页面.html 图.png 1600 full 1.5`）> 版面示意（虚线框 + 角标「版面示意」+ 一行「实拍：……」提示）> 空框。
- **不用 AI 生成食物、产品、门店画面冒充实拍**；没有实拍就做版面示意。AI 生图只用于插画、概念图。
- 截图不画成某个具体产品的界面，除非真在那个产品里跑过。
- 数字口径：演示画面上的数 > 官方或平台公开的数 > 推算。推算的数页上标「推算」，自述的标「自报」，软文里的数不上 PPT。
- 讲者给了现成成片：优先嵌进 PPT（竖屏 9:16 单独排版，旁边列要点），先问店名、电话、出镜人能不能在公开场合放。

## 1. 按顺序选图源

| 顺序 | 什么时候用 | 工具 | 产出 |
|---|---|---|---|
| ① 现成真作品 | 讲 AI 作图、设计、某平台的玩法：用平台上公开的真作品当示范 | `scripts/jimeng.py`（即梦探索：图或视频 + 作者 + 原提示词） | `assets/jimeng/`，署名 `@作者` |
| ② 原文截图 | 数字、案例、政策、新闻：截原报道，把那句原话标黄 | `scripts/shot.py quote`（标黄段落 + 标题）、`shot.py page` | `assets/cases/`，页上写出处 |
| ③ 无版权实拍 | 讲生活场景、物料、实物（打印店、菜市场、商品） | `scripts/cc0.py`（Openverse，只要 CC0 / 公有领域） | `assets/photos/` + `来源.md` |
| ①b 网上视频 | 讲短视频、剪辑、平台玩法：放真实爆款片段当示范 | `scripts/douyin_clip.py`（TikHub 搜抖音 / 分享链接 → 无水印 mp4 + 封面）、`jimeng.py --video` | `assets/video/`，`k.video()` 嵌入，署「抖音 @作者」 |
| ④ 图标 | 只当标记用：卡片角标、步骤旁、流程节点 | `scripts/icons.py`（IconPark，Apache-2.0，2658 个，可中文搜） | `assets/icons/*.png` |
| ⑤ 自己生成 | 前面都没有、又必须有画面（插画、概念图）；且生图 key 有效、有余额 | `scripts/gen_images.py`（APIMart） | 先跑 1 张试 key，失效就跳过、告诉讲者 |

所有图最后都过一遍 `shot.py round` 做成圆角 PNG，放进 `assets/r/`。

## 2. 即梦作品（jimeng.py）

```bash
python3 scripts/jimeng.py PPT/assets/jimeng --tab 平面设计 --sub 海报 --n 40        # 图
python3 scripts/jimeng.py PPT/assets/jimeng_v --tab 视频 --n 10 --video            # 视频（mp4，带封面）
```

- 看 `sheet.jpg` 挑图；`来源与原提示词.md` 里每张都有原提示词，可以拿来做「拆零件」「对答案」页。
- **找「同一条提示词只改了一处」的几张**：按提示词相似度挑出来，做「只换主体和颜色」「只改描绘对象」这种对比页，比讲道理有说服力。
- 每张图下署「@作者」（`poster()` 的 credit）；封面上写一行「封面海报：即梦公开作品 @… @…」。
- 课前准备清单写明：课堂示范用；PPT 要公开发出去，先换成讲者自己的图。
- 签名地址原样下载，改参数会 403。要求登录、验证、返回空数据就停，不换 UA、不绕风控。

## 3. 原文截图（shot.py quote）

```bash
python3 scripts/shot.py quote <原报道网址> PPT/assets/cases/luban "已累计为20万企业、商家设计近600万张图片"
python3 scripts/shot.py round PPT/assets/cases/luban_para.png PPT/assets/r/luban_para.png --radius 20
```

- 引文必须在原文里逐字找得到，找不到就是引错了：先核对，不改字凑。
- 网站 403 / 要验证（如部分门户、问答社区）不绕过：用 web-fetch 读原文核对文字，页面上只放文字引用和出处。
- 数字证据页用 `k.proof()`：左边出处 + 大数字 + 一句话 + 原话，右边标题图 + 标黄段落。

## 4. 无版权实拍（cc0.py）

```bash
python3 scripts/cc0.py search "print shop" scratch/cc0 --orient wide
python3 scripts/cc0.py get scratch/cc0 3 7 --out PPT/assets/photos
```

- 只搜 CC0 和公有领域；默认来源 rawpixel、StockSnap、Wikimedia。Flickr 上常有人把电影海报、商标标成 CC0，不用。
- Unsplash、Pexels 拦自动化，之前直接爬页面触发过风控：**不爬图库网页**，只走 Openverse 接口；429 就停。
- 下载后逐张看：图和页上说的东西要对得上（商品名、场景）。

## 5. 图标（icons.py）

```bash
python3 scripts/icons.py search 打印 二维码 海报
python3 scripts/icons.py get printer two-dimensional-code --out PPT/assets/icons                 # 墨黑
python3 scripts/icons.py get printer --out PPT/assets/icons_w --color FFFFFF                     # 黑卡上用白色
```

- 一律线性单色，黑白版默认 111111；同一页大小、线宽一致（0.45–0.6 英寸）。
- 内容文件里 `k.icon(s, "printer", x, y, 0.5)`；白色版放 `icons/<name>_w.png` 或改 `o.dir`。
- 图标是标记，不是插图：一页最多一组；不拿图标填空白，不用 emoji 代替图标。

## 6. 视频（抖音 / 即梦）

```bash
python3 scripts/douyin_clip.py search "门店引流 团购" scratch/dy --sort 1 --days 180   # 按点赞排，看 dy_sheet.jpg 挑
python3 scripts/douyin_clip.py get scratch/dy 2 5 --out PPT/assets/video
python3 scripts/douyin_clip.py link "<讲者给的分享链接>" --out PPT/assets/video --name good_spa
ffmpeg -ss 00:00:03 -t 8 -i PPT/assets/video/dy_02.mp4 -c copy PPT/assets/video/dy_02_clip.mp4   # 只留要讲的几秒
```

- 内容文件里 `k.video(s, "video/dy_02_clip.mp4", x, y, w, h, { cover: "video/dy_02_cover.jpg", ratio: 9/16, credit: "抖音 @作者" })`：mp4 直接嵌进 PPTX，Keynote / PowerPoint 点一下就播。
- TikHub 计费：token 读 `TIKHUB_TOKEN` 或 `~/.deiskill/config.json` 的 `tikhub.token`；401 / 余额不足就停，告诉讲者。播放地址有时效，挑完尽快下。
- 先挑 3—5 条，只截要讲的片段；单个文件超过 50MB 先压（`ffmpeg -crf 28`），否则 PPT 太大、会场电脑卡。
- 别人的视频只做课堂示范：页上署名，讲稿里说出处，PPT 要公开发布前换掉。讲者自己的成片优先。
- 2026-11 讲师培训课已这样嵌过现场回顾片（`examples/讲师培训上午课-黑白版`）。

## 6b. 真实截图脱敏

真实客户的聊天、复盘截图：先把人名换成「客户」。
```bash
swiftc scripts/redact/ocr_find.swift -o /tmp/ocr_find                       # macOS 一次编译
node scripts/redact/redact.js 原图.png 新图.png "$(/tmp/ocr_find 原图.png 张三 | paste -sd';' -)" 客户
/tmp/ocr_find 新图.png 张三                                                   # 再查一遍，应找不到
```
补丁颜色取补丁上下边一圈像素的中位数（取最暗偏黑）。原图另存，文件名标「含客户名，勿外发」。只需裁掉一整列（如问卷姓名列）时用 `shot.py round --crop`。换成真实截图后，页下那行字和讲稿跟着改成图上真有的内容。
（`scripts/redact/` 和课程手册那边的 demo_assets 是同一份，改一处要同步另一处。）

## 7. 排版：真图怎么放才有设计感（v2 讲者认可）

- **封面**：左边课名（Heavy，正式课名 + 副标题），右边三张作品错落、中间最高（`k.artCover`）。
- **章节页**：黑底，左编号 + 标题 + 副标题，右边一两张作品（`k.artSection`，自动避开文字）。
- **作品墙**：一排 3–6 张、保持原比例、底部对齐署名（`k.posterRow`，超宽自动缩）。
- **图 + 文字栏**：左图右 `k.items` 竖排卡，最后一张黑卡放「你可以做的」。
- **提示词**：长指令满宽四行「角色 / 给材料 / 给格式 / 给边界」，左黑标签右灰卡、要换的【】标红（`k.instrRows`）；一句话指令一张黑卡大字（`k.say`）。不再左右分栏。
- **数字证据**：`k.proof`。
- 一页一个重点不变：图多时宁可多分一页。
