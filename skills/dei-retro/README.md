# dei-retro · 对话复盘

**每隔一周或一个月，让 AI 把你和它的全部对话翻一遍：哪些需求第一遍没说清、哪里反复返工、哪些习惯在重复出错，再把结论改在源头。**

它是 [deiskill](https://github.com/chenlongdei/deiskill) 的一部分，也可以单独装、单独用。

## 最快拿到第一个结果

装好后对你的 Agent 说：

> 复盘一下我最近 7 天和 AI 的对话，看看我下指令有哪些可以提升的。

不用任何账号，只读你电脑上的对话记录（Claude Code、Codex）。

## 安装

```bash
npx -y skills add chenlongdei/deiskill --skill dei-retro
```

或一键安装：

macOS / Linux：

```bash
curl -fsSL https://raw.githubusercontent.com/chenlongdei/deiskill/main/scripts/bootstrap.sh | bash -s -- dei-retro
```

Windows PowerShell：

```powershell
$env:DEISKILL_ONLY="dei-retro"; irm https://raw.githubusercontent.com/chenlongdei/deiskill/main/scripts/bootstrap.ps1 | iex
```

## 它能做什么

| 你说 | 你会拿到 |
| --- | --- |
| 「复盘一下我这周和 AI 的对话」 | 一份报告：做得好的、按返工量排序的问题（每条带原话、代价、以后怎么说） |
| 「和上次比有没有进步」 | 和上一期的数字和问题对比：哪些少了、哪些还在、哪些是新冒出的 |
| 「按报告改掉」 | 确认后改在源头：语音输入法词典、场合约束卡、Agent 规则文件 |
| 「出一份能分享给朋友的」 | 打码手机号、邮箱、客户名的分享版，附一套可以直接抄的开工模板 |

## 用的是什么方法

来自一次三周、约 400 条消息的真实复盘，写在 [references/method.md](references/method.md)：

- **十个维度**：关键约束说晚了、参照物给晚了、语音转写错字、一条消息混太多……每个维度都有"怎么在记录里找"和"以后怎么说"。
- **只认原话**：每个结论都要引用你当时说的话。
- **改在源头**：问题落到词典、约束卡、规则文件，下次不用再说。
- **密钥自动打码**。

## 准备什么

- Python 3.9+。不需要任何账号或 key。

## 结果存在哪里

第一次运行时问你一次，记在 `~/.deiskill/retro.json`。每期一个文件夹：`复盘报告.md`、`stats.json`（下一期对比用）、可选的 `分享版.md`。
