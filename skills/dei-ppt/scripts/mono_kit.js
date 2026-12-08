// 黑白版组件库：deck_engine.js 之上的一层，规范见 references/mono-mode.md
// 来历：2026-11 一场讲师培训课，讲者三轮反馈后认可的样子：纯黑白、只用圆角、无描边、主体垂直居中、
//       不要装饰图形、强调靠字重（Keynote 不认文字底色）、链接做成可点的按钮、用到 AI 的地方配提示词页。
// 用法（内容文件里）：
//   const K = require(path.join(path.dirname(ENGINE), "mono_kit.js"));
//   const D = E.createDeck({ ..., theme: K.THEME, animate: false });
//   const k = K.kit(D, { assets: A, logo: { file: "logo.png", white: "logo_white.png", ratio: 4.6 }, tags: [...], en: "..." });
const fs = require("fs");

const INK = "111111", GRAY = "F2F2F0", MID = "6B6B66", SOFT = "B5B5B0", RED = "E5484D", WHITE = "FFFFFF";
const HEAD = "Source Han Sans SC Bold", HEAVY = "Source Han Sans SC Heavy", MEDIUM = "Source Han Sans SC Medium", BODY = "Source Han Sans SC", LIGHT = "Source Han Sans SC Light";
// 字重（2026-11-29 讲者反馈「有的文字太粗了」）：Heavy 只留给封面 / 章节页大标题和标题里那一个关键词；卡片大字、步骤、整页一句话一律 Medium。
const EN = "Bodoni 72 Smallcaps";
const THEME = {
  name: "黑白", head: MEDIUM, med: MEDIUM, body: BODY,
  colors: { dk1: INK, lt1: WHITE, dk2: MID, lt2: "FAFAFA", accent1: INK, accent2: "444444", accent3: GRAY, accent4: RED, accent5: "CFCFCA", accent6: "E6E6E2", hlink: INK, folHlink: MID },
};

