// dei-ppt 讲台版：企业 / 政企分享的页面，配合黑白版（mono_kit.js）用。规则见 references/talk-mode.md。
// 标杆：2026-12 一场区级企业 AI 赋能分享（50 分钟，72 页，6 段自动录屏 + 一键演示台；讲者「整体效果还不错」）。
//
// 内容文件里：
//   const M = require(.../mono_kit.js); const k = M.kit(D, {...});
//   const TK = require(.../talk_kit.js).kit(D, k, { assets: A });
//   TK.intro(sec, 讲台素材目录, { gallery: "企业" })   每场都放的个人介绍块
//   TK.wins(s, items, o)    算一笔账：结果卡（不用三栏表）
//   TK.flow3(s, steps, o)   可行性页：数据怎么进来 → 怎么处理 → 怎么同步给人
//   TK.dtable(s, head, rows, o)  黑表头表格
//   TK.vidPage(sec, o) / TK.vid(s, name, x, y, w, h)  录屏（assets/video/<名>.mp4 + <名>_cover.png，scripts/demo_rec/rec.js 录）
//   TK.moment(sec, time, title, video, line, note)  「一家 XX 的一天」的一个时刻
"use strict";
const fs = require("fs");
const path = require("path");
const M = require("./mono_kit.js");
const { INK, GRAY, MID, WHITE, HEAVY, MEDIUM, BODY } = M;

