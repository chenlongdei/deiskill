// 讲台版内容文件模板（企业 / 政企分享）：黑白版（mono_kit）+ 讲台页面（talk_kit）。复制到 <项目>/_scripts/<项目>_deck.js，把【】换成真的。
// 规范：references/talk-mode.md（结构、算账、可行性、录屏、收尾送礼）+ references/mono-mode.md（样子、交互组件）
// 构建：python3 <dei-ppt>/scripts/build.py <项目>_deck.js ../PPT --name "<文件名>" --handbook ../<手册>.md --pdf
// 素材：../PPT/assets/video/<名>.mp4 + <名>_cover.png（scripts/demo_rec/rec.js 录）；个人介绍块的素材从讲台素材目录自动复制进 assets/讲台素材/
const fs = require("fs"), os = require("os"), path = require("path");
const ENGINE = process.env.DEI_PPT_ENGINE || path.join(__dirname, "deck_engine.js");
const E = require(ENGINE), MK = require(path.join(path.dirname(ENGINE), "mono_kit.js")), TKM = require(path.join(path.dirname(ENGINE), "talk_kit.js"));
const OUT = process.argv[2];
const A = process.env.DECK_ASSETS || path.join(__dirname, "..", "PPT", "assets");
const MANUAL = path.join(__dirname, "..", "【手册】.md");

// 讲者的讲台素材：讲者个人介绍库下的 讲台素材/（讲者介绍.json + logo + 照片 + 二维码）
const PROFILE = process.env.DEI_PROFILE || (() => { try { const c = JSON.parse(fs.readFileSync(path.join(os.homedir(), ".deiskill/config.json"), "utf8"));
  return path.join(c.workspace_root, c.stages.profile, "讲台素材"); } catch (e) { return path.join(__dirname, "讲台素材"); } })();
const ME = JSON.parse(fs.readFileSync(path.join(PROFILE, "讲者介绍.json"), "utf8"));
for (const [f, to] of [[ME.logo, "logo.png"], [ME.logo_white, "logo_white.png"]]) { const src = path.join(PROFILE, f || ""); if (f && fs.existsSync(src)) { fs.mkdirSync(A, { recursive: true }); fs.copyFileSync(src, path.join(A, to)); } }

// ---- 换场常量 ----
const EVENT = "【活动正式名称】", SUB = "【一句话：今天交付什么】", INFO = "【日期】  ·  【地点】  ·  主讲 " + ME.name;
const TAGS = ["【ENGLISH TAG】", "【PLACE · 2026】", "【CITY】"];

const D = E.createDeck({ title: EVENT, author: ME.name, assets: A, theme: MK.THEME, footer: `${EVENT} · 【日期】`, animate: false,
  logos: [{ name: "logo", file: "logo.png", ratio: ME.logo_ratio, coverH: 0.5, sectionH: 0.38, closeH: 0.55 }] });
const k = MK.kit(D, { assets: A, logo: { file: "logo.png", white: "logo_white.png", ratio: ME.logo_ratio }, tags: TAGS, en: TAGS[0] });
const TK = TKM.kit(D, k, { assets: A });
const { add, P, T } = D;
const { TT, head } = k;

// 指令从手册原文读（手册常被同时修改，写死就对不上），关键句加粗（TK.runs 认 **…**）
const HB = fs.existsSync(MANUAL) ? fs.readFileSync(MANUAL, "utf8") : "";
const BLOCKS = [...HB.matchAll(/```text\n([\s\S]*?)```/g)].map((m) => m[1].trim());
const boldify = (t, keys) => keys.reduce((a, x) => (a.includes(x) ? a.replace(x, `**${x}**`) : a), t || "");

// ===== 开场：谢主办方（说一件他们做过的具体事）→ 问卷大数字 → 立意 → 个人介绍块 =====
const S1 = "开场";
k.cover(S1, { title: EVENT, sub: SUB, info: INFO, note: "（封面挂着，等主持人介绍。）【开场先谢主办方，说一件他们做过的具体事】" });
// 大数字页：每页一个数，只说数字不点企业名（自定义页或 k.stats）
TK.intro(S1, PROFILE, { gallery: "企业" }); // 每场都放；社区课用 gallery: "社区"

