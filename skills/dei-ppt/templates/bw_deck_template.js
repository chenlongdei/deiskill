// 黑白版内容文件模板（AI 夜校 / 社区课）：复制到 <课程文件夹>/_scripts/<项目>_deck.js，把【】换成真的。
// 规范见 references/bw-mode.md；标杆项目：2026-12 嘉枫社区 AI 短视频课第 1 课。
// 构建：python3 <dei-ppt>/scripts/build.py <项目>_deck.js ../PPT --name "<文件名>" --checkin 签到轮播 --handbook "../<手册>.md" --pdf
// 素材：视频放 ../素材/，截图和讲师照放 ../PPT/assets/；视频封面先跑 python3 <dei-ppt>/scripts/video_thumbs.py ../素材 ../PPT/assets
const path = require("path");
const E = require(process.env.DEI_PPT_ENGINE || path.join(__dirname, "deck_engine.js"));
const BW = require(process.env.DEI_PPT_BW || path.join(path.dirname(process.env.DEI_PPT_ENGINE || __filename), "bw_kit.js"));
const OUT = process.argv[2];
const CHECKIN = process.argv[3] === "checkin";
const ROOT = path.join(__dirname, "..");
const ASSETS = process.env.DECK_ASSETS || path.join(ROOT, "PPT", "assets");
const MANUAL = path.join(ROOT, "【手册文件名】.md");

// ---- 每场要换的：社区、讲师、日期 ----
const PLACE = "【湘江新区 · 嘉枫社区】", DATE = "【12.2（周三）19:00–20:30】", TEACHER = "【讲师真名】";
const COURSE = "【课程名：一句话讲清今晚交付什么】";
const D = E.createDeck(BW.deckConfig({
  title: COURSE, author: TEACHER, assets: ASSETS,
  footer: `【社区名】 · 【课程系列】 第 1 课`, sectionTag: "【ENGLISH TAG】  ·  LESSON 01",
  steps: ["【第一步】", "【第二步】", "【第三步】"],
}));
const K = BW.kit(D, {
  assets: ASSETS, media: path.join(ROOT, "素材"), manual: MANUAL,
  series: "「夜YOUNG麓山」青年夜校 ·「AI 进社区」系列",
  hosts: "指导单位：共青团长沙市委　｜　主办单位：湘江新区（岳麓区）团委、湘江集团湘江商管公司", // 河东场次按当期通知改
});
const { P, T, add, foot, progress, numbered } = D;
const { TT, nt, mark, markLast } = K;
const TAGS = ["【ENGLISH TAG】", "LESSON 01  ·  【12.02】", "【COMMUNITY】 COMMUNITY"];

// ===== 签到（前 4 页 = 签到轮播）=====
const S0 = CHECKIN ? "签到轮播" : "签到";
K.cover(S0, { title: COURSE, subtitle: "【社区】 · 【课程系列】 第 1 课", info: `${DATE} · ${PLACE} · 讲师 ${TEACHER}`, year: "2026", tags: TAGS, note: nt({ min: "签到时循环播放", say: "（不用讲）签到轮播。" }) });
{ const s = K.content(S0, TT("开课前，", "看这一屏就够了"), "红");
  K.twoCards(s, [["WiFi", "名称 __________\n密码 __________"], ["装好【App 名】", "【认准哪个，不是哪个】\n电脑下载：【官网下载链接】", true]]);
  s.addNotes(nt({ say: "（不用讲）WiFi 现场填。", act: "开讲前填好 WiFi" })); }
const person = (sec, note) => mark(P.person(sec, { photo: "photo.jpg", name: TEACHER, tagline: "【一句话身份】",
  rows: [[["【背书 1】"]], [["【背书 2：成果里的数字 "], ["【数字】", 1]], null, [["【和本课最相关的一条】"]]], animate: !CHECKIN, note }), "红");
person(S0, nt({ say: "（不用讲）讲师介绍。" }));
mark(P.agenda(S0, { items: [["19:00", "先看结果"], ["19:15", "【实操一】"], ["19:40", "【实操二】"], ["20:30", "下课"]], hi: 0, callout: "【今晚只有一条线】", note: nt({ say: "（不用讲）流程。" }) }), "红");

