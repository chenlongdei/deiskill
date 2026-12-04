# dei-event-recap 活动回顾片

**把一场或几场活动的现场素材，剪成能发官方号、视频号的回顾短片：快切钩子留人，旁白讲清每场学了什么，现场原声和纯音乐空镜撑起氛围，镜头卡在配乐拍点上，人说话时不切走；一条时间线同时出 16:9 主版、9:16 竖版和 3:4 封面。**

## 最快拿到第一个结果

装好后对 Agent 说：

> 这是这几场活动的现场素材和官方推文，帮我剪一条回顾片，先给我看素材清单和剪辑方案。

它会先盘点素材（每条三帧联系表、谁说了什么、声音高低、有没有频闪），读官方资料，写一份剪辑方案（结构、每段用哪些镜头和原声、旁白稿、每个事实的出处）等你确认；确认后剪出 16:9 成片，附时间线和成片核对；定稿后再出竖版和封面。

## 安装

只装这一个：

```bash
npx -y skills add chenlongdei/deiskill --skill dei-event-recap
```

或者：

```bash
curl -fsSL https://raw.githubusercontent.com/chenlongdei/deiskill/main/scripts/bootstrap.sh | bash -s -- dei-event-recap
```

Windows PowerShell：

```powershell
$env:DEISKILL_ONLY="dei-event-recap"; irm https://raw.githubusercontent.com/chenlongdei/deiskill/main/scripts/bootstrap.ps1 | iex
```

装在 Claude Code、Codex、WorkBuddy 等支持 Skills 的 Agent 上都可以。

## 能做什么

- 素材文件夹 → 素材清单（联系表、原声逐句、声音高低、频闪分）→ 剪辑方案（你确认）
- 方案 → 16:9 成片（-13 LUFS）+ 时间线 + 成片核对（每段人声转写对字幕）
- 定稿 → 9:16 竖版（黑底、上标题、中间 3:4 画框、下字幕）+ 3:4 封面
- 看完片说「这里没说完就切了」「口号声音太小」「太暗」→ 只改那一处，出新版本，旧版保留
- 剪完让 Gemini 看片听审 → 每条回素材核实 → 改

## 用的是什么方法

一条「三晚社区 AI 课」回顾片迭代了十几版，用户的每条纠正都写成了规则：见 [references/method.md](references/method.md)。

- 结构：快切钩子（一个问题 + 几个具体结果）→ 标题缓冲页 → 分场 → 高潮混剪 → 观点 → 集体时刻 → 参与者原声 → 片尾
- 三层声音：旁白当骨架（少而短）、现场原声当血肉、纯音乐空镜给呼吸；人声按实测响度统一，配乐说话时自动让位
- 画面跟着配乐拍点切；人说话时从开口留到说完；竖拍裁横带不拉伸；大屏频闪去闪、少用
- 官方号要求的正确性：每个名字、数字都有出处，署名写全
- 时间线写成一个 Python 文件（[references/edit-api.md](references/edit-api.md)），改一处只动一处；例子见 [templates/edit_example.py](templates/edit_example.py)
- 交片前自查 + 成片核对，Gemini 看片的意见逐条核实（[references/review.md](references/review.md)）

## 准备什么、花多少钱

- Python 3.9+（numpy、pillow、librosa）、ffmpeg、whisper.cpp 和模型、Node.js 18+、Chrome（见 [references/setup.md](references/setup.md)）
- 剪辑、转写、渲染全部本地运行，不花钱；旁白用 ElevenLabs（按字数计费，没有 key 可以自己录旁白）；可选 Antigravity CLI（Gemini 看片，用你自己的 Google 账号）
- 推荐免费商用字体：阿里巴巴普惠体、思源宋体、抖音美好体、优设标题黑

## 结果存在哪里

这件事已有项目文件夹的放在它下面；没有的放 dei 工作区的输出位置 `活动回顾/日期_主题/`。素材原地引用、不复制。改版只改工程里的 `project.json` 和 `edit.py`。

## 许可

MIT，见仓库根目录。配乐、字体按各自许可使用。
