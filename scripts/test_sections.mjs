// Generated academic starter, including a longer outline and print layout.
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const { chromium } = createRequire(import.meta.url)(process.argv[2]);
const browser = await chromium.launch({channel:'chrome', headless:true});
try {
  const page = await browser.newPage({offline:true, viewport:{width:1920, height:1080}});
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  const file = process.argv[3];
  const html = readFileSync(file, 'utf8');
  for (const count of [2, 1, 7]) {
    let source = html;
    if (count !== 2) {
      const config = JSON.parse(html.match(/id="showme-config">([^<]+)/)[1]);
      const pair = html.slice(html.indexOf('<section class="slide entry'), html.indexOf('</section>',html.indexOf('class="slide"'))+10);
      config.sections = {};
      let body = '';
      for (let i = 0; i < count; i++) {
        config.sections['unit'+i] = {name:'여러 줄로 표시되는 긴 단원 이름과 측정 기준 '+i};
        body += pair.replaceAll('data-sec="distance"', 'data-sec="unit'+i+'"');
      }
      source = html.slice(0,html.indexOf('<section class="slide entry')) + body +
        html.slice(html.indexOf('<script type="application/json"')).replace(/>[^<]+<\/script>/,'>'+JSON.stringify(config)+'</script>');
    }
    const url = pathToFileURL(file).href;
    await page.route(url, route => route.fulfill({body:source, contentType:'text/html; charset=utf-8'}));
    await page.goto(url);
    await page.evaluate(() => document.fonts.ready);
    assert.equal(await page.locator('.agenda li').count(),count);
    assert.equal(await page.locator('.entry').count(),count);
    assert.equal(await page.locator('.slide > header').count(),count);
    assert.equal(await page.locator('.page-number').count(),2*count+1);
    assert.ok(await page.evaluate(() => [...document.querySelectorAll('.entry')].every((entry,i) => {
      const active = entry.querySelector('[aria-current]');
      const list = entry.querySelector('ol');
      const normal = getComputedStyle(list);
      const css = getComputedStyle(active);
      const ratio = parseFloat(css.fontSize) / parseFloat(normal.fontSize);
      const number = parseFloat(getComputedStyle(active,'::before').fontSize);
      return active === list.children[i] && css.color === 'rgb(0, 0, 0)' && css.fontWeight === '760'
        && Math.abs(ratio-1.1125)<0.001 && Math.abs(number/parseFloat(normal.fontSize)-0.89)<0.001
        && list.scrollWidth <= list.clientWidth && list.offsetHeight<=904
        && entry.querySelectorAll('h1').length===1 && entry.querySelectorAll('svg').length===1;
    })));
    const pdf = await page.pdf({preferCSSPageSize:true, printBackground:true});
    assert.equal(pdf.toString('latin1').match(/\/Type \/Page\b/g)?.length,2*count+2);
    await page.unroute(url);
  }
  assert.deepEqual(errors,[]);
} finally { await browser.close(); }
