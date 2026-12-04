// 黑白版内容文件模板：复制到 <课程文件夹>/_scripts/<项目>_deck.js，把【】换成真的。规范见 references/mono-mode.md
// 构建：python3 <dei-ppt>/scripts/build.py <项目>_deck.js ../PPT --name "<文件名>" --checkin 签到轮播 --pdf
// 素材放 ../PPT/assets/：logo.png（墨黑）、logo_white.png（章节页用白色）、photo_r.png（人物照）、截图一律先 shot.py round 成圆角 PNG
// 没有的图不用管：pic() 会自动画成「这里放：文件名」的占位框；没有的链接传 null，会画成「这里插入链接」。
// 内容只从讲者的大纲 / 手册来：大纲原文先存一份 <课程文件夹>/大纲_原文.md，一条不删；另加的只有章节页、小结、总结、提问答疑。
const path = require("path");
const ENGINE = process.env.DEI_PPT_ENGINE || path.join(__dirname, "deck_engine.js");
const E = require(ENGINE);
const K = require(path.join(path.dirname(ENGINE), "mono_kit.js"));
const OUT = process.argv[2];
const CHECKIN_ONLY = process.argv[3] === "checkin";
const A = process.env.DECK_ASSETS || path.join(__dirname, "..", "PPT", "assets");

const D = E.createDeck({
  title: "【课程名】", author: "【讲者署名】", assets: A, theme: K.THEME,
  footer: "【课程名 · 环节】",
  logos: [{ name: "【讲者品牌】", file: "logo.png", ratio: 4.6, coverH: 0.5, sectionH: 0.38, closeH: 0.55 }],
  animate: false, // 黑白版默认不写动画：讲者在 Keynote 里自己加（渐变 + 移动）；卡片都已打组
});
const k = K.kit(D, { assets: A, logo: { file: "logo.png", white: "logo_white.png", ratio: 4.6 }, tags: ["【EN TAG】", "【PROGRAM · 2026】", "【HOST】"], en: "【EN TAG · PROGRAM】" });
const { add, P, T } = D;
const { TT, V, head, card, bigCard, flow, cards, listCard, steps, pic, ratio, linkBtn, stats, wrong, C, F } = k;
const URL_SURVEY = null; // 【讲者给的问卷链接；没有就留 null】

// ===== 签到（正片前 4 页 = 签到轮播）=====
const S0 = CHECKIN_ONLY ? "签到轮播" : "签到";
k.cover(S0, { title: "【课程大标题】", sub: "【副标题：这节课讲什么】", info: "【日期 · 时段 · 地点】", note: "签到时轮播。合作方 logo 由对方自己放，左上角留了位置。" });
{ const s = add("CONTENT", S0); head(s, TT("先连网，", "进群签到"));
  const y = V(4.3);
  bigCard(s, 0.8, y, 4.1, 4.3, "WiFi", "名称 ________\n密码 ________", { size: 30, small: 22 });
  bigCard(s, 5.15, y, 4.1, 4.3, "今天要带", "【电脑 / 软件 / ……】", { tone: "black", size: 30, small: 22 });
  card(s, 9.5, y, 3.03, 4.3); k.ph(s, 9.75, y + 0.25, 2.53, 2.53, "群二维码");
  T(s, "进群，签到", { x: 9.75, y: y + 3.05, w: 2.53, h: 0.8, fontSize: 18, align: "center", bold: true });
  s.addNotes("签到轮播。WiFi 现场填；右边放群二维码。"); }
// 人物页：只写能当场核实的硬数字（例：某平台一个月涨粉多少、榜单第几），不写一笔带过的「百万粉丝」
const ROWS = [[["【背书 1：机构、课程、平台】"]], [["【平台】：一个月涨粉 "], ["【数字】", 1], ["，【榜单】 "], ["第一", 1]], null, [["【交付】 "], ["【场次】", 1], ["，约 "], ["【人次】", 1]]];
const me = (sec, note) => P.person(sec, { photo: "photo_r.png", name: "【署名】", tagline: "【一句话身份 · 城市】", rows: ROWS, animate: false, note: note || "签到轮播：人物页。" });
me(S0);
P.agenda(S0, { items: [["09:00", "【开场】"], ["09:30", "【第一段】"], ["10:45", "【第二段】"], ["11:45", "【答疑】"]], hi: 1, note: "签到轮播：今天的流程。" });