if (!CHECKIN) {
  const S1 = "开场";
  person(S1, nt({ min: "2 分钟", say: "那我们正式开始啊。【自我介绍：熟悉我的朋友知道……】", act: "点一下出一组" }));
  K.warn(S1, "【最要紧的一条提醒，\n分两行】", "【一行灰字补充】", nt({ min: "1 分钟", say: "【讲稿】", chk: "【问一句：装好的举手】" }));

  const S00 = "00 先看结果";
  K.section(S00, "00", "先看结果", "【一句话】", nt({ say: "我们先不讲方法，先看结果。" }));
  { const s = K.content(S00, TT("开场先看一条：", "【片名】"), "红"); // 案例要么全放前面、要么全放后面，提到就要放视频
    K.wideVideo(s, "【横屏视频.mp4】", 16 / 9, "作者【】 · 【平台】原片（本地已嵌入，断网也能放）"); foot(s, "00");
    s.addNotes(nt({ min: "4 分钟", say: "【讲稿】", act: "点视频播放", jump: "放不了就下一页讲数字" })); }
  { const s = K.content(S00, TT("【片名】：", "【一个人、几天、多少钱】"), "红");
    K.numCards(s, [["【10 天】", "【一个人做完】", "【小字】"], ["【约 3000 元】", "【总成本】", ""], ["【7000 万】", "【播放】", ""]]); foot(s, "00");
    s.addNotes(nt({ min: "1 分钟", say: "【讲稿】", act: "点一下依次出来" })); }
  { const s = K.content(S00, TT("【③ 这一条，】", "【第几章一次生成】"), "红"); // 竖屏视频：用讲者自己满意的成片
    K.vpanel(s, "【竖屏成片.mp4】", 9 / 16);
    K.vrows(s, [["【10 秒】", "【小字】"], ["【4 个镜头】", "【小字】"], ["【有台词】", "【小字】"]]); foot(s, "00");
    s.addNotes(nt({ min: "1 分钟", say: "【讲稿】", act: "点视频播放；右边三条依次出来" })); }
  K.cardRow(S00, { title: TT("【一句话概括：】", "【A → B → C】"), items: [["① 【】", "【工具】", "【交出什么】"], ["② 【】", "【工具】", "【交出什么】"], ["③ 【】", "【工具】", "【交出什么】"]], line: "【一句结论】", note: nt({ min: "1 分钟", say: "【讲稿】" }) });

  const S02 = "02 实操一";
  K.section(S02, "02", "【实操一标题】", "实操一 · 模块一", nt({ say: "好，那我们进入第一个实操。" }), "绿");
  { const s = add("HANDS", S02); mark(s, "绿"); progress(s, 1);
    s.addText(TT("【指令 A：】", "整段复制，发给【工具】"), { placeholder: "title" });
    K.codeBox(s, "指令A", "【手册里的指令原文，逐字复制】", 0.8, 2.15, 6.5, 4.6, { size: 11, compact: true });
    K.codeBox(s, "指令A-点子", "【我的点子】\n【要学员改的那几行】", 7.5, 2.15, 5.0, 4.6, { size: 11, dark: true, compact: true });
    foot(s, "2.1"); s.addNotes(nt({ min: "4 分钟", say: "【讲稿】", act: "群里先发指令", chk: "问：开始写了的举手；不到一半就停下来等" })); }
  { const s = K.content(S02, TT("【工具写好的结果：】", "两处要找到"), "绿"); // 讲者贴进来的截图：图左、说明右
    K.shotExplain(s, "【截图.png】", 1.49, [["【要找的地方 1】", "【拿去干什么】"], ["【要找的地方 2】", "【拿去干什么】"]]); foot(s, "2.3");
    s.addNotes(nt({ min: "30 秒", say: "【讲稿】" })); }
  { const s = K.content(S02, TT("一条好的提示词，", "【就几块】"), "红"); // 长提示词：构建时从手册读，两栏，字号 ≥ 12.5
    // K.promptCols(s, K.manualBlock("### 4.1"), { subPrefix: "同步台词" });
    foot(s, "4.1"); s.addNotes(nt({ min: "2 分钟", say: "【讲稿】" })); }

  const S07 = "07 案例";
  { const s = K.content(S07, TT("【一条爆款，光靠流量】", "能拿多少"), "黄"); // 数据给口径 + 评判，别前后打脸
    K.numCards(s, [["【5～20 元】", "【每万次播放】", "【口径：经验值，非官方】"], ["【几千块】", "【一条几百万播放】", "【按上面算】"]], { hi: 1, oneByOne: true }); foot(s, "07");
    s.addNotes(nt({ min: "1 分钟", say: "【讲稿：说实话，平台不公布……】" })); }
  { const s = K.content(S07, TT("【是高还是低？】", "看你是谁"), "黄");
    K.twoCards(s, [["【对公司：偏低】", "【理由】"], ["【对一个人：不低】", "【理由】", true]], { line: "【一句话结论，接到后面的变现】" }); foot(s, "07");
    s.addNotes(nt({ min: "1 分钟", say: "【讲稿】" })); }

  const S08 = "08 收尾";
  K.codeword(S08, { items: [["A", "【】", "【】"], ["B", "【】", "【】"], ["C", "【】", "【】"]], qr: "wechat_qr.png", wechat: "",
    line: "私信发【字母 + 你想做的 + 现在要多久】\n前 15 名，一对一告诉你从哪一步开始", note: nt({ min: "1 分钟", say: "【讲稿】", act: "停 20 秒让大家扫码" }) });
  { const s = K.content(S08, TT("今晚就记这一条线：", "【A → B → C】"), "红"); // 倒数第二页 = 总结 + 作业（拍照页）
    K.twoCards(s, [["【要点】", "【一句话】"], ["作业", "【课后练习一句话】", true]]); s.addNotes(nt({ min: "1 分钟", say: "【讲稿】", act: "停 10 秒留给大家拍照" })); }
  K.closing(S08, { title: COURSE, subtitle: "合影 · 自由交流", tags: TAGS, note: nt({ say: "今晚就到这里，谢谢大家。", act: "封底挂着；提醒扫码填反馈" }) });

  const BK = "备用页（隐藏）";
  K.backup(BK, "B1", "【什么情况】", "【一句大字解法】", "【补充】", "附录 B · Q1");
}
D.write(OUT, { loopMs: CHECKIN ? 15000 : 0, lift: BW.LIFT });
