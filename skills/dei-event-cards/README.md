# dei-event-cards · 活动人物卡

**活动一结束，每个参与者就拿到一张像她自己的卡片和一条能直接转发的朋友圈。内容全部来自她当天的自我介绍，风格和这场活动的海报一致。**

它是 [deiskill](https://github.com/chenlongdei/deiskill) 的一部分，也可以单独装、单独用。

## 最快拿到第一个结果

装好后对你的 Agent 说：

> 这是今天沙龙的逐字稿、参与者名单和海报，给每个人做一张人物卡和一条朋友圈话术，先出一张样张给我看。

不用任何账号：用海报背景出「纯色版」卡片和全部话术。想要每人一张专属插画，再准备一个 APIMart 的 key。

## 安装

```bash
npx -y skills add chenlongdei/deiskill --skill dei-event-cards
```

或一键安装（会检查环境、保留你的配置）：

macOS / Linux：

```bash
curl -fsSL https://raw.githubusercontent.com/chenlongdei/deiskill/main/scripts/bootstrap.sh | bash -s -- dei-event-cards
```

Windows PowerShell：

```powershell
$env:DEISKILL_ONLY="dei-event-cards"; irm https://raw.githubusercontent.com/chenlongdei/deiskill/main/scripts/bootstrap.ps1 | iex
```

## 它能做什么

| 你说 | 你会拿到 |
| --- | --- |
| 「给今天每个人做张卡」 | 每人一张 3:4 卡片：称呼、身份、她给自己的关键词、一句原话、三行第一人称故事、主持人对她的一句评价 |
| 「每个人配一张插画」 | 按她讲的行业和意象，生成专属插画做底（茶室、雪山、云海、扎根的大树……），文字和 logo 叠在上面 |
| 「帮她们写朋友圈」 | 每人一条第一人称话术，开头是她当天最打动人的一件事；主理人收尾一条；哪些内容发之前要先问本人 |
| 「她的名字写错了」 | 改一处，卡片和话术一起重出 |

## 用的是什么方法

来自一场 12 人女性沙龙的实做和逐条修改，写在 [references/method.md](references/method.md)：

- **第一人称**：卡片是本人转发，所以通篇写「我」。
- **每场单独定风格**：配色、logo、背景从这一场的海报取。
- **只写她当天说过的**；信息不够要推测的、涉及隐私的，都标出来先问本人。
- **字由代码排版**：生图模型只画底图，不会写错字，改字只要几秒。
- **段尾不短于半行**：脚本自动量每段最后一行。

## 准备什么、花多少钱

- Python 3.9+、`playwright`、`pillow`；建议装思源黑体。
- 插画版可选：APIMart 的 GPT-Image，每张约 2,500 tokens。

## 结果存在哪里

第一次运行时问你：活动已有文件夹就放在它下面的 `人物卡/`，否则放在 dei 工作区的输出位置。每场一个文件夹，里面有两版卡片、总览图和 `朋友圈话术.md`。

## 许可

见仓库根目录 LICENSE。