function kit(D, k, cfg = {}) {
  const { T, add, P, pres } = D;
  const A = (cfg.assets || D.A || "").replace(/\/?$/, "/");
  const has = (f) => !!f && fs.existsSync(A + f);
  const grp = k.grp, card = k.card, head = k.head;

  // **加粗** → 文本 runs（黑白版强调靠字重）
  const runs = (str, base = {}) => String(str).split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((t) => t.startsWith("**")
    ? { text: t.slice(2, -2), options: Object.assign({}, base, { fontFace: HEAVY }) } : { text: t, options: Object.assign({}, base) });

  // 算一笔账：结果卡。大字 = 赚 / 省多少；下面一行说的是什么；灰字写怎么算。dark = 第几张黑底
  function wins(s, items, o = {}) {
    const n = items.length, gap = 0.2, w = (11.7 - gap * (n - 1)) / n, h = o.h || 3.1, y = o.y || k.V(h + (o.formula ? 0.9 : 0));
    items.forEach(([big, what, how], i) => {
      const x = 0.8 + i * (w + gap), dk = o.dark === i, fg = dk ? WHITE : INK;
      grp(s, `账${i + 1}`, () => {
        card(s, x, y, w, h, dk ? "black" : "gray");
        T(s, big, { x: x + 0.2, y: y + 0.3, w: w - 0.4, h: 0.85, fontSize: n >= 4 ? 26 : 34, fontFace: HEAVY, color: fg, align: "center", valign: "middle" });
        T(s, what, { x: x + 0.2, y: y + 1.2, w: w - 0.4, h: 0.45, fontSize: 18, fontFace: MEDIUM, color: fg, align: "center", valign: "middle" });
        T(s, how, { x: x + 0.25, y: y + 1.85, w: w - 0.5, h: h - 2.0, fontSize: 14, color: dk ? "D0D0D0" : MID, align: "center", valign: "top" });
      });
    });
    k.chip(s, 11.3, 0.45, o.chip || "推算", {});
    if (o.formula) T(s, [{ text: "你自己代入：", options: { color: MID } }, { text: o.formula, options: { fontFace: MEDIUM } }], { x: 0.8, y: y + h + 0.35, w: 11.7, h: 0.5, fontSize: 16, align: "center", valign: "middle" });
    if (o.line) T(s, o.line, { x: 0.8, y: y + h + (o.formula ? 0.85 : 0.35), w: 11.7, h: 0.5, fontSize: 15, color: MID, align: "center", valign: "middle" });
  }

  // 可行性页：三步（最后一步黑底），中间箭头；原则「先导出，再自动」
  function flow3(s, steps, o = {}) {
    const n = steps.length, gap = 0.45, w = (11.7 - gap * (n - 1)) / n, h = o.h || 3.5, y = o.y || k.V(h + (o.line ? 0.9 : 0));
    steps.forEach(([title, body], i) => {
      const x = 0.8 + i * (w + gap), dk = i === n - 1;
      grp(s, `步${i + 1}`, () => {
        card(s, x, y, w, h, dk ? "black" : "gray");
        T(s, `0${i + 1}`, { x: x + 0.3, y: y + 0.25, w: 1, h: 0.35, fontSize: 13, color: dk ? "9A9A9A" : MID });
        T(s, title, { x: x + 0.3, y: y + 0.6, w: w - 0.5, h: 0.6, fontSize: 26, fontFace: HEAVY, color: dk ? WHITE : INK, valign: "middle" });
        T(s, body, { x: x + 0.3, y: y + 1.35, w: w - 0.55, h: h - 1.5, fontSize: 15, color: dk ? "E0E0E0" : "333333", valign: "top", paraSpaceAfter: 8, lineSpacingMultiple: 1.15 });
      });
      if (i < n - 1) T(s, "→", { x: x + w, y: y + h / 2 - 0.3, w: gap, h: 0.6, fontSize: 24, align: "center", valign: "middle", color: MID });
    });
    if (o.line) T(s, runs(o.line), { x: 0.8, y: y + h + 0.35, w: 11.7, h: 0.55, fontSize: 20, align: "center", valign: "middle" });
  }

  // 黑表头表格；单元格里可写 **加粗**
  function dtable(s, headRow, rows, o = {}) {
    const hd = headRow.map((t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: INK } } }));
    const body = rows.map((r) => r.map((c, i) => ({ text: runs(c), options: i === 0 ? { bold: true } : {} })));
    const h = (rows.length + 1) * (o.rowH || 0.6);
    s.addTable([hd, ...body], { x: 0.8, y: o.y || k.V(h), w: 11.7, colW: o.colW, fontSize: o.size || 15, fontFace: BODY, color: INK,
      valign: "middle", margin: [0.06, 0.12, 0.06, 0.12], border: { type: "solid", pt: 0.75, color: "D0D0D0" }, rowH: o.rowH || 0.6, objectName: "表格" });
  }

  // 录屏：video/<名>.mp4 + video/<名>_cover.png（rec.js 已把封面帧放成第一帧，Keynote 拿第一帧当海报）
  const vid = (s, name, x, y, w, h) => k.video(s, `video/${name}.mp4`, x, y, w, h, { cover: `video/${name}_cover.png`, name });
  function vidPage(sec, o) {
    const s = add("CONTENT", sec); head(s, o.title, o.kick);
    vid(s, o.video, 0.8, 1.6, 11.7, o.line ? 4.5 : 5.0);
    if (o.line) T(s, runs(o.line), { x: 0.8, y: 6.2, w: 11.7, h: 0.5, fontSize: 18, align: "center", valign: "middle", color: o.lineColor || INK });
    if (o.manual) D.foot(s, o.manual);
    s.addNotes(o.note || ""); return s;
  }
  // 一天里的一个时刻：黑底时间块 + 标题 + 录屏 + 一句话
  function moment(sec, time, title, video, line, note, o = {}) {
    const s = add("CONTENT", sec);
    grp(s, "钟点", () => { card(s, 0.8, 0.62, 1.75, 0.66, "black", 0.12); T(s, time, { x: 0.8, y: 0.62, w: 1.75, h: 0.66, fontSize: 26, fontFace: HEAVY, color: WHITE, align: "center", valign: "middle" }); });
    T(s, title, { x: 2.8, y: 0.6, w: 9.7, h: 0.7, fontSize: 32, valign: "middle" });
    vid(s, video, 0.8, 1.55, 11.7, 4.6);
    if (line) T(s, runs(line), { x: 0.8, y: 6.25, w: 11.7, h: 0.45, fontSize: 19, align: "center" });
    if (o.manual) D.foot(s, o.manual);
    s.addNotes(note || ""); return s;
  }

  // 个人介绍块（讲者要求每场都放）：从 dei-profile 介绍库的 讲台素材/讲者介绍.json 读，素材复制进 assets/讲台素材/
  // 黑底章节页 → 大会场照片 → 人物页 → 照片墙（gallery = "企业" | "社区"）→ 部分项目卡
  function intro(sec, dir, o = {}) {
    const J = JSON.parse(fs.readFileSync(path.join(dir, "讲者介绍.json"), "utf8")), say = J.say || {}, sub = "讲台素材/";
    const cp = (f) => { if (!f) return null; const src = path.join(dir, f), dst = A + sub + f;
      if (fs.existsSync(src) && (!fs.existsSync(dst) || fs.statSync(src).mtimeMs > fs.statSync(dst).mtimeMs)) { fs.mkdirSync(path.dirname(dst), { recursive: true }); fs.copyFileSync(src, dst); }
      return sub + f; };
    if (o.section !== false) k.section(sec, J.section[0], J.section[1], say.section);
    if (J.hero) k.hero(sec, cp(J.hero.file), J.hero.caption, say.hero);
    P.person(sec, { photo: A + cp(J.photo), name: J.name, tagline: J.tagline, rows: J.rows, animate: false, note: say.person });
    const g = J.galleries && J.galleries[o.gallery || "企业"];
    if (g) k.wall(sec, k.TT(...g.title), g.items.map(([f, c]) => [cp(f), c]), say.gallery, { kick: o.kick || "我是谁" });
    const pj = J.projects;
    if (pj && o.projects !== false) {
      const s = add("CONTENT", sec); head(s, k.TT(...pj.title), o.kick || "我是谁");
      const items = pj.items.slice(0, 6), w = 3.77, h = 1.95, y0 = k.V(2 * h + 0.2);
      items.forEach(([big, who, t], i) => { const x = 0.8 + (i % 3) * (w + 0.2), y = y0 + Math.floor(i / 3) * (h + 0.2);
        grp(s, `项目${i + 1}`, () => { card(s, x, y, w, h);
          T(s, big, { x: x + 0.3, y: y + 0.2, w: w - 0.5, h: 0.65, fontSize: 28, fontFace: HEAVY, valign: "middle" });
          T(s, who, { x: x + 0.3, y: y + 0.88, w: w - 0.5, h: 0.4, fontSize: 16, fontFace: MEDIUM, valign: "middle" });
          T(s, t, { x: x + 0.3, y: y + 1.3, w: w - 0.5, h: 0.55, fontSize: 14, color: MID, valign: "top" }); }); });
      if (pj.line) T(s, pj.line, { x: 0.8, y: 6.2, w: 11.7, h: 0.45, fontSize: 14, color: MID, align: "center" });
      s.addNotes(say.projects || "");
    }
    return Object.assign({}, J, { qr: cp(J.wechat_qr), assistantQr: cp(J.assistant_qr), logo: cp(J.logo), logoWhite: cp(J.logo_white) });
  }

  return { runs, wins, flow3, dtable, vid, vidPage, moment, intro };
}
module.exports = { kit };
