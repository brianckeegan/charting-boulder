// Static draft images of the two network pages, for the notebook and for review.
// The pages are interactive; GitHub's notebook view cannot run them, so money.ipynb shows these
// snapshots and points to embed/*.html. Run from the folder after the embed builders:
//   node pipeline/embed_snapshot.js
// Uses the Playwright and Chromium already installed on the machine.
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const browser = await chromium.launch();
  const shots = [
    // The 2026 donor map, colored by endorsing groups (the default view).
    { page: 'embed/network-2026.html', out: 'output/fig5-donor-network-2026.png', setup: async () => {} },
    // The 2015-2026 campaign map at the 10-shared-donor threshold.
    { page: 'embed/campaign-network-2015-2026.html', out: 'output/fig6-campaign-network.png',
      setup: async (p) => { await p.selectOption('#thr', '10'); } },
  ];
  for (const s of shots) {
    const p = await browser.newPage({ viewport: { width: 760, height: 1050 }, deviceScaleFactor: 2 });
    const errors = [];
    p.on('pageerror', (e) => errors.push(String(e)));
    await p.goto('file://' + path.resolve(s.page));
    await p.waitForTimeout(300);
    await s.setup(p);
    await p.waitForTimeout(300);
    await p.screenshot({ path: s.out, fullPage: false });
    console.log(s.out, errors.length ? errors : 'no page errors');
    await p.close();
  }
  await browser.close();
})();
