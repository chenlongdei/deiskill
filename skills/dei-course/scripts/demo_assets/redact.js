// 把截图里的名字盖掉并写上替换字（用于真实客户截图脱敏）
// 用法：node redact.js <原图> <输出图> "<x y w h;x y w h>" [替换字=客户] [字色=205,205,212]
// 坐标来自 ocr_find；补丁颜色取补丁上下边一圈像素的中位数（取最暗会偏黑，跨颜色空间取色会偏亮）
let pw; try { pw = require('playwright'); } catch (e) { pw = require(process.env.PLAYWRIGHT_PATH || 'playwright-core'); }
const fs = require('fs');
const [, , src, out, boxes, word = '客户', fg = '205,205,212'] = process.argv;
if (!boxes) { console.error('用法：node redact.js <原图> <输出图> "<x y w h;...>" [替换字] [字色]'); process.exit(1); }
(async () => {
  const b = await pw.chromium.launch(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {});
  const p = await b.newPage(); await p.setContent('<html><body></body></html>');
  const SRC = 'data:image/png;base64,' + fs.readFileSync(src).toString('base64');   // data URL：避免画布被跨域污染
  const data = await p.evaluate(async ([boxes, SRC, word, fg]) => {
    const img = new Image(); img.src = SRC; await img.decode();
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height; const g = c.getContext('2d');
    g.drawImage(img, 0, 0);
    for (const bx of boxes.split(';').filter(Boolean)) {
      const [x, y, w, h] = bx.trim().split(/\s+/).map(Number); const px = [];
      const rd = (xx, yy) => { const d = g.getImageData(xx, yy, 1, 1).data; px.push([d[0], d[1], d[2]]); };
      for (let xx = x - 4; xx < x + w + 4; xx += 2) { rd(xx, y - 5); rd(xx, y + h + 5); }
      px.sort((p1, p2) => (p1[0] + p1[1] + p1[2]) - (p2[0] + p2[1] + p2[2]));
      g.fillStyle = 'rgb(' + px[Math.floor(px.length / 2)] + ')'; g.fillRect(x - 3, y - 3, w + 6, h + 6);
      g.fillStyle = 'rgb(' + fg + ')'; g.font = Math.round(h * 0.68) + 'px "PingFang SC","Microsoft YaHei",sans-serif';
      g.textBaseline = 'middle'; g.fillText(word, x, y + h / 2 + 1);
    }
    return c.toDataURL('image/png');
  }, [boxes, SRC, word, fg]);
  fs.writeFileSync(out, Buffer.from(data.split(',')[1], 'base64')); await b.close();
  console.log('已写出', out, '— 再跑一次 ocr_find 确认原名字已经找不到');
})();
