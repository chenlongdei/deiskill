// dei-ppt 自动录屏：按分镜脚本操作网页 Demo，CDP screencast 抓帧，frames2mp4（AVFoundation，无需 ffmpeg）合成 1080p MP4。
// 用法：node rec.js <分镜.js> <场景名> <输出.mp4>
//   环境变量：ZOOM=1.33（页面放大，后排看得清；默认 1.33）  COVER=秒（把这一刻的画面放到第一帧，Keynote 拿第一帧当海报）
//   依赖：playwright-core（scripts 下 npm install，或 npx 缓存里的 playwright）+ 一个 Chromium 内核浏览器（Chrome / Edge / Playwright 缓存，或 CHROME=路径）
// 分镜文件：module.exports = { 场景名: async ({ page, start, wait, click, moveTo, scrollBy, typeIn, ff }) => {...} }
//   start(url) 开始录；click(locator) 平滑移动假鼠标再点；ff(true)/ff(false) 包住等大模型的段落，成片里快进 8 倍
const fs = require("fs"), path = require("path"), os = require("os"), { execFileSync } = require("child_process");
function findPlaywright() {
  const tries = [path.join(__dirname, "..", "node_modules", "playwright-core"), path.join(__dirname, "..", "node_modules", "playwright")];
  const npx = path.join(os.homedir(), ".npm", "_npx");
  if (fs.existsSync(npx)) for (const d of fs.readdirSync(npx)) for (const m of ["playwright-core", "playwright"]) tries.push(path.join(npx, d, "node_modules", m));
  for (const t of tries) if (fs.existsSync(path.join(t, "package.json"))) return require(t);
  throw new Error("找不到 playwright：在 dei-ppt/scripts 下运行 npm install playwright-core");
}
function findBrowser() {
  const c = [process.env.CHROME, "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe", "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"];
  const pw = path.join(os.homedir(), "Library", "Caches", "ms-playwright");
  if (fs.existsSync(pw)) for (const d of fs.readdirSync(pw).filter((x) => x.startsWith("chromium-")).sort().reverse())
    c.push(path.join(pw, d, "chrome-mac-arm64", "Google Chrome for Testing.app", "Contents", "MacOS", "Google Chrome for Testing"), path.join(pw, d, "chrome-mac", "Chromium.app", "Contents", "MacOS", "Chromium"));
  return c.find((p) => p && fs.existsSync(p));
}
const CURSOR = `(() => { const c = document.createElement('div');
  c.style.cssText='position:fixed;z-index:2147483647;left:0;top:0;width:26px;height:26px;margin:-4px 0 0 -4px;pointer-events:none;background:url("data:image/svg+xml;utf8,<svg xmlns=%27http://www.w3.org/2000/svg%27 width=%2726%27 height=%2726%27><path d=%27M4 2 L4 21 L9 16 L13 24 L16 23 L12 15 L19 15 Z%27 fill=%27black%27 stroke=%27white%27 stroke-width=%271.6%27/></svg>") no-repeat';
  const ring = document.createElement('div'); ring.style.cssText='position:fixed;z-index:2147483646;width:36px;height:36px;margin:-18px 0 0 -18px;border-radius:50%;background:rgba(230,0,18,.25);pointer-events:none;opacity:0;transition:opacity .35s, transform .35s';
  const add = () => { document.body.appendChild(c); document.body.appendChild(ring); };
  if (document.body) add(); else document.addEventListener('DOMContentLoaded', add);
  const z = () => parseFloat(document.documentElement.style.zoom || 1);
  addEventListener('mousemove', e => { c.style.left = e.clientX / z() + 'px'; c.style.top = e.clientY / z() + 'px'; }, true);
  addEventListener('mousedown', e => { ring.style.left = e.clientX / z() + 'px'; ring.style.top = e.clientY / z() + 'px'; ring.style.opacity = 1; ring.style.transform='scale(1.4)'; setTimeout(()=>{ring.style.opacity=0;ring.style.transform='scale(1)'},350); }, true);
})();`;
(async () => {
  const [, , scenesFile, scene, out] = process.argv;
  if (!out) { console.log("用法：node rec.js <分镜.js> <场景名> <输出.mp4>"); process.exit(1); }
  const { chromium } = findPlaywright(); const exe = findBrowser();
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "rec-")), frames = [];
  const browser = await chromium.launch(exe ? { executablePath: exe } : {});
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1, locale: "zh-CN", permissions: ["clipboard-read", "clipboard-write"] });
  await ctx.addInitScript(CURSOR);
  const Z = +(process.env.ZOOM || 1.33);
  await ctx.addInitScript(`document.addEventListener('DOMContentLoaded',()=>{document.documentElement.style.zoom='${Z}'})`);
  const page = await ctx.newPage(), cdp = await ctx.newCDPSession(page); let t0 = null, k = 0;
  cdp.on("Page.screencastFrame", async (f) => { const ts = f.metadata.timestamp; if (t0 === null) t0 = ts;
    const file = path.join(dir, `${String(k++).padStart(5, "0")}.jpg`); fs.writeFileSync(file, Buffer.from(f.data, "base64")); frames.push([file, ts - t0]);
    try { await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }); } catch (e) {} });
  let mx = 960, my = 540; const FF = [], now = () => (frames.length ? frames[frames.length - 1][1] : 0);
  const ff = (on) => { if (on) FF.push([now(), null]); else FF[FF.length - 1][1] = now(); };
  const wait = (s) => page.waitForTimeout(s * 1000);
  const moveTo = async (loc, o = {}) => { await loc.scrollIntoViewIfNeeded(); const b = await loc.boundingBox(); const x = b.x + (o.dx ?? b.width / 2), y = b.y + (o.dy ?? b.height / 2);
    for (let i = 1; i <= 25; i++) { const e = 0.5 - Math.cos(Math.PI * i / 25) / 2; await page.mouse.move(mx + (x - mx) * e, my + (y - my) * e); await page.waitForTimeout(16); } mx = x; my = y; };
  const click = async (loc, o) => { await moveTo(loc, o); await wait(0.3); await page.mouse.down(); await page.mouse.up(); await wait(o?.after ?? 1.2); };
  const scrollBy = async (dy, steps = 30) => { for (let i = 0; i < steps; i++) { await page.mouse.wheel(0, dy / steps); await page.waitForTimeout(25); } };
  const typeIn = async (loc, text) => { await click(loc, { after: 0.3 }); for (const ch of text) { await page.keyboard.type(ch); await page.waitForTimeout(70); } };
  const start = async (url) => { await page.goto(url); await wait(0.8); await page.mouse.move(mx, my); await cdp.send("Page.startScreencast", { format: "jpeg", quality: 88, maxWidth: 1920, maxHeight: 1080 }); };
  const S = require(path.resolve(scenesFile));
  await S[scene]({ page, start, wait, click, moveTo, scrollBy, typeIn, ff });
  await wait(0.5); await cdp.send("Page.stopScreencast"); await browser.close();
  const remap = (t) => { let sh = 0; for (const [a, b] of FF) { const e = b ?? Infinity; if (t >= e) sh += (e - a) * 7 / 8; else if (t > a) sh += (t - a) * 7 / 8; } return t - sh; };
  for (const f of frames) f[1] = remap(f[1]);
  if (process.env.COVER) { const c = +process.env.COVER, hit = [...frames].reverse().find((f) => f[1] <= c) || frames[0];
    const cf = path.join(dir, "cover.jpg"); fs.copyFileSync(hit[0], cf); for (const f of frames) f[1] += 0.08; frames.unshift([cf, 0]); }
  const total = frames[frames.length - 1][1] + 1.0;
  fs.writeFileSync(path.join(dir, "f.tsv"), frames.map(([f, t]) => `${f}\t${t.toFixed(3)}`).join("\n"));
  const bin = path.join(__dirname, "frames2mp4"); if (!fs.existsSync(bin)) execFileSync("swiftc", ["-O", path.join(__dirname, "frames2mp4.swift"), "-o", bin]);
  console.log(execFileSync(bin, [path.join(dir, "f.tsv"), out, total.toFixed(2)]).toString().trim(), `${total.toFixed(1)}s`);
  fs.rmSync(dir, { recursive: true });
})();