if (!CHECKIN_ONLY) {
  // ===== 一、个人介绍：先震一下（大图 → 照片墙 → 人物页 → 硬数字截图）=====
  const S1 = "个人介绍";
  k.section(S1, "个人介绍", "【我是谁，我讲过什么】", "【过渡话】");
  k.hero(S1, "hero.png", "【这张照片是哪一场：单位 · 活动名】", "（先不说话，停两秒）【这是哪一场】");
  k.wall(S1, TT("【一年】", "【N 场】", "【，讲给谁】"), [["photos/p01.png", "【图注】"], ["photos/p02.png", "【图注】"], ["photos/p03.png", "【图注】"], ["photos/p04.png", "【图注】"],
    ["photos/p05.png", "【图注】"], ["photos/p06.png", "【图注】"], ["photos/p07.png", "【图注】"], ["photos/p08.png", "【图注】"]], "【讲稿】");
  me(S1, "【自我介绍讲稿】");
  k.evidence(S1, TT("【平台】：", "【一个月涨粉 N】"), "个人介绍", "shot_profile_r.png",
    [["【账号名】", 28, 1], ["【加入时间 · 关注数】", 20], ["【榜单：第一】", 22, 1]], "【平台主页，截图日期】", "【讲稿】");

  // ===== 二、背景：政策原文截图 + 数字卡 =====
  const S2 = "背景";
  k.section(S2, "背景", "【为什么现在讲这个】", "【过渡话】");
  k.evidence(S2, TT("", "【政策名】"), "背景 · 1", "shot_policy_r.png",
    [["【文件全称】", 24, 1], ["【文号】", 20, 1], ["【发布日期】", 18]], "【官方网站】", "【讲稿：文件名、文号、日期照原文念】");
  { const s = add("CONTENT", S2); head(s, TT("【地方政策】  ", "【一句话】"), "背景 · 2");
    const w1 = 6.6, h1 = w1 / ratio("shot_local_r.png"), y = V(Math.max(h1, 4.1));
    pic(s, "shot_local_r.png", 0.8, y, w1, h1);
    const x2 = 0.8 + w1 + 0.35; stats(s, [["【1000 场】", "【说明】"], ["【10 万人次】", "【说明】"], ["【30 万人次】", "【说明】"]], x2, y, 12.53 - x2);
    T(s, "来源：【发文单位《文件名》，媒体报道】", { x: x2, y: y + 4.3, w: 12.53 - x2, h: 0.5, fontSize: 11, color: C.MID, valign: "top" });
    s.addNotes("【讲稿】"); }
  P.statement(S2, { kicker: "背景 · 3", text: "【整页一句话，\n分两行】", size: 46, note: "【讲稿】" });
  k.summary(S2, TT("背景", "小结"), ["【第 1 条：和本节页面一一对应】", "【第 2 条】", "【第 3 条】"], "【小结讲稿】");

  // ===== 三、方法：先猜 → 揭晓 → 正确做法（三页不讲同一件事）=====
  const S3 = "方法";
  k.section(S3, "【方法】", "【这一段讲什么】", "【过渡话】");
  // 调查问卷：左边字段，右边模板截图，下面可点的按钮
  { const s = add("CONTENT", S3); head(s, TT("课前先发", "调查问卷"), "方法 · 调研需求");
    const fields = ["【字段 1】", "【字段 2】", "【字段 3】", "【字段 4】", "【字段 5】"], h = 4.2, y = V(h + 1.15);
    listCard(s, 0.8, y, 4.6, h, "问什么", fields, { size: 17 });
    const w = Math.min(7.0, h * ratio("shot_survey_r.png")); pic(s, "shot_survey_r.png", 12.53 - w, y, w, w / ratio("shot_survey_r.png"));
    linkBtn(s, 3.67, y + h + 0.3, 6.0, 0.85, "【问卷模板】", URL_SURVEY);
    s.addNotes("【讲稿】截图里有他人姓名的，先用 shot.py round --crop 裁掉。"); }
  k.promptPage(S3, "方法 · 调研需求", TT("问卷收回来，", "让 AI 做需求分析"),
    "你是【领域】的课程设计顾问。\n\n【输入】附件是 N 份课前问卷（字段：……）。\n\n【请按步骤输出】\n1. 人群画像：……\n2. 高频任务 Top 5：……\n3. 痛点聚类：……\n4. 哪些用标准课、哪些要定制：……\n\n【约束】只用问卷里的信息，不编造；样本少于 10 份时提醒结论不稳；拿不准的地方标【待确认】。",
    "【讲稿：这一步用 AI 做什么，省了多少事】");
  k.guess(S3, "方法 · 先猜一下", "拿到一个课题，", "你第一步会做什么？", "【问题】（请两三个人说，不评价，下一页揭晓）");
  { const s = add("CONTENT", S3); head(s, TT("常见的", "错误做法"), "方法 · 常见的错误做法");
    wrong(s, [["【错误做法 1】", ["【为什么不行】"]], ["【错误做法 2】", ["【为什么不行】", "【数字】"]]], V(3.0));
    s.addNotes("刚才说【……】的朋友，这恰恰是常见的错误做法。【讲稿】"); }
  k.guessCards(S3, TT("【主题】：这三个实操，", "你觉得怎么样？"), "方法 · 实操", ["【实操 A】", "【实操 B】", "【实操 C】"], "举手：觉得可以的 / 觉得不行的",
    "【讲稿】觉得可以的举手，觉得不行的举手。（让一两个人说理由，不评价，下一页揭晓）");
  k.reveal(S3, TT("揭晓：这是", "错误做法"), "方法 · 实操", ["【实操 A】", "【实操 B】", "【实操 C】"], "【为什么错：一句话】", "揭晓：【讲稿】");
  { const s = add("CONTENT", S3); head(s, TT("正确做法：", "【一句话】"), "方法 · 实操");
    const y = V(4.9); steps(s, ["【第 1 步】", "【第 2 步】", "【第 3 步】", "【第 4 步】", "【作业】"], 0.8, y, 5.4);
    const w = 6.1, h = w / ratio("shot_example_r.png", 16 / 9), y2 = y + (4.9 - h - 0.55) / 2; pic(s, "shot_example_r.png", 6.43, y2, w, h);
    k.cap(s, "【我在哪一场就是这么排的】", 6.43, y2 + h + 0.12, w, { size: 16 });
    s.addNotes("正确做法是【……】。右边是【真实案例截图】。"); }
  { const s = add("CONTENT", S3); head(s, TT("一堂课的", "表达框架"), "方法 · 框架");
    const y = V(3.2); flow(s, ["【段 1】", "【段 2】", "【段 3】", "【段 4】", "提问答疑"], y, { h: 2.0, size: 22, hi: 2 });
    T(s, "注意：段落尽量保持单数", { x: 0.8, y: y + 2.5, w: 11.7, h: 0.5, fontSize: 18, color: C.MID, align: "center" });
    s.addNotes("【讲稿】"); }
  k.stairs(S3, TT("呈现形式：", "逐级深入"), "方法 · 呈现形式", [["【工具 1】", "【入门：做什么】"], ["【工具 2】", "【入门：做什么】"], ["【工具 3】", "【进阶：什么场合】"], ["【工具 4】", "【高阶：什么场合】"]], "【讲稿：一级一级往上讲】");
  k.linkPage(S3, TT("我的", "【一份真实文档】"), "方法 · 呈现形式", "shot_doc_r.png", "【按钮文字】", null, "【讲稿】");
  k.qa(S3, null, "方法 · 5", "【答疑怎么留、留多久】");
  k.summary(S3, TT("方法", "小结"), ["【第 1 条】", "【第 2 条】", "【第 3 条】"], "【小结讲稿】");

  // ===== 总结 · 答疑 · 封底 =====
  const S9 = "总结";
  k.summary(S9, TT("今天上午", "总结"), ["【背景：一句话】", "【方法：一句话】", "【心态：一句话】"], "【总结讲稿】", "总结");
  k.qa(S9, TT("", "提问答疑"), null, "【讲稿】");
  k.cover(S9, { title: "【谢谢 / 下一段预告】", sub: "【一句话】", note: "封底挂着。" });
}
D.write(OUT, { loopMs: CHECKIN_ONLY ? 15000 : 0 });
