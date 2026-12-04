# 准备与自检

在 Step 0 读。

## 依赖

- Python 3.9+（Windows 上命令里的 `python3` 通常换成 `python`）
- 出卡：`pip install playwright pillow`，然后 `python3 -m playwright install chromium`
- 字体：默认用思源黑体（Source Han Sans SC）和思源宋体（Source Han Serif CN）。没装时浏览器会换成系统字体，能出图但细体效果差；macOS 用 `brew install --cask font-source-han-sans-sc font-source-han-serif-sc`，Windows 和 Linux 从 Adobe 官方仓库下载安装。也可以在 `event.json` 的 `theme` 里改成已装的字体。
- 自检：`python3 scripts/cards.py --check`

## 插画底图（可选）

- 用 APIMart 的 GPT-Image（`gpt-image-2.6-flare`），按 token 计费，每张约 2,500 tokens。
- key 三选一：环境变量 `APIMART_API_KEY`；本 Skill 目录的 `config.json` 写 `{"apimart_api_key": "..."}`（参照 `config.example.json`，不进 Git）；`~/.config/apimart/key` 一行。
- 没有 key 也能用：只出纯色版（海报背景做底），或者用户自己准备每人一张 3:4 图放进 `插画底图/<id>.png`。

## 出错时

| 现象 | 原因 | 怎么办 |
| --- | --- | --- |
| 提交失败 401 | key 错或过期 | 停下，请用户换 key |
| 提交失败，提示余额 | APIMart 余额不足 | 停下，说明已生成几张、还差哪些；充值后同一条命令会跳过已有的 |
| 超时 | 平台排队 | 稍后重跑同一条命令，只补缺的 |
| 卡片字体变成宋体或方块 | 没装思源字体 | 见上面字体一条 |