// 图片宽高（PNG / JPEG），按原比例算框用
function imgSize(file) {
  const b = fs.readFileSync(file);
  if (b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
  let i = 2;
  while (i < b.length) {
    if (b[i] !== 0xff) { i++; continue; }
    const m = b[i + 1], len = b.readUInt16BE(i + 2);
    if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
    i += 2 + len;
  }
  throw new Error("读不出图片尺寸：" + file);
}

function kit(D, opt = {}) {
  const { pres, T, add, P } = D;
  const A = (opt.assets || "").replace(/\/?$/, "/");
  const logo = opt.logo || null; // { file, white, ratio }
  const TAGS = opt.tags || [];
  const ENTAG = opt.en || TAGS.join(" · ");
  const YEAR = opt.year || String(new Date().getFullYear());
  const RR = pres.shapes.ROUNDED_RECTANGLE;
  const has = (f) => !!f && fs.existsSync(A + f);

  // ---------- 打组：自己画的形状也要进组（引擎按 objectName 前缀收拢），否则会盖住组里的字 ----------
  let CUR = null;
  const grp = (s, name, fn) => { const p = CUR; CUR = name; try { return D.grp(s, name, fn); } finally { CUR = p; } };
  const on = (n) => (CUR ? `grp:${CUR}|${n}` : n);

  // ---------- 标题强调：一处关键词 Heavy，其余 Light ----------
  const TT = (a, hi, b = "") => [{ text: a, options: { fontFace: LIGHT } }, { text: hi, options: { fontFace: HEAVY } }, { text: b, options: { fontFace: LIGHT } }];
  // 主体在标题底（1.5）和页脚顶（6.7）之间垂直居中：给主体总高，返回起点 y
  const V = (h) => 1.5 + (5.2 - h) / 2;

  // ---------- 小部件：全部圆角、无描边、颜色写死十六进制 ----------
  const TONE = { gray: [GRAY, INK, MID], black: [INK, WHITE, SOFT], white: [WHITE, INK, MID] };
  function card(s, x, y, w, h, tone = "gray", r = 0.14) {
    s.addShape(RR, { x, y, w, h, rectRadius: r, fill: { color: TONE[tone][0] }, line: { type: "none" }, objectName: on("card") });
  }
  function dot(s, x, y, d, text, o = {}) { // 黑底圆点 + 白字（编号、勾）
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: o.fill || INK }, line: { type: "none" }, objectName: on("圆点") });
    T(s, text, { x, y, w: d, h: d, fontSize: o.size || 16, bold: true, color: o.color || WHITE, align: "center", valign: "middle" });
  }
  function chip(s, x, y, text, o = {}) {
    const w = o.w || (0.5 + text.length * 0.19), h = o.h || 0.42;
    grp(s, "标签-" + text, () => {
      s.addShape(RR, { x, y, w, h, rectRadius: h / 2, fill: { color: o.fill || INK }, line: { type: "none" }, objectName: on("chip") });
      T(s, text, { x, y, w, h, fontSize: o.size || 14, color: o.color || WHITE, bold: true, align: "center", valign: "middle" });
    });
  }
  // 段落标签：标题上方一行灰色小字（2026-11-29 讲者反馈：左上角黑色圆角胶囊「显得突兀」，不再用形状）
  const kick = (s, text) => T(s, text, { x: 0.8, y: 0.22, w: 9, h: 0.32, fontSize: 13, color: MID, charSpacing: 1, valign: "middle" });
  function dashed(s, x, y, w, h, label, icon) { // 占位框是唯一允许有（虚线）描边的形状：一眼看出「这里还没放」
    grp(s, "占位-" + label, () => {
      s.addShape(RR, { x, y, w, h, rectRadius: 0.14, fill: { color: GRAY }, line: { color: SOFT, width: 1.25, dashType: "dash" }, objectName: on("占位框") });
      T(s, `${icon}  ${label}`, { x: x + 0.2, y, w: w - 0.4, h, fontSize: 15, color: MID, align: "center", valign: "middle" });
    });
  }
  const ph = (s, x, y, w, h, label) => dashed(s, x, y, w, h, "这里放：" + label, "📷");
  const link = (s, x, y, w, h, label) => dashed(s, x, y, w, h, "这里插入链接：" + label, "🔗");
  // 真链接：浅灰圆角按钮，形状和文字都挂超链接（Keynote 会把超链接文字染成墨黑，所以不用黑底）
  function linkBtn(s, x, y, w, h, label, url) {
    if (!url) return link(s, x, y, w, h, label);
    grp(s, "链接-" + label, () => {
      s.addShape(RR, { x, y, w, h, rectRadius: Math.min(0.2, h / 2), fill: { color: GRAY }, line: { type: "none" }, hyperlink: { url, tooltip: label }, objectName: on("链接底") });
      T(s, [{ text: "🔗  " + label, options: { hyperlink: { url, tooltip: label }, color: INK } }], { x: x + 0.2, y, w: w - 0.4, h, fontSize: 17, bold: true, align: "center", valign: "middle" });
    });
  }
  // 图片：文件还没有就自动出占位框；截图和照片请先用 shot.py round 做成圆角 PNG
  function pic(s, file, x, y, w, h) { if (!has(file)) return ph(s, x, y, w, h, file); s.addImage({ path: A + file, x, y, w, h, objectName: on(file) }); }
  const ratio = (f, fallback = 16 / 9) => (has(f) ? (([w, h]) => w / h)(imgSize(A + f)) : fallback);
  const cap = (s, text, x, y, w, o = {}) => T(s, text, { x, y, w, h: o.h || 0.42, fontSize: o.size || 14, color: MID, align: o.align || "center", valign: "top", bold: !!o.bold });

  function bigCard(s, x, y, w, h, big, small, o = {}) {
    const tone = o.tone || "gray", [, c1, c2] = TONE[tone];
    grp(s, o.name || big, () => {
      card(s, x, y, w, h, tone);
      if (o.num) T(s, o.num, { x: x + 0.3, y: y + 0.22, w: 1.8, h: 0.45, fontSize: 16, color: c2, bold: true });
      const runs = small ? [{ text: big, options: { breakLine: true } }, { text: small, options: { fontSize: o.small || 18, color: c2, fontFace: BODY } }] : big;
      T(s, runs, { x: x + 0.25, y: y + (o.num ? 0.3 : 0), w: w - 0.5, h: h - (o.num ? 0.3 : 0), fontSize: o.size || 28, fontFace: o.font || MEDIUM, color: o.color || c1,
        align: o.align || "center", valign: "middle", paraSpaceAfter: 8 });
    });
  }
  // 一排卡片 + 箭头；hi = 下标或 "last"，那一张用墨黑
  function flow(s, items, y, o = {}) {
    const k = items.length, ar = 0.5, w = (11.7 - ar * (k - 1)) / k, h = o.h || 1.8;
    items.forEach((it, i) => {
      const x = 0.8 + i * (w + ar), [big, small] = Array.isArray(it) ? it : [it, ""];
      const tone = o.hi === i || (o.hi === "last" && i === k - 1) ? "black" : "gray";
      bigCard(s, x, y, w, h, big, small, { tone, size: big.length > 6 ? Math.min(o.size || 24, 24) : (o.size || 24), small: o.small || 15, name: `步${i + 1}` });
      if (i < k - 1) T(s, "→", { x: x + w, y, w: ar, h, fontSize: 24, color: INK, align: "center", valign: "middle", bold: true });
    });
  }
  // 一排等宽卡片（自动居中），items: [大字, 小字?]；hi 同 flow
  function cards(s, items, y, h, o = {}) {
    const k = items.length, gap = o.gap ?? 0.2, w = (11.7 - gap * (k - 1)) / k;
    items.forEach((it, i) => {
      const [big, small] = Array.isArray(it) ? it : [it, ""];
      bigCard(s, 0.8 + i * (w + gap), y, w, h, big, small, { tone: o.hi === i || (o.hi === "last" && i === k - 1) ? "black" : "gray",
        size: o.size || 28, small: o.small, num: o.num ? (typeof o.num === "function" ? o.num(i) : String(i + 1).padStart(2, "0")) : undefined, name: o.name ? o.name(i) : undefined });
    });
  }
  function listCard(s, x, y, w, h, head, lines, o = {}) {
    const tone = o.tone || "gray", [, c1] = TONE[tone];
    grp(s, head, () => {
      card(s, x, y, w, h, tone);
      T(s, head, { x: x + 0.35, y: y + 0.3, w: w - 0.7, h: 0.6, fontSize: o.headSize || 26, fontFace: MEDIUM, color: o.headColor || c1, valign: "middle" });
      if (lines.length) T(s, lines.map((t, i) => ({ text: t, options: { breakLine: i < lines.length - 1, bullet: { indent: 18 } } })),
        { x: x + 0.35, y: y + 1.05, w: w - 0.7, h: h - 1.3, fontSize: o.size || 20, color: c1, valign: "top", paraSpaceAfter: 10 });
    });
  }
  // 打勾清单，整体垂直居中
  function ticks(s, items, gap = 0.82, size = 21) {
    const y0 = V(items.length * gap - (gap - 0.58));
    items.forEach((t, i) => grp(s, `勾${i + 1}`, () => {
      const y = y0 + i * gap;
      dot(s, 0.8, y + 0.06, 0.46, "✓");
      T(s, t, { x: 1.5, y, w: 11, h: 0.58, fontSize: size, valign: "middle" });
    }));
  }
  // 编号步骤，放在一张卡里（x, y, w 给卡片位置）
  function steps(s, items, x, y, w, o = {}) {
    const gap = o.gap || 0.86, h = 0.35 * 2 + items.length * gap - (gap - 0.58);
    grp(s, o.name || "步骤", () => {
      card(s, x, y, w, h);
      items.forEach((t, i) => { const yy = y + 0.35 + i * gap; dot(s, x + 0.35, yy + 0.04, 0.5, String(i + 1), { size: 18 });
        T(s, t, { x: x + 1.05, y: yy, w: w - 1.3, h: 0.58, fontSize: o.size || 22, fontFace: MEDIUM, valign: "middle" }); });
    });
    return h;
  }
  const head = (s, title, k) => { if (k) kick(s, k); s.addText(title, { placeholder: "title" }); };

  // ---------- 页面 ----------
  // 封面 / 封底：白底黑字，Heavy 大标题，主体垂直居中；左上 logo（合作方 logo 留位置给对方自己放）
  function cover(sec, o) {
    const s = add("COVER", sec);
    s.background = { color: WHITE };
    if (logo && o.logoTop !== false && has(logo.file)) s.addImage({ path: A + logo.file, x: 0.8, y: 0.62, w: 0.5 * logo.ratio, h: 0.5, objectName: "logo" });
    T(s, o.year || YEAR, { x: 10.6, y: 0.55, w: 1.95, h: 0.6, fontFace: EN, fontSize: 32, align: "right" });
    T(s, o.title, { x: 0.6, y: 2.35, w: 12.13, h: 1.4, fontFace: HEAVY, fontSize: o.size || 66, align: "center", valign: "middle" });
    if (o.sub) T(s, o.sub, { x: 0.6, y: 3.85, w: 12.13, h: 0.7, fontFace: LIGHT, fontSize: 30, align: "center", valign: "middle" });
    if (o.info) T(s, o.info, { x: 0.6, y: 4.85, w: 12.13, h: 0.45, fontSize: 18, align: "center", color: MID });
    TAGS.slice(0, 3).forEach((t, i) => T(s, t, { x: [0.8, 4.67, 8.53][i], y: 6.75, w: 4, h: 0.35, fontFace: EN, fontSize: 14, color: MID, charSpacing: 2, align: ["left", "center", "right"][i] }));
    s.addNotes(o.note || "");
    return s;
  }
  // 章节页：黑底白字，右下角白色 logo
  function section(sec, title, sub, note) {
    const s = add("COVER", sec);
    s.background = { color: INK };
    T(s, title, { x: 0.9, y: 2.45, w: 11.5, h: 1.4, fontSize: 60, fontFace: HEAVY, color: WHITE, valign: "bottom" });
    if (sub) T(s, sub, { x: 0.9, y: 4.0, w: 11.5, h: 0.6, fontSize: 26, fontFace: LIGHT, color: SOFT, valign: "top" });
    if (ENTAG) T(s, ENTAG, { x: 0.9, y: 6.7, w: 7, h: 0.35, fontFace: EN, fontSize: 14, color: SOFT, charSpacing: 3 });
    if (logo && has(logo.white)) s.addImage({ path: A + logo.white, x: 12.35 - 0.38 * logo.ratio, y: 6.69, w: 0.38 * logo.ratio, h: 0.38, objectName: "logo-白" });
    s.addNotes(note || "");
    return s;
  }
  // 小结：左上「小结」标签 + 打勾清单
  function summary(sec, title, items, note, k = "小结") { const s = add("CONTENT", sec); head(s, title, k); ticks(s, items); s.addNotes(note); return s; }
  // 整页大图（先震一下）：一张授课大图 + 左下黑色图注胶囊
  function hero(sec, file, caption, note) {
    const s = add("COVER", sec);
    s.background = { color: WHITE };
    pic(s, file, 0.5, 0.45, 12.33, 6.6);
    if (caption) grp(s, "图注", () => {
      const w = Math.min(11, 0.9 + caption.length * 0.27);
      s.addShape(RR, { x: 0.85, y: 5.85, w, h: 0.75, rectRadius: 0.375, fill: { color: INK }, line: { type: "none" }, objectName: on("图注底") });
      T(s, caption, { x: 0.85, y: 5.85, w, h: 0.75, fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
    });
    s.addNotes(note || "");
    return s;
  }
  // 照片墙：4 列 × N 行，每张 4:3 圆角图 + 一句图注；files: [[文件, 图注], ...]
  function wall(sec, title, files, note, o = {}) {
    const s = add("CONTENT", sec);
    head(s, title, o.kick);
    const cols = o.cols || 4, rows = Math.ceil(files.length / cols), w = o.w || 2.8, h = w * (o.ar || 0.75), gx = 0.17, gy = 0.55;
    const x0 = (13.333 - (cols * w + (cols - 1) * gx)) / 2, y0 = V(rows * h + (rows - 1) * gy + 0.43);
    files.forEach(([f, c], i) => {
      const x = x0 + (i % cols) * (w + gx), y = y0 + Math.floor(i / cols) * (h + gy);
      grp(s, "照片" + (i + 1), () => { pic(s, f, x, y, w, h); if (c) T(s, c, { x, y: y + h + 0.05, w, h: 0.38, fontSize: 12, color: MID, align: "center", valign: "middle" }); });
    });
    s.addNotes(note || "");
    return s;
  }
  // 证据页：左边截图（按原比例），右边几行要点，右下写来源；lines: [[文字, 字号?, 粗?], ...]
  function evidence(sec, title, k, file, lines, source, note, o = {}) {
    const s = add("CONTENT", sec);
    head(s, title, k);
    const w = o.w || 7.9, h = Math.min(o.maxH || 5.0, w / ratio(file)), ww = h * ratio(file), y = V(h), xt = 0.8 + ww + 0.35;
    pic(s, file, 0.8, y, ww, h);
    const runs = [];
    lines.forEach(([t, size, heavy], i) => { if (i) runs.push({ text: " ", options: { fontSize: 12, breakLine: true } });
      runs.push({ text: t, options: { fontSize: size || 20, fontFace: heavy ? MEDIUM : BODY, breakLine: i < lines.length - 1 } }); });
    T(s, runs, { x: xt, y, w: 12.53 - xt, h: h - 0.5, valign: "middle" });
    if (source) T(s, "来源：" + source, { x: xt, y: y + h - 0.45, w: 12.53 - xt, h: 0.45, fontSize: 11, color: MID, valign: "bottom" });
    s.addNotes(note || "");
    return s;
  }
  // 数字卡：竖排几张，第一张墨黑；items: [[大数字, 说明], ...]
  function stats(s, items, x, y, w, o = {}) {
    const h = o.h || 1.27, gap = o.gap || 0.15;
    items.forEach(([big, t], i) => grp(s, "数字" + (i + 1), () => {
      const yy = y + i * (h + gap), dark = i === 0 && o.first !== false; card(s, x, yy, w, h, dark ? "black" : "gray");
      T(s, [{ text: big + "  ", options: { fontSize: o.size || 32, fontFace: HEAVY } }, { text: t, options: { fontSize: o.small || 15 } }], { x: x + 0.3, y: yy, w: w - 0.5, h, valign: "middle", color: dark ? WHITE : INK });
    }));
    return items.length * (h + gap) - gap;
  }
  // 先猜：整页一个问题，不贴「错误 / 正确」标签。讲稿写「（请两三个人说，不评价，下一页揭晓）」
  function guess(sec, k, a, hi, note) {
    const s = add("STATEMENT", sec);
    T(s, k, { x: 0.8, y: 1.1, w: 11.73, h: 0.5, fontSize: 18, color: MID, align: "center" });
    s.addText([{ text: a, options: { fontFace: LIGHT } }, { text: hi, options: { fontFace: HEAVY } }], { placeholder: "body", fontSize: 48 });
    s.addNotes(note);
    return s;
  }
  // 先猜（卡片版）：同一排卡片先原样给出，问「你觉得怎么样？」；揭晓页用 reveal 画同一排、加红叉
  function guessCards(sec, title, k, items, ask, note) {
    const s = add("CONTENT", sec); head(s, title, k);
    const y = V(3.7), n = items.length, w = (11.7 - 0.2 * (n - 1)) / n;
    items.forEach((t, i) => bigCard(s, 0.8 + i * (w + 0.2), y, w, 2.8, t, "", { num: `${i + 1}`, size: 34 }));
    if (ask) T(s, ask, { x: 0.8, y: y + 3.2, w: 11.7, h: 0.5, fontSize: 20, color: MID, align: "center" });
    s.addNotes(note);
    return s;
  }
  function reveal(sec, title, k, items, why, note) {
    const s = add("CONTENT", sec); head(s, title, k);
    const y = V(3.7), n = items.length, w = (11.7 - 0.2 * (n - 1)) / n;
    items.forEach((t, i) => grp(s, t, () => {
      const x = 0.8 + i * (w + 0.2); card(s, x, y, w, 2.8);
      T(s, t, { x, y, w, h: 2.8, fontSize: 34, fontFace: MEDIUM, color: SOFT, align: "center", valign: "middle" });
      T(s, "✕", { x: x + w - 0.85, y: y + 0.1, w: 0.7, h: 0.7, fontSize: 32, color: RED, bold: true, align: "center", valign: "middle" });
    }));
    if (why) T(s, why, { x: 0.8, y: y + 3.2, w: 11.7, h: 0.5, fontSize: 20, color: MID, align: "center" });
    s.addNotes(note);
    return s;
  }
  // 错误做法：两张卡，标题红色 ✕
  function wrong(s, items, y) {
    const n = items.length, w = (11.7 - 0.2 * (n - 1)) / n;
    items.forEach(([h, lines], i) => listCard(s, 0.8 + i * (w + 0.2), y, w, 3.0, "✕  " + h, lines, { headColor: RED, size: 22 }));
  }
  // 逐级深入：台阶，一级比一级高，最后一级墨黑；items: [[名字, 一句话], ...]
  function stairs(sec, title, k, items, note) {
    const s = add("CONTENT", sec); head(s, title, k);
    const n = items.length, w = (11.7 - 0.2 * (n - 1)) / n, top = 4.6, low = 2.6, base = V(top) + top;
    items.forEach(([t, sub], i) => grp(s, t, () => {
      const x = 0.8 + i * (w + 0.2), h = low + (top - low) * (n === 1 ? 1 : i / (n - 1)), y = base - h, dark = i === n - 1;
      card(s, x, y, w, h, dark ? "black" : "gray");
      T(s, String(i + 1).padStart(2, "0"), { x: x + 0.3, y: y + 0.25, w: 1, h: 0.45, fontSize: 16, bold: true, color: dark ? SOFT : MID });
      T(s, t, { x: x + 0.3, y: y + 0.75, w: w - 0.5, h: 0.7, fontSize: 28, fontFace: MEDIUM, color: dark ? WHITE : INK, valign: "middle", fit: "shrink" });
      T(s, sub, { x: x + 0.3, y: y + 1.5, w: w - 0.5, h: 1.0, fontSize: 16, color: dark ? SOFT : MID, valign: "top" });
    }));
    s.addNotes(note);
    return s;
  }
  // 链接页：真截图 + 可点的按钮（没有 url 时自动变成「这里插入链接」占位）
  function linkPage(sec, title, k, file, label, url, note, o = {}) {
    const s = add("CONTENT", sec); head(s, title, k);
    const bh = 0.85, gap = 0.3, maxH = 5.2 - bh - gap - 0.1, w0 = o.w || 9.5;
    const h = Math.min(maxH, w0 / ratio(file)), w = h * ratio(file), y = V(h + gap + bh), x = (13.333 - w) / 2;
    pic(s, file, x, y, w, h);
    const bw = Math.min(7, 2 + label.length * 0.3);
    linkBtn(s, (13.333 - bw) / 2, y + h + gap, bw, bh, label, url);
    s.addNotes(note || "");
    return s;
  }
  // 提示词页：一张浅灰卡，提示词原文可直接复制；原文同时写进讲者备注
  // 写法：角色 + 输入材料 + 分步输出 + 约束（只用给定材料、不编造、拿不准标【待确认】）
  function promptPage(sec, k, title, prompt, note) {
    const s = add("CONTENT", sec);
    head(s, title, k);
    const h = 5.0, y = V(h);
    grp(s, "提示词", () => {
      card(s, 0.8, y, 11.7, h);
      chip(s, 1.1, y + 0.25, "提示词 · 可直接复制", { w: 2.3, h: 0.36, size: 12 });
      T(s, prompt, { x: 1.1, y: y + 0.75, w: 11.1, h: h - 0.95, fontSize: 15, color: INK, valign: "top", paraSpaceAfter: 3, fit: "shrink" });
    });
    s.addNotes((note || "") + "\n\n【提示词原文】\n" + prompt);
    return s;
  }
  // 提问答疑：一张大墨黑卡
  function qa(sec, title, k, note) {
    const s = add("CONTENT", sec); head(s, title || TT("最后留一段", "提问答疑"), k);
    bigCard(s, 0.8, V(3.0), 11.7, 3.0, "提问答疑", "", { size: 72, tone: "black" });
    s.addNotes(note || "");
    return s;
  }

  // ================= 2026-12 嘉欣海报课沉淀：真图版式（讲者评价「很有设计感」） =================
  const W = 13.333;
  // 作品图：定高算宽、保持原比例，下面一行「@作者」署名（别人的作品必须署名）
  function poster(s, file, x, y, h, o = {}) {
    const w = h * ratio(file, 0.75);
    grp(s, "图" + (o.name || file), () => {
      pic(s, file, x, y, w, h);
      if (o.credit) T(s, (/^[@（(]/.test(o.credit) ? "" : "@") + o.credit, { x: x - 0.3, y: y + h + 0.05, w: w + 0.6, h: 0.3, fontSize: 11, color: o.dark ? SOFT : MID, align: "center" });
    });
    return w;
  }
  // 一排作品居中；总宽超过 maxW 自动缩高，不会出页。credits 与 files 一一对应
  function posterRow(s, files, h, o = {}) {
    const gap = o.gap ?? 0.28, maxW = o.maxW || 11.7, sum = files.reduce((a, f) => a + ratio(f, 0.75), 0);
    if (h * sum + gap * (files.length - 1) > maxW) h = (maxW - gap * (files.length - 1)) / sum;
    const ws = files.map((f) => h * ratio(f, 0.75)), tot = ws.reduce((a, b) => a + b) + gap * (files.length - 1);
    const x0 = o.x ?? (W - tot) / 2, y = o.y ?? V(h + 0.35); let x = x0;
    files.forEach((f, i) => { poster(s, f, x, y, h, { dark: o.dark, credit: (o.credits || [])[i], name: (o.names || [])[i] }); x += ws[i] + gap; });
    return { y, x0, tot, h };
  }
  // 截图放进框里：保持比例、居中
  function fitPic(s, f, x, y, w, h, name) {
    const r = ratio(f, 1.6); let ww = w, hh = w / r; if (hh > h) { hh = h; ww = h * r; }
    grp(s, name || f, () => pic(s, f, x + (w - ww) / 2, y + (h - hh) / 2, ww, hh));
    return [x + (w - ww) / 2, y + (h - hh) / 2, ww, hh];
  }

  // ---------- 学员要发的指令 ----------
  // 【】里的字标红（学员换成自己的）；【1. …】这种段标签不标红
  const redRuns = (line, base = {}) => line.split(/(【[^】\n]*】)/).filter(Boolean).map((p) => ({ text: p, options: Object.assign({}, base, /^【[^\d]/.test(p) ? { color: RED } : {}) }));
  const linesRuns = (lines, size) => {
    const out = [];
    lines.forEach((l, i) => redRuns(l || " ").forEach((r, j, arr) => out.push({ text: r.text, options: Object.assign({ fontSize: size }, r.options, j === arr.length - 1 && i < lines.length - 1 ? { breakLine: true } : {}) })));
    return out;
  };
  // 三段式指令原文拆段：开头几行 = 角色；【1. 读哪些材料】【2. …】【3. …】= 给材料 / 给格式 / 给边界
  function parseInstr(txt) {
    const L = txt.split("\n"), pre = [], secs = []; let cur = null;
    L.forEach((l) => { if (/^【\d\./.test(l)) { cur = { lab: l, body: [] }; secs.push(cur); } else if (cur) cur.body.push(l); else pre.push(l); });
    secs.forEach((x) => { while (x.body.length && !x.body[x.body.length - 1].trim()) x.body.pop(); while (x.body.length && !x.body[0].trim()) x.body.shift(); });
    return { pre: pre.filter((x) => x.trim()), secs };
  }
  const TAG3 = { 1: ["给材料", "读哪些材料"], 2: ["给格式", "做什么 · 输出什么格式"], 3: ["给边界", "绝对不能破的规矩"] };
  // 长指令：满宽多行，每行 = 左边黑色标签块 + 右边灰卡原文；字号自动缩到放得下（≥12）
  // 2026-12 讲者：「一边空、一边挤，看着很随意」→ 不再左右分栏。原文放在组名「指令N」里，build --handbook 会逐字核对
  function instrRows(s, txt, o = {}) {
    const { pre, secs } = parseInstr(txt);
    const labW = 2.5, gap = 0.14, bx = 0.8 + labW + gap, bw = 11.7 - labW - gap, rg = 0.14;
    const rows = []; if (pre.length) rows.push({ tag: o.roleTag || ["角色", "先告诉它你是谁"], body: pre });
    secs.forEach((x) => rows.push({ tag: (o.tags || TAG3)[x.lab.match(/【(\d)/)[1]] || [x.lab.replace(/[【】]/g, ""), ""], body: x.body }));
    if (!rows.length) rows.push({ tag: ["指令", ""], body: txt.split("\n") });
    const est = (fs) => rows.map((r) => {
      const cpl = Math.floor((bw - 0.7) / (fs / 72));
      const n = r.body.reduce((a, l) => a + Math.max(1, Math.ceil(l.length / cpl)), 0);
      return Math.max(0.72, n * fs / 72 * 1.42 + 0.3);
    });
    const limit = (o.maxH || 4.75) - 0.4 - (o.hint ? 0.5 : 0); let fs = o.size || 18, hs = est(fs);
    while (hs.reduce((a, b) => a + b) + rg * (rows.length - 1) > limit && fs > 12) { fs -= 1; hs = est(fs); }
    const H = 0.4 + hs.reduce((a, b) => a + b) + rg * (rows.length - 1); let y = o.y ?? V(H + (o.hint ? 0.55 : 0));
    T(s, o.label || "复制整段 · 发送　　红色【】里换成你的", { x: 0.8, y, w: 8, h: 0.32, fontSize: 13, color: MID, valign: "middle" });
    y += 0.4;
    rows.forEach((r, i) => {
      const h = hs[i];
      grp(s, "段" + (i + 1), () => { card(s, 0.8, y, labW, h, "black");
        T(s, [{ text: r.tag[0], options: { fontSize: 21, fontFace: MEDIUM, color: WHITE, breakLine: !!r.tag[1] } }].concat(r.tag[1] ? [{ text: r.tag[1], options: { fontSize: 11, color: SOFT } }] : []), { x: 0.95, y, w: labW - 0.3, h, valign: "middle" }); });
      grp(s, "指令" + (i + 1), () => { card(s, bx, y, bw, h);
        T(s, linesRuns(r.body, fs), { x: bx + 0.3, y, w: bw - 0.55, h, valign: "middle", paraSpaceAfter: 2 }); });
      y += h + rg;
    });
    if (o.hint) T(s, o.hint, { x: 0.8, y: y + 0.02, w: 11.7, h: 0.42, fontSize: 16, color: /^注意/.test(o.hint) ? RED : MID });
    return y;
  }
  // 一两句的短指令：一张墨黑卡、大字（可和左边一张图并排：传 x、w）
  function say(s, txt, o = {}) {
    const size = o.size || 28, w = o.w || 11.7, x = o.x ?? 0.8;
    const cpl = Math.floor((w - 1.0) / (size / 72)), n = txt.split("\n").reduce((a, l) => a + Math.max(1, Math.ceil(l.length / cpl)), 0);
    const h = o.h || Math.max(1.6, n * size / 72 * 1.5 + 1.0), y = o.y ?? V(h + (o.hint ? 0.6 : 0));
    grp(s, "指令", () => { card(s, x, y, w, h, "black");
      T(s, linesRuns(txt.split("\n"), size).map((r) => Object.assign(r, { options: Object.assign({ fontFace: MEDIUM, color: r.options.color || WHITE }, r.options) })), { x: x + 0.5, y: y + 0.35, w: w - 1.0, h: h - 0.5, valign: "middle" }); });
    T(s, o.label || "复制 · 发送", { x: x + 0.5, y: y + 0.14, w: 4, h: 0.3, fontSize: 12, color: SOFT, valign: "middle" });
    if (o.hint) T(s, o.hint, { x, y: y + h + 0.15, w, h: 0.42, fontSize: 17, color: /^注意/.test(o.hint) ? RED : MID, align: o.align || "left" });
    return y + h;
  }
  // 指令页：长的走 instrRows，o.one 走 say；讲稿后面附原文
  function instrPage(sec, k, title, txt, o = {}) {
    const s = add("CONTENT", sec); head(s, title, k);
    if (o.one) say(s, txt, o); else instrRows(s, txt, o);
    if (o.manual && D.foot) D.foot(s, o.manual, o.mins);
    s.addNotes((o.note || "") + "\n\n【指令原文】\n" + txt); return s;
  }

  // ---------- 竖排条目（图旁边的文字栏）：粗字 + 一行灰字，tone 可 black ----------
  function items(s, list, x, y, w, o = {}) {
    const ih = o.ih || 1.0, g = o.gap ?? 0.16;
    list.forEach(([a, b, tone], i) => grp(s, (o.name || "条") + (i + 1), () => {
      const yy = y + i * (ih + g), dark = tone === "black"; card(s, x, yy, w, ih, tone || "gray");
      T(s, [{ text: a, options: { fontFace: MEDIUM, fontSize: o.size || 21, color: dark ? WHITE : INK, breakLine: !!b } }].concat(b ? [{ text: b, options: { fontSize: o.small || 15, color: dark ? SOFT : MID } }] : []), { x: x + 0.32, y: yy, w: w - 0.55, h: ih, valign: "middle", paraSpaceAfter: 3 });
    }));
    return list.length * (ih + g) - g;
  }

  // ---------- 数字证据页：左边出处 + 大数字 + 一句话 + 原话，右边原文截图（标题图 + 标黄段落，shot.py quote 截） ----------
  // o: { src, big, unit, what, quote, pic, title?, titleH?, h?, lw?, bigSize?, manual? }
  function proof(sec, k, title, o, note) {
    const s = add("CONTENT", sec); head(s, title, k);
    const H = o.h || 4.6, y = V(H), lw = o.lw || 4.2;
    grp(s, "数字", () => {
      T(s, o.src, { x: 0.8, y, w: lw, h: 0.4, fontSize: 14, color: MID });
      T(s, [{ text: o.big, options: { fontSize: o.bigSize || 80, fontFace: MEDIUM } }, { text: o.unit || "", options: { fontSize: 28, fontFace: LIGHT } }], { x: 0.8, y: y + 0.45, w: lw, h: 1.5, valign: "middle" });
      T(s, o.what, { x: 0.8, y: y + 2.0, w: lw, h: 0.9, fontSize: 20, fontFace: MEDIUM, valign: "top" });
      if (o.quote) T(s, o.quote, { x: 0.8, y: y + 2.95, w: lw, h: H - 2.95, fontSize: 15, color: MID, valign: "top", paraSpaceAfter: 4 });
    });
    const x0 = 0.8 + lw + 0.4, pw = 12.53 - x0;
    if (o.title) { const th = o.titleH || 1.0; fitPic(s, o.title, x0, y, pw, th, "原文标题"); fitPic(s, o.pic, x0, y + th + 0.15, pw, H - th - 0.15, "原文"); }
    else fitPic(s, o.pic, x0, y, pw, H, "原文");
    if (o.manual && D.foot) D.foot(s, o.manual);
    s.addNotes(note || ""); return s;
  }

  // ---------- 图文封面：左边课名（Heavy）+ 副标题 + 时间地点，右边三张作品错落（中间最高） ----------
  // o: { kicker, title, sub, info, art: [左, 右, 中] 三个文件, credit: "封面图：…", size? }
  function artCover(sec, o) {
    const s = add("COVER", sec); s.background = { color: WHITE };
    if (logo && o.logoTop !== false && has(logo.file)) s.addImage({ path: A + logo.file, x: 0.8, y: 0.62, w: 0.5 * logo.ratio, h: 0.5, objectName: "logo" });
    if (o.kicker) T(s, o.kicker, { x: 0.8, y: 2.05, w: 6.6, h: 0.45, fontSize: 18, color: MID });
    T(s, o.title, { x: 0.75, y: 2.55, w: 6.4, h: 1.3, fontFace: HEAVY, fontSize: o.size || 54, valign: "middle", fit: "shrink" });
    if (o.sub) T(s, o.sub, { x: 0.8, y: 3.9, w: 6.6, h: 0.65, fontFace: LIGHT, fontSize: 30, valign: "middle" });
    if (o.info) T(s, o.info, { x: 0.8, y: 4.75, w: 6.4, h: 0.7, fontSize: 15, color: MID, valign: "top" });
    const art = o.art || [], set = [[art[0], 3.3, 8.55, 2.0], [art[1], 3.3, 11.45, 2.0], [art[2], 4.2, 10.0, 1.55]];
    set.forEach(([f, h, cx, y], i) => { if (!f) return; const w = Math.min(h * ratio(f, 0.75), 2.9); const hh = w / ratio(f, 0.75); grp(s, "封面图" + (i + 1), () => pic(s, f, cx - w / 2, y + (h - hh) / 2, w, hh)); });
    if (o.credit) T(s, o.credit, { x: 7.3, y: 6.3, w: 5.25, h: 0.3, fontSize: 10, color: SOFT, align: "right" });
    TAGS.slice(0, 3).forEach((t, i) => T(s, t, { x: [0.8, 4.67, 8.53][i], y: 6.75, w: 4, h: 0.35, fontFace: EN, fontSize: 14, color: MID, charSpacing: 2, align: ["left", "center", "right"][i] }));
    s.addNotes(o.note || ""); return s;
  }
  // ---------- 带图章节页：黑底，左边编号 + 标题 + 副标题，右边一两张作品（自动缩到 x≥7.7，不压字） ----------
  function artSection(sec, no, title, sub, files, credits, note) {
    const s = add("COVER", sec); s.background = { color: INK };
    T(s, no, { x: 0.9, y: 1.55, w: 3, h: 0.8, fontFace: EN, fontSize: 40, color: SOFT });
    T(s, title, { x: 0.9, y: 2.4, w: 6.6, h: 1.9, fontSize: 50, fontFace: HEAVY, color: WHITE, valign: "top" });
    if (sub) T(s, sub, { x: 0.9, y: 4.45, w: 6.4, h: 1.0, fontSize: 22, fontFace: LIGHT, color: SOFT, valign: "top" });
    if (ENTAG) T(s, ENTAG, { x: 0.9, y: 6.7, w: 7, h: 0.35, fontFace: EN, fontSize: 14, color: SOFT, charSpacing: 3 });
    const gap = 0.25, sum = files.reduce((a, f) => a + ratio(f, 0.75), 0), h = Math.min(5.0, (12.53 - 7.7 - gap * (files.length - 1)) / sum);
    const ws = files.map((f) => h * ratio(f, 0.75)); let x = 12.53 - ws.reduce((a, b) => a + b) - gap * (files.length - 1); const y0 = 0.95 + (5.0 - h) / 2;
    files.forEach((f, i) => { poster(s, f, x, y0, h, { dark: true, credit: (credits || [])[i] }); x += ws[i] + gap; });
    s.addNotes(note || ""); return s;
  }
  // ---------- 视频：mp4 直接嵌进 PPT，封面用视频第一帧或下载的封面图（douyin_clip.py / jimeng.py --video） ----------
  // 定宽或定高按 o.ratio（默认 16:9；竖屏 9/16）算框，黑色圆角底托；没有文件就画占位框。credit 写「抖音 @作者」
  // 只截要讲的几秒：ffmpeg -ss 00:00:03 -t 8 -i in.mp4 -c copy clip.mp4；文件太大（>50MB）先压
  function video(s, file, x, y, w, h, o = {}) {
    const r = o.ratio || 16 / 9; if (w / h > r) { const ww = h * r; x += (w - ww) / 2; w = ww; } else { const hh = w / r; y += (h - hh) / 2; h = hh; }
    grp(s, "视频" + (o.name || ""), () => {
      card(s, x - 0.08, y - 0.08, w + 0.16, h + 0.16, "black", 0.16);
      if (!has(file)) return ph(s, x, y, w, h, "视频：" + file);
      const cv = o.cover && has(o.cover) ? "data:image/" + (/\.png$/i.test(o.cover) ? "png" : "jpeg") + ";base64," + fs.readFileSync(A + o.cover).toString("base64") : undefined;
      s.addMedia({ type: "video", path: A + file, x, y, w, h, cover: cv, objectName: on("视频" + (o.name || file)) });
    });
    if (o.credit) T(s, o.credit, { x, y: y + h + 0.14, w, h: 0.3, fontSize: 11, color: o.dark ? SOFT : MID, align: "center" });
    return [x, y, w, h];
  }
  // ---------- 图标：icons.py 下的透明 PNG；只当标记用，同页同尺寸 ----------
  function icon(s, name, x, y, d = 0.5, o = {}) { const f = (o.dir || "icons/") + name + (o.white ? "_w" : "") + ".png"; if (!has(f)) return ph(s, x, y, d, d, name); s.addImage({ path: A + f, x, y, w: d, h: d, objectName: on("图标" + name) }); }

  return {
    C: { INK, GRAY, MID, SOFT, RED, WHITE }, F: { HEAD, HEAVY, MED: MEDIUM, BODY, LIGHT, EN }, A, has, RR,
    grp, on, TT, V, card, dot, chip, kick, dashed, ph, link, linkBtn, pic, ratio, cap, bigCard, flow, cards, listCard, ticks, steps, head,
    cover, section, summary, hero, wall, evidence, stats, guess, guessCards, reveal, wrong, stairs, linkPage, promptPage, qa,
    poster, posterRow, fitPic, redRuns, linesRuns, parseInstr, instrRows, say, instrPage, items, proof, artCover, artSection, icon, video,
  };
}

// 学员手册里的指令：从代码块逐字取，不手抄（2026-11 起 4 套课都各写了一遍，收成公共函数）
//   const HB = K.handbook(path.join(__dirname, "..", "第N节课手册｜….md"));
//   HB.pick("你是一个海报设计师。")      按代码块开头找
//   HB.under("### A1. 实操一核心指令")   按标题找它下面第一个代码块
// 找不到直接报错：说明手册改了，PPT 要跟着改，不能悄悄用旧字。构建时再加 --handbook 做逐字核对。
function handbook(file) {
  const txt = fs.readFileSync(file, "utf8");
  const blocks = [...txt.matchAll(/```[a-zA-Z]*\n([\s\S]*?)\n```/g)].map((m) => m[1]);
  const pick = (start) => { const b = blocks.find((x) => x.startsWith(start)); if (!b) throw new Error("手册里找不到指令：" + start); return b; };
  const under = (heading) => {
    const i = txt.indexOf(heading); if (i < 0) throw new Error("手册里找不到标题：" + heading);
    const m = txt.slice(i).match(/```[a-zA-Z]*\n([\s\S]*?)\n```/); if (!m) throw new Error("标题下没有代码块：" + heading);
    return m[1];
  };
  return { txt, blocks, pick, under };
}

module.exports = { THEME, kit, imgSize, handbook, INK, GRAY, MID, SOFT, RED, WHITE, HEAD, HEAVY, MEDIUM, BODY, LIGHT, EN };
