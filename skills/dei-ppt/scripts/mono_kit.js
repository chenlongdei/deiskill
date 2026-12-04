// 黑白版组件库：deck_engine.js 之上的一层，规范见 references/mono-mode.md
// 来历：2026-11 一场讲师培训课，讲者三轮反馈后认可的样子：纯黑白、只用圆角、无描边、主体垂直居中、
//       不要装饰图形、强调靠字重（Keynote 不认文字底色）、链接做成可点的按钮、用到 AI 的地方配提示词页。
// 用法（内容文件里）：
//   const K = require(path.join(path.dirname(ENGINE), "mono_kit.js"));
//   const D = E.createDeck({ ..., theme: K.THEME, animate: false });
//   const k = K.kit(D, { assets: A, logo: { file: "logo.png", white: "logo_white.png", ratio: 4.6 }, tags: [...], en: "..." });
const fs = require("fs");

const INK = "111111", GRAY = "F2F2F0", MID = "6B6B66", SOFT = "B5B5B0", RED = "E5484D", WHITE = "FFFFFF";
const HEAD = "Source Han Sans SC Bold", HEAVY = "Source Han Sans SC Heavy", BODY = "Source Han Sans SC", LIGHT = "Source Han Sans SC Light";
const EN = "Bodoni 72 Smallcaps";
const THEME = {
  name: "黑白", head: HEAD, med: HEAVY, body: BODY,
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
  const kick = (s, text) => chip(s, 0.8, 0.12, text); // 左上角小标签：这页属于哪一段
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
      T(s, runs, { x: x + 0.25, y: y + (o.num ? 0.3 : 0), w: w - 0.5, h: h - (o.num ? 0.3 : 0), fontSize: o.size || 28, fontFace: o.font || HEAVY, color: o.color || c1,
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
      T(s, head, { x: x + 0.35, y: y + 0.3, w: w - 0.7, h: 0.6, fontSize: o.headSize || 26, fontFace: HEAVY, color: o.headColor || c1, valign: "middle" });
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
        T(s, t, { x: x + 1.05, y: yy, w: w - 1.3, h: 0.58, fontSize: o.size || 22, fontFace: HEAVY, valign: "middle" }); });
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
      runs.push({ text: t, options: { fontSize: size || 20, fontFace: heavy ? HEAVY : BODY, breakLine: i < lines.length - 1 } }); });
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
      T(s, t, { x, y, w, h: 2.8, fontSize: 34, fontFace: HEAVY, color: SOFT, align: "center", valign: "middle" });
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
      T(s, t, { x: x + 0.3, y: y + 0.75, w: w - 0.5, h: 0.7, fontSize: 28, fontFace: HEAVY, color: dark ? WHITE : INK, valign: "middle", fit: "shrink" });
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

  return {
    C: { INK, GRAY, MID, SOFT, RED, WHITE }, F: { HEAD, HEAVY, BODY, LIGHT, EN }, A, has, RR,
    grp, on, TT, V, card, dot, chip, kick, dashed, ph, link, linkBtn, pic, ratio, cap, bigCard, flow, cards, listCard, ticks, steps, head,
    cover, section, summary, hero, wall, evidence, stats, guess, guessCards, reveal, wrong, stairs, linkPage, promptPage, qa,
  };
}

module.exports = { THEME, kit, imgSize, INK, GRAY, MID, SOFT, RED, WHITE, HEAD, HEAVY, BODY, LIGHT, EN };
