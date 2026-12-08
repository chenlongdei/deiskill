// dei-ppt 黑白版工具箱：在主题版引擎（deck_engine.js）之上，补齐 AI 夜校这类社区课常用的页面和规范。
// 来源：2026-11 嘉枫社区 AI 短视频课第 1 课（讲者两轮改稿后定型），规则见 references/bw-mode.md。
//
// 内容文件里：
//   const E = require(process.env.DEI_PPT_ENGINE);
//   const BW = require(process.env.DEI_PPT_BW || path.join(path.dirname(process.env.DEI_PPT_ENGINE), "bw_kit.js"));
//   const D = E.createDeck({ ...BW.deckConfig({ title, author, footer, sectionTag, steps }), assets });
//   const K = BW.kit(D, { assets, media: <素材目录>, series, hosts, manual: <手册.md> });
//
// 黑白版的取舍：
// - 白底、墨黑字、灰色辅助；标题里的关键短语用加粗表示，不换颜色。
// - 红色只给「注意」和 SOP 红色块；黄、绿只出现在右下角 SOP 色块里。
// - 每页右下角一个 SOP 色块：红 必讲 / 黄 案例扩展（超时跳）/ 绿 互动实操（K.mark）。
// - 讲稿按夜校课件规范：【时长】【说】【动作】【检查】【跳】（K.nt）。
"use strict";
const fs = require("fs");
const path = require("path");

const BW_COLORS = {
  dk1: "1A1A1A", lt1: "FFFFFF", dk2: "8A8A8A", lt2: "FFFFFF",
  accent1: "1A1A1A", // 强调 = 墨黑（配合 Medium/Bold 字重）
  accent2: "555555",
  accent3: "F3F3F3", // 浅灰底：代码框、chip、视频底
  accent4: "E60012", // 红：只用于「注意」和 SOP 红色块
  accent5: "C8C8C8", // 线
  accent6: "E2E2E2", // 卡片描边
  hlink: "1A1A1A", folHlink: "555555",
};
const SOP = { 红: "E60012", 黄: "F2B705", 绿: "2E9E4F" };
const BOLD = "Source Han Sans SC Bold";
const XLIGHT = "Source Han Sans SC ExtraLight";

function deckConfig(o = {}) {
  // handsTitleY 0.85 / contentTitleY 0.2：配合 D.write(OUT, { lift: BW.LIFT }) 整体上移，动手页标题也跟着上去
  return Object.assign({ theme: { name: o.themeName || "dei 黑白", colors: BW_COLORS, flat: true }, logos: [], stepWord: "第 %d 步", handsTitleY: 0.85, contentTitleY: 0.2 }, o);
}