// ===== 技巧（每个：章节页 → 指令页 → 录屏页）=====
const S2 = "技巧";
k.section(S2, "【技巧 1　标题】", "【第 N 层：一句话】", "【讲稿】");
// 指令页：k.promptPage / k.instrPage，文本用 boldify(BLOCKS[0], ["【关键句】"])
TK.vidPage(S2, { title: TT("【结果：】", "【一句话】"), kick: "技巧 · 1", video: "【录屏名】", line: "【Demo 的标准答案一句】", lineColor: "8A8A8A", manual: "【章节】",
  note: "（播放录屏；现场演示切到演示台第 1 个。）【讲稿】" });

// ===== 案例（每个：以前 → 现在 → 录屏 → 算账结果卡 → 可行性页 → 一句话）=====
const C1 = "案例①";
TK.vidPage(C1, { title: TT("【说一句话，】", "【发生了什么】"), kick: "案例 · ①", video: "d1", note: "【讲稿】" });
{ const s = add("CONTENT", C1); head(s, TT("算一笔账：【谁】", "【能多出多少钱】"), "案例 · ①");
  TK.wins(s, [["【每年约 3 万】", "【什么钱】", "【怎么算：Demo 上的数 × 假设】"], ["【…】", "【…】", "【…】"], ["【…】", "【…】", "【…】"]], { dark: 1, formula: "【A × B × C】" });
  s.addNotes("【讲稿：按 Demo 画面上的数讲】"); }
{ const s = add("CONTENT", C1); head(s, TT("真用起来：", "【数据怎么进来，老板怎么看】"), "案例 · ①");
  TK.flow3(s, [["【进来】", "【先导出 / 复制粘贴 / 一句话记录；有接口再自动】"], ["【处理】", "【落进同一张表，AI 字段 / 定时任务】"], ["【同步给人】", "【每人看自己的；老板看仪表盘；每天几点推送】"]], { line: "【一句话结论，**关键词**加粗】" });
  s.addNotes("【讲稿】"); }

// ===== 压轴：一家 XX 的一天 =====
const C4 = "压轴";
k.section(C4, "【一家餐馆的一天】", "【四个时刻各解决什么】", "【讲稿】");
TK.moment(C4, "09:00", "【这个时刻的问题？】", "【录屏名】", "【一句话，**关键**加粗】", "【讲稿】");

// ===== 观点（不加点击动画，讲慢）=====
const S7 = "观点";
k.section(S7, "【N 个判断】", "【AI 落地，真正起作用的是什么】", "【讲稿】");
P.statement(S7, { kicker: "判断 1 / N", text: "【结论，分两行】", sub: "【引今天的哪个案例】", note: "【讲稿】" });

// ===== 收尾：送礼 → 二维码 =====
const S8 = "收尾";
{ const s = add("CONTENT", S8); head(s, TT("今天送大家", "【一份免费的 XX】"), "怎么开始");
  TK.flow3(s, [["【礼物是什么】", "【今天演示的工作台 / 手册 / 资料包，领到手是什么】"], ["怎么领", "加我或助理微信，备注「【暗号】」"], ["领完还能做什么", "【免费体检 / 共建这类深一步的入口】"]], { line: "【为什么送、只送今天在场的】" });
  s.addNotes("【讲稿：礼物和今天讲的哪一段对应；加微信领取】"); }
{ const s = k.cover(S8, { title: EVENT, sub: "【加微信领：今天送的 XX】", note: "（这一页停留至少 1 分钟，让大家扫码。）" });
  const qrs = [[ME.wechat_qr, ME.name + "的微信"], [ME.assistant_qr, "助理微信"]].filter(([f]) => f);
  qrs.forEach(([f, t], i) => { const src = path.join(PROFILE, f), x = qrs.length === 1 ? 5.5 : 3.6 + i * 3.8;
    if (fs.existsSync(src)) s.addImage({ path: src, x, y: 4.6, w: 1.6, h: 1.6, sizing: { type: "contain", w: 1.6, h: 1.6 }, objectName: "二维码-" + t });
    T(s, t, { x: x - 0.7, y: 6.25, w: 3.0, h: 0.3, fontSize: 12, align: "center" }); }); }

D.write(OUT); // 页面过渡默认不加（做不出 Keynote 的神奇移动）；讲者要时再传 { transition: { default: "fade", section: "push" } }
