// Safe-zone check: seeks the timeline every 0.1 s and reports any visible graphic outside the user's zone.
// Usage: node safecheck.js hyperframes/index.html
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await pg.goto('file://' + path.resolve(process.argv[2]));
  await pg.evaluate(() => document.fonts.ready);
  await pg.waitForTimeout(500);
  const bad = await pg.evaluate(() => {
    const tl = window.__timelines.main, out = [];
    const Z = { l: 87, r: 993, t: 227, b: 1621, boxl: 890, boxt: 1022 };
    const sel = '#wm span, .nm span, .big, .pill, .tilt, .stk, .pz, .cert, .ck, .ln, .ci, .uline, .pin, .cw, .snow';
    for (let t = 0; t <= tl.duration(); t += 0.1) {
      tl.seek(t, false);
      document.querySelectorAll(sel).forEach(el => {
        let o = 1, n = el;
        while (n && n !== document.body) { const cs = getComputedStyle(n); o *= +cs.opacity; if (cs.display === 'none') o = 0; n = n.parentElement; }
        if (o < 0.05) return;
        if (el.classList.contains('cw') && el.textContent.trim() === '') return;
        let r = el.getBoundingClientRect();
        // a parent mask clips the rising text: intersect with it
        const m = el.closest('.mask');
        if (m) { const mr = m.getBoundingClientRect(); r = { left: Math.max(r.left, mr.left), right: Math.min(r.right, mr.right), top: Math.max(r.top, mr.top), bottom: Math.min(r.bottom, mr.bottom) }; if (r.bottom <= r.top) return; }
        const why = [];
        if (r.left < Z.l) why.push('left ' + r.left.toFixed(0));
        if (r.right > Z.r) why.push('right ' + r.right.toFixed(0));
        if (r.top < Z.t) why.push('top ' + r.top.toFixed(0));
        if (r.bottom > Z.b) why.push('bottom ' + r.bottom.toFixed(0));
        if (r.right > Z.boxl && r.bottom > Z.boxt) why.push('right box ' + r.right.toFixed(0) + ',' + r.bottom.toFixed(0));
        if (why.length) out.push(t.toFixed(1) + ' ' + (el.className || el.id) + ' "' + el.textContent.trim().slice(0, 20) + '" ' + why.join(' '));
      });
    }
    return out;
  });
  const uniq = [...new Set(bad.map(s => s.split(' ').slice(1).join(' ')))];
  console.log(bad.length ? 'OUTSIDE SAFE ZONE:\n' + uniq.slice(0, 40).join('\n') : 'SAFE ZONE OK');
  await b.close();
})();
