// 把本地 HTML 截成 PNG（演示截图、版面示意、资料包预览）
// 用法：node shoot.js <in.html> <out.png> [宽度=1600] [高度|full=full] [倍率=2]
// 依赖：playwright（npm i playwright 或 npx playwright install chromium）；可用 CHROME_PATH 指定浏览器
let pw; try { pw = require('playwright'); } catch (e) { pw = require(process.env.PLAYWRIGHT_PATH || 'playwright-core'); }
const path = require('path');
const [, , inp, out, w = 1600, h = 'full', sc = 2] = process.argv;
if (!inp || !out) { console.error('用法：node shoot.js <in.html> <out.png> [宽度] [高度|full] [倍率]'); process.exit(1); }
(async () => {
  const b = await pw.chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {});
  const p = await b.newPage({ viewport: { width: +w, height: h === 'full' ? 800 : +h }, deviceScaleFactor: +sc });
  await p.goto('file://' + path.resolve(inp)); await p.waitForTimeout(400);
  const el = await p.$('.pg, .app, body > div');            // 页面最外层容器：只截内容，不截多余白边
  if (h === 'full' && el) await el.screenshot({ path: out }); else await p.screenshot({ path: out, fullPage: h === 'full' });
  await b.close();
})();