function kit(D, cfg = {}) {
  const { pres, T, card, chip, ph, add, grp, anim, P, MED } = D;
  const ASSETS = cfg.assets || D.A;
  const MEDIA = cfg.media || ASSETS;

  // 标题里只标一处关键短语：加粗，不换颜色
  const TT = (a, hi, b = "") => [{ text: a }, { text: hi, options: { fontFace: MED, bold: true } }, { text: b }];

  // 讲稿：夜校课件规范的五个字段，缺的不写
  const nt = (o) => [o.min && `【时长】${o.min}`, o.say && `【说】${o.say}`, o.act && `【动作】${o.act}`, o.chk && `【检查】${o.chk}`, o.jump && `【跳】${o.jump}`].filter(Boolean).join("\n");

  // SOP 色块：每页都要标
  function mark(s, lv = "红") {
    s.addShape(pres.shapes.RECTANGLE, { x: 12.72, y: 7.03, w: 0.14, h: 0.14, fill: { color: SOP[lv] }, line: { color: SOP[lv], width: 0.5 }, objectName: "色块-" + lv });
    return s;
  }
  const last = () => pres._slides[pres._slides.length - 1];
  const markLast = (lv) => mark(last(), lv);

  // 主办信息：系列名放左上，指导/主办单位放标题下方一条细线下面（封面、封底都放）
  function hostInfo(s) {
    if (cfg.series) T(s, cfg.series, { x: 0.8, y: 0.62, w: 8.5, h: 0.5, fontSize: 18, fontFace: MED, valign: "middle", objectName: "系列名" });
    if (cfg.hosts) {
      s.addShape(pres.shapes.LINE, { x: 3.67, y: 5.55, w: 6.0, h: 0, line: { color: "C8C8C8", width: 0.75 }, objectName: "主办分隔线" });
      T(s, cfg.hosts, { x: 0.8, y: 5.7, w: 11.73, h: 0.45, fontSize: 15, color: "555555", align: "center", valign: "middle", objectName: "主办单位" });
    }
  }
  // 封面：课程名加粗（讲者 2026-11-30 在 Keynote 里亲手改成粗体），一行放得下就 48 号
  function cover(sec, o) {
    const s = P.cover(sec, Object.assign({ titleFont: BOLD, titleSize: 48 }, o));
    hostInfo(s); return mark(s, "红");
  }
  // 封底：和封面同名、同样子
  function closing(sec, o) {
    const s = add("COVER", sec); mark(s, "红"); hostInfo(s);
    T(s, o.title, { x: 0.8, y: 2.3, w: 11.73, h: 1.3, fontFace: BOLD, fontSize: o.titleSize || 48, align: "center", valign: "middle", objectName: "结尾标题" });
    if (o.subtitle) T(s, o.subtitle, { x: 0.8, y: 3.75, w: 11.73, h: 0.7, fontSize: 28, align: "center", fontFace: D.theme.head });
    (o.tags || []).forEach((t, i) => T(s, t, { x: [0.8, 4.67, 8.53][i], y: 6.75, w: 4, h: 0.35, fontFace: D.EN, fontSize: 14, color: "8A8A8A", charSpacing: 2, align: ["left", "center", "right"][i] }));
    s.addNotes(o.note || "封底。");
    return s;
  }
  // 章节页：左上大号浅灰章节号
  function section(sec, num, title, sub, note, lv = "红") {
    const s = P.section(sec, title, sub, note);
    T(s, num, { x: 0.9, y: 0.9, w: 4, h: 1.3, fontFace: XLIGHT, fontSize: 88, color: "C8C8C8" });
    return mark(s, lv);
  }
  const content = (sec, title, lv, note) => { const s = add("CONTENT", sec); s.addText(title, { placeholder: "title" }); mark(s, lv); if (note) s.addNotes(note); return s; };
  // 「注意」整页：红字「注意」+ 一句大字 + 一行灰字
  function warn(sec, text, sub, note, lv = "红") {
    const s = add("STATEMENT", sec); mark(s, lv);
    T(s, "注意", { x: 0.8, y: 1.45, w: 11.73, h: 0.6, fontSize: 26, color: "E60012", align: "center", fontFace: MED });
    s.addText(text, { placeholder: "body", fontSize: 46 });
    if (sub) T(s, sub, { x: 0.8, y: 4.95, w: 11.73, h: 0.5, fontSize: 20, color: "8A8A8A", align: "center" });
    s.addNotes(note || ""); return s;
  }

  // 代码框：组名以「指令」开头的，build.py --handbook 会逐字核对手册；dark = 黑底白字（突出【我的点子】这类要改的段）
  function codeBox(s, name, text, x, y, w, h, o = {}) {
    grp(s, name, () => {
      card(s, x, y, w, h, { fill: { color: o.dark ? "1A1A1A" : "F3F3F3" }, line: { color: o.dark ? "1A1A1A" : "E2E2E2", width: 0.75 }, shadow: undefined });
      if (o.compact) text = text.split("\n").filter((l) => l.trim()).join("\n");
      T(s, text, { x: x + 0.28, y: y + 0.2, w: w - 0.5, h: h - 0.4, fontSize: o.size || 13, valign: "top", lineSpacingMultiple: 1.12, color: o.dark ? "FFFFFF" : "1A1A1A" });
    });
    return name;
  }
  // 从手册读某一节的第一个代码块（讲者常在手册里改提示词，构建时直接读，PPT 永远和手册一致）
  function manualBlock(heading) {
    const m = fs.readFileSync(cfg.manual, "utf8");
    const re = new RegExp(heading.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "[\\s\\S]*?```[^\\n]*\\n([\\s\\S]*?)```");
    const hit = m.match(re);
    if (!hit) throw new Error(`手册里找不到「${heading}」下面的代码块`);
    return hit[1];
  }
  // 长提示词（几百到上千字）：去掉 Markdown 记号，按段落分左右两栏，字号不低于 12.5；【…】标题和「xx：」前缀加粗
  function promptCols(s, raw, o = {}) {
    const paras = raw.split("\n").map((l) => l.replace(/\*\*/g, "").replace(/^\s*-\s*/, "").trim()).filter(Boolean);
    const total = paras.reduce((n, l) => n + l.length, 0); let acc = 0, cut = paras.length;
    for (let i = 0; i < paras.length; i++) { acc += paras[i].length; if (acc > total * (o.split || 0.45)) { cut = i + 1; break; } }
    const runs = (ps) => ps.flatMap((l, i) => {
      const br = i < ps.length - 1, k = l.indexOf("："), head = l.startsWith("【") ? l.length : (k > 0 && k < 40 ? k + 1 : 0);
      const sub = o.subPrefix && l.startsWith(o.subPrefix), opt = { breakLine: br, paraSpaceBefore: !sub && i ? 7 : 1 }, tail = { color: sub ? "555555" : "1A1A1A" };
      return head ? [{ text: l.slice(0, head), options: Object.assign({ bold: true }, head === l.length ? opt : {}) }, ...(head < l.length ? [{ text: l.slice(head), options: Object.assign(tail, opt) }] : [])]
                  : [{ text: l, options: Object.assign(tail, opt) }];
    });
    const y = o.y || 2.05, h = o.h || 4.8, size = o.size || 12.5;
    grp(s, o.name || "例子-提示词", () => {
      card(s, 0.8, y, 11.7, h, { fill: { color: "F3F3F3" }, line: { color: "E2E2E2", width: 0.75 }, shadow: undefined });
      T(s, runs(paras.slice(0, cut)), { x: 1.05, y: y + 0.15, w: 5.5, h: h - 0.25, fontSize: size, valign: "top", lineSpacingMultiple: 1.05 });
      T(s, runs(paras.slice(cut)), { x: 6.8, y: y + 0.15, w: 5.5, h: h - 0.25, fontSize: size, valign: "top", lineSpacingMultiple: 1.05 });
    });
  }

  // 视频：嵌进 PPT，断网也能放。封面图 assets/thumb_<文件名>.jpg 由 scripts/video_thumbs.py 生成
  function vid(s, file, x, y, h, ratio) {
    const w = h * ratio, thumb = path.join(ASSETS, "thumb_" + file.replace(/\.mp4$/i, ".jpg"));
    if (!fs.existsSync(path.join(MEDIA, file))) { ph(s, x, y, w, h, "视频：" + file); return w; }
    const o = { type: "video", path: path.join(MEDIA, file), x, y, w, h, objectName: "视频-" + file };
    if (fs.existsSync(thumb)) o.cover = "data:image/jpeg;base64," + fs.readFileSync(thumb).toString("base64");
    s.addMedia(o); return w;
  }
  // 横屏视频居中铺开，下面一行出处
  function wideVideo(s, file, ratio, caption, o = {}) {
    const h = o.h || 4.6, w = h * ratio, x = (13.333 - w) / 2;
    vid(s, file, x, o.y || 1.6, h, ratio);
    if (caption) T(s, caption, { x, y: (o.y || 1.6) + h + 0.1, w, h: 0.35, fontSize: 13, color: "8A8A8A" });
  }
  // 竖屏视频：左半边浅灰底托住视频，右半边用 vrows 放三条大字，左右视觉重量对齐
  function vpanel(s, file, ratio) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8, y: 1.6, w: 5.5, h: 5.15, rectRadius: 0.12, fill: { color: "F3F3F3" }, line: { color: "F3F3F3", width: 0.5 }, objectName: "视频底" });
    const h = 4.75; vid(s, file, 0.8 + (5.5 - h * ratio) / 2, 1.8, h, ratio);
  }
  // 右半边一组条目：大字 + 灰色小字，细线分隔，垂直居中，点一下依次上浮
  function vrows(s, rows, o = {}) {
    const x = o.x || 6.85, w = o.w || 5.65, n = rows.length, gap = o.gap || 1.35, y0 = o.y || (1.6 + (5.15 - gap * n) / 2), names = [];
    rows.forEach(([big, small], i) => { const g = `条${i + 1}`; names.push(g);
      grp(s, g, () => {
        if (i) s.addShape(pres.shapes.LINE, { x, y: y0 + i * gap - 0.08, w, h: 0, line: { color: "E2E2E2", width: 0.75 }, objectName: D.nm(D.oid("线")) });
        T(s, big, { x, y: y0 + i * gap, w, h: 0.75, fontSize: o.size || 34, fontFace: MED, valign: "middle" });
        if (small) T(s, small, { x, y: y0 + i * gap + 0.72, w, h: 0.45, fontSize: 16, color: "8A8A8A", valign: "top" });
      }); });
    anim(s, names.map((t, i) => ({ t, on: i ? "after" : "click", fx: "rise", dur: 350 })));
  }
  // 截图：等比放进框里，加 0.75pt 灰边
  function img(s, file, x, y, w, h, name) {
    if (!fs.existsSync(path.join(ASSETS, file))) { ph(s, x, y, w, h, "截图：" + file); return; }
    s.addImage({ path: path.join(ASSETS, file), x, y, w, h, sizing: { type: "contain", w, h }, objectName: name || file });
    s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { type: "none" }, line: { color: "D0D0D0", width: 0.75 }, objectName: "边框-" + file });
  }
  // 截图 + 说明：图在左（按比例算宽），右边 vrows 讲图里要找的地方
  function shotExplain(s, file, ratio, rows, o = {}) {
    const ih = o.h || 4.9, iw = ih * ratio; img(s, file, 0.8, 1.6, iw, ih);
    const x = 0.8 + iw + 0.35; vrows(s, rows, { x, w: 12.5 - x, size: o.size || 24, gap: o.gap || 1.6, y: o.y || 2.2 });
    return x;
  }

  // 两张并排卡（对比、两条底线）：第二张可黑底
  function twoCards(s, items, o = {}) {
    const y = o.y || 1.75, h = o.h || 3.3, w = 5.75, names = [];
    items.forEach(([head, body, dark], i) => {
      const x = 0.8 + i * (w + 0.2), g = `卡${i + 1}`; names.push(g);
      grp(s, g, () => {
        card(s, x, y, w, h, dark ? { fill: { color: "1A1A1A" }, line: { color: "1A1A1A", width: 1 } } : {});
        T(s, head, { x: x + 0.4, y: y + 0.35, w: w - 0.8, h: 0.7, fontSize: 26, fontFace: MED, color: dark ? "FFFFFF" : "1A1A1A", valign: "middle" });
        T(s, body, { x: x + 0.4, y: y + 1.2, w: w - 0.8, h: h - 1.4, fontSize: o.size || 19, color: dark ? "E6E6E6" : "555555", valign: "top", paraSpaceAfter: 6, lineSpacingMultiple: 1.1 });
      });
    });
    if (o.line) T(s, o.line, { x: 0.8, y: y + h + 0.35, w: 11.7, h: 0.5, fontSize: 20, align: "center" });
    anim(s, names.map((t) => ({ t, fx: "fade" })));
  }
  // 一行 N 张概览卡：大字字号随卡片数收（4 张 24 号、3 张 28 号），卡片高度按内容收
  function cardRow(sec, o) {
    const s = add("CONTENT", sec); s.addText(o.title, { placeholder: "title" });
    const k = o.items.length, gapX = 0.2, w = (11.7 - gapX * (k - 1)) / k, names = [];
    const big = o.bigSize || (k >= 4 ? 24 : 28), h = o.h || 2.55, y = o.y || 1.85;
    o.items.forEach(([b, kind, list], i) => {
      const x = 0.8 + i * (w + gapX), g = `卡${i + 1}`; names.push(g);
      grp(s, g, () => {
        card(s, x, y, w, h);
        T(s, b, { x: x + 0.3, y: y + 0.28, w: w - 0.5, h: 0.6, fontSize: big, fontFace: MED, valign: "middle" });
        T(s, kind, { x: x + 0.3, y: y + 0.95, w: w - 0.5, h: 0.6, fontSize: 17, bold: true, valign: "top" });
        if (list) T(s, list, { x: x + 0.3, y: y + 1.55, w: w - 0.5, h: h - 1.7, fontSize: 15, color: "555555", valign: "top", lineSpacingMultiple: 1.15 });
      });
    });
    if (o.line) T(s, o.line, { x: 0.8, y: y + h + 0.45, w: 11.7, h: 0.5, fontSize: 20, align: "center" });
    anim(s, names.map((t, i) => ({ t, on: i ? "after" : "click", fx: "rise", dur: 350 })));
    s.addNotes(o.note || ""); return mark(s, o.lv || "红");
  }
  // 数字卡一行（3～4 张）：大数字 + 一行说明 + 灰色小字；hi = 第几张黑底（结论卡）
  function numCards(s, items, o = {}) {
    const k = items.length, gap = 0.2, w = (11.7 - gap * (k - 1)) / k, y = o.y || 1.85, h = o.h || 3.0, names = [];
    items.forEach(([big, kind, sub], i) => { const x = 0.8 + i * (w + gap), g = `卡${i + 1}`, dark = o.hi === i; names.push(g);
      grp(s, g, () => { card(s, x, y, w, h, dark ? { fill: { color: "1A1A1A" }, line: { color: "1A1A1A", width: 1 } } : {});
        const c = dark ? "FFFFFF" : "1A1A1A";
        T(s, big, { x: x + 0.2, y: y + 0.3, w: w - 0.4, h: 0.9, fontSize: o.size || (k >= 4 ? 32 : 36), fontFace: MED, align: "center", valign: "middle", color: c });
        T(s, kind, { x: x + 0.2, y: y + 1.3, w: w - 0.4, h: 0.45, fontSize: 18, bold: true, align: "center", color: c });
        if (sub) T(s, sub, { x: x + 0.2, y: y + 1.85, w: w - 0.4, h: h - 2.0, fontSize: 14, color: dark ? "D0D0D0" : "8A8A8A", align: "center", valign: "top", lineSpacingMultiple: 1.2 }); }); });
    anim(s, names.map((t, i) => (o.oneByOne ? { t, fx: "fade" } : { t, on: i ? "after" : "click", fx: "rise", dur: 380 })));
  }
  // 表格：黑底表头；单元格写 {t, b:1} 加粗
  function table(s, rows, o = {}) {
    const data = rows.map((r, ri) => r.map((c) => { const hi = typeof c === "object", t = hi ? c.t : c;
      return { text: t, options: { bold: ri === 0 || (hi && c.b), color: ri === 0 ? "FFFFFF" : (hi && c.grey ? "8A8A8A" : "1A1A1A"), fill: { color: ri === 0 ? "1A1A1A" : "FFFFFF" } } }; }));
    s.addTable(data, { x: 0.8, y: o.y || 1.7, w: 11.7, colW: o.colW, fontSize: o.size || 17, fontFace: "Source Han Sans SC", valign: "middle", margin: 0.1,
      border: { type: "solid", pt: 0.75, color: "D0D0D0" }, rowH: o.rowH || 0.55, objectName: "表格" });
  }
  // 暗号页：左边 A/B/C 三张卡，右边黑底「加老师微信」二维码卡（讲者要求每次都留）
  function codeword(sec, o) {
    const s = content(sec, o.title || TT("暗号：", "对号入座，私信老师"), "红");
    const w = 2.65, names = [];
    o.items.forEach(([b, kind, list], i) => { const x = 0.8 + i * (w + 0.2), g = `卡${i + 1}`; names.push(g);
      grp(s, g, () => { card(s, x, 1.75, w, 3.1);
        T(s, b, { x: x + 0.3, y: 2.0, w: w - 0.5, h: 0.6, fontSize: 30, fontFace: MED });
        T(s, kind, { x: x + 0.3, y: 2.7, w: w - 0.5, h: 0.6, fontSize: 17, bold: true, valign: "top" });
        T(s, list, { x: x + 0.3, y: 3.35, w: w - 0.5, h: 1.3, fontSize: 15, color: "555555", valign: "top", lineSpacingMultiple: 1.15 }); }); });
    grp(s, "微信", () => {
      card(s, 9.35, 1.75, 3.15, 4.4, { fill: { color: "1A1A1A" }, line: { color: "1A1A1A", width: 1 } });
      const qr = o.qr && fs.existsSync(path.join(ASSETS, o.qr));
      if (qr) s.addImage({ path: path.join(ASSETS, o.qr), x: 9.7, y: 2.0, w: 2.45, h: 2.45, objectName: "老师微信二维码" });
      else ph(s, 9.7, 2.0, 2.45, 2.45, "老师微信二维码");
      T(s, "加老师微信", { x: 9.5, y: 4.65, w: 2.85, h: 0.5, fontSize: 20, fontFace: MED, color: "FFFFFF", align: "center" });
      T(s, o.wechat ? `微信号：${o.wechat}` : "微信号：__________", { x: 9.5, y: 5.2, w: 2.85, h: 0.45, fontSize: 15, color: "D0D0D0", align: "center" });
    });
    if (o.line) T(s, o.line, { x: 0.8, y: 5.1, w: 8.35, h: 1.05, fontSize: 18, valign: "middle", lineSpacingMultiple: 1.25 });
    anim(s, [...names.map((t, i) => ({ t, on: i ? "after" : "click", fx: "rise", dur: 350 })), "微信"]);
    s.addNotes(o.note || ""); return s;
  }
  // 隐藏备用页：B1、B2……，讲稿第一句写什么情况跳过来
  function backup(sec, code, sit, big, sub, manual) {
    const s = add("STATEMENT", sec, { hidden: true }); mark(s, "黄");
    T(s, `${code} · ${sit}`, { x: 0.8, y: 1.4, w: 11.73, h: 0.6, fontSize: 26, color: "8A8A8A", align: "center" });
    s.addText(big, { placeholder: "body", fontSize: 40 });
    if (sub) T(s, sub, { x: 0.8, y: 4.95, w: 11.73, h: 0.9, fontSize: 20, color: "555555", align: "center", valign: "top" });
    if (manual) D.foot(s, manual);
    s.addNotes(nt({ say: `（${sit}时跳到这页）${big.replace(/\n/g, "")}。${sub || ""}` })); return s;
  }

  return { TT, nt, mark, markLast, last, hostInfo, cover, closing, section, content, warn, codeBox, manualBlock, promptCols,
    vid, wideVideo, vpanel, vrows, img, shotExplain, twoCards, cardRow, numCards, table, codeword, backup, SOP, BOLD };
}

// 会场投影下沿常被前排挡住（2026-11-30 讲者反馈）：正文整体上移 0.3 英寸
const LIFT = 0.3;
module.exports = { BW_COLORS, SOP, LIFT, deckConfig, kit };
