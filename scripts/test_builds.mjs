#!/usr/bin/env node
// Browser test for the academic template's step and motion system (builds.js). Builds a fixture deck from
// skills/resolve-show-me-tools/assets/template-academic and drives it in headless Chrome.
// usage: node scripts/test_builds.mjs [--pw <dir with node_modules>]   prints PASS/FAIL lines, exit 1 on any failure.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const tools = path.join(root, 'skills/resolve-show-me-tools');
const args = process.argv.slice(2), pwi = args.indexOf('--pw');
let pw;
for (const c of [pwi >= 0 && args[pwi + 1], process.env.SHOWME_PLAYWRIGHT, path.join(tools, 'scripts')].filter(Boolean)) {
  try { pw = createRequire(path.join(path.resolve(c), 'x.js'))('playwright-core'); break; } catch (e) { /* next */ }
}
if (!pw) { console.log('SKIP playwright-core not found'); process.exit(0); }

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'builds-'));
const tpl = path.join(tools, 'assets/template-academic');
fs.mkdirSync(path.join(dir, 'engine'));
for (const f of ['show-me.js', 'show-me.css']) fs.copyFileSync(path.join(tools, 'assets/engine', f), path.join(dir, 'engine', f));
for (const f of ['deck.css', 'builds.css', 'builds.js']) fs.copyFileSync(path.join(tpl, f), path.join(dir, f));
const SLIDES = `
<section class="slide" data-sky="#ffffff" data-tone="light" data-title="단계">
  <h2 class="t">단계</h2>
  <p data-step="1" data-past="dim" id="p1"><span class="f" id="f1">하나</span></p>
  <p data-step="2" id="p2">둘</p>
  <svg class="diagram" viewBox="0 0 400 300" width="400" height="300">
    <rect id="box" x="300" y="200" width="60" height="60"/>
    <g data-step="1" id="g1"><line id="fall" x1="20" y1="10" x2="20" y2="200" data-motion="fall"/><path d="M 50 150 A 50 50 0 0 1 100 100" data-motion="sweep"/></g>
    <g data-step="2" id="g2">
      <circle id="key" cx="40" cy="240" r="12" class="dot" data-motion="move" data-to="#box" data-at="3"/>
      <g data-motion="radiate"><line x1="200" y1="20" x2="150" y2="120"/><line x1="200" y1="20" x2="250" y2="120"/></g>
      <path data-motion="orbit" data-cx="200" data-cy="150" data-turn="90" d="M 200 90 A 60 60 0 0 1 210 91"/>
      <g data-motion="ticks" id="tk"></g>
      <rect data-motion="grow" x="100" y="250" width="80" height="20" class="fill"/>
    </g>
    <line data-step="2" data-motion="bogus" x1="0" y1="0" x2="10" y2="10"/>
  </svg>
  <aside class="notes"><span data-note="1">노트1</span><span data-note="2">노트2</span></aside>
</section>
<section class="slide" data-sky="#ffffff" data-tone="light" data-title="끝"><h2 class="t">끝</h2></section>
`;
let html = fs.readFileSync(path.join(tpl, 'index.html'), 'utf8');
html = html.slice(0, html.indexOf('<section')) + SLIDES + html.slice(html.indexOf('<script type="application/json" id="showme-config">'));
html = html.split('\n').filter(l => !l.includes('src="vendor/')).join('\n').replace('<script src="scenes.js"></script>', '<script>ShowMeBuilds.define("ticks",{init(g){for(let i=0;i<5;i++){const l=document.createElementNS("http://www.w3.org/2000/svg","line");l.setAttribute("x1",i*10);l.setAttribute("y1",0);l.setAttribute("x2",i*10);l.setAttribute("y2",8);g.appendChild(l);}},play(g,t){window.__ticksPlayed=(window.__ticksPlayed||0)+1;[...g.children].forEach((l,i)=>t.animate(l,{opacity:[0,1]},{delay:t.delay+i*20}));}});</script>');
fs.writeFileSync(path.join(dir, 'index.html'), html);

const fails = [];
const check = (name, ok, detail = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + name + (ok || !detail ? '' : ' — ' + JSON.stringify(detail))); if (!ok) fails.push(name); };
const browser = await pw.chromium.launch({ channel: 'chrome', headless: true });
for (const reduced of [false, true]) {
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, reducedMotion: reduced ? 'reduce' : 'no-preference' });
  const page = await ctx.newPage(), errs = [], warns = [];
  page.on('pageerror', e => errs.push(e.message));
  page.on('console', m => { if (m.type() === 'warning') warns.push(m.text()); });
  await page.goto(pathToFileURL(path.join(dir, 'index.html')).href + '#1');
  await page.waitForTimeout(400);
  const st = () => page.evaluate(() => {
    const s = document.querySelector('.slide.active'), op = id => +getComputedStyle(document.getElementById(id)).opacity;
    return { idx: typeof ShowMe.current === 'function' ? ShowMe.current() : ShowMe.current, now: s.dataset.now, steps: s.dataset.steps, p1: op('p1'), p2: op('p2'), f1: getComputedStyle(document.getElementById('f1')).color,
      anims: document.getAnimations().filter(a => a.playState === 'running' && !(a instanceof CSSTransition)).length, fx: document.querySelectorAll('.fx').length,
      transitions: document.getAnimations().filter(a => a instanceof CSSTransition && a.effect.target.closest('[data-step], [data-at]')).length,
      key: document.getElementById('key').style.transform, keyPose: getComputedStyle(document.getElementById('key')).transform,
      note2: document.querySelector('[data-note="2"]').classList.contains('now') };
  });
  const tag = reduced ? 'reduced: ' : '';
  if (!reduced) {
    let a = await st();
    check('fixture has 3 steps (data-step 1,2 + data-at 3) and starts at 0', a.steps === '3' && a.now === '0' && a.p1 === 0, a);
    const tk = await page.evaluate(() => [document.querySelectorAll('#tk line').length, document.querySelectorAll('#tk line.draw').length]);
    check('custom motion init ran before prepare (ticks exist, marked drawable)', tk[0] === 5 && tk[1] === 5, tk);
    check('unknown data-motion warns', warns.some(w => w.includes('bogus')), warns);
    await page.keyboard.press('ArrowRight'); await page.waitForTimeout(60);
    a = await st();
    check('→ step 1: shown, focus red, motions running, fall makes fx', a.now === '1' && a.f1 === 'rgb(210, 34, 47)' && a.anims > 0 && a.transitions > 0 && a.fx === 2, a);
    await page.waitForTimeout(1800);
    a = await st();
    check('fall fx removed after finishing', a.fx === 0 && a.anims === 0, a);
    await page.mouse.click(800, 450); await page.waitForTimeout(500);
    a = await st();
    check('click → step 2: past step dims, red leaves it, note 2 current, custom play ran', a.now === '2' && Math.abs(a.p1 - 0.32) < 0.01 && a.f1 !== 'rgb(210, 34, 47)' && a.note2 && (await page.evaluate(() => window.__ticksPlayed)) === 1, a);
    await page.waitForTimeout(1500);
    await page.keyboard.press('ArrowRight'); await page.waitForTimeout(1300);
    const near = await page.evaluate(() => { const k = document.getElementById('key').getBoundingClientRect(), b = document.getElementById('box').getBoundingClientRect(); return Math.hypot(k.x + k.width / 2 - b.x - b.width / 2, k.y + k.height / 2 - b.y - b.height / 2); });
    a = await st();
    check('→ step 3 (data-at): move lands on its data-to target', a.now === '3' && near < 2, { a, near });
    await page.keyboard.press('ArrowLeft'); await page.waitForTimeout(100);
    a = await st();
    check('← back one step: move undone, nothing animates', a.now === '2' && a.key === '' && a.anims === 0, a);
    await page.evaluate(() => ShowMe.revealAll());
    a = await st();
    check('revealAll with just the move left skips its animation', a.now === '3' && a.key !== '' && a.anims === 0, a);
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('ArrowRight');
    a = await st();
    check('→ replays the move after stepping back', a.now === '3' && a.anims > 0, a);
    await page.keyboard.press('ArrowLeft');
    a = await st();
    check('← during move restores the original position immediately', a.now === '2' && a.keyPose === 'none' && a.anims === 0, a);
    await page.keyboard.press('ArrowRight');
    await page.keyboard.press('ArrowRight'); await page.waitForTimeout(200);
    a = await st();
    check('after the last step → goes to the next slide', a.idx === 2, a);
    await page.keyboard.press('ArrowLeft'); await page.waitForTimeout(150);
    a = await st();
    check('back into the slide shows every step at once, with no motion', a.idx === 1 && a.now === '3' && a.p2 === 1 && a.anims === 0 && a.key !== '', a);
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('ArrowLeft');
    a = await st();
    check('← restores text and focus without a transition', a.now === '1' && a.p1 === 1 && a.p2 === 0 && a.transitions === 0, a);
    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('ArrowRight');
    a = await st();
    check('→ restarts the fall', a.now === '1' && a.fx === 2, a);
    await page.keyboard.press('End');
    a = await st();
    check('leaving during fall clears effects and cancels motion', a.idx === 2 && a.fx === 0 && a.anims === 0 && a.transitions === 0, a);
    await page.keyboard.press('Home');
    a = await st();
    check('entering forwards hides steps immediately', a.now === '0' && a.p1 === 0 && a.transitions === 0, a);
    await page.keyboard.press('ArrowRight');
    a = await st();
    check('→ starts text and fall motion before revealAll', a.transitions > 0 && a.fx === 2, a);
    await page.evaluate(() => ShowMe.revealAll());
    a = await st();
    check('revealAll (print/shoot) shows the final state with no motion', a.now === '3' && Math.abs(a.p1 - 0.32) < 0.01 && a.p2 === 1 && a.anims === 0 && a.transitions === 0 && a.fx === 0, a);
  } else {
    await page.keyboard.press('ArrowRight'); await page.waitForTimeout(30);
    let a = await st();
    check(tag + 'step advances with no WAAPI motion and no fx', a.now === '1' && a.p1 === 1 && a.fx === 0 && (await page.evaluate(() => document.getAnimations().filter(x => !(x instanceof CSSTransition)).length)) === 0, a);
    await page.keyboard.press('ArrowRight'); await page.keyboard.press('ArrowRight'); await page.waitForTimeout(50);
    a = await st();
    check(tag + 'move jumps straight to its target', a.now === '3' && a.key.startsWith('translate'), a);
  }
  check(tag + 'no page errors', errs.length === 0, errs);
  await ctx.close();
}
await browser.close();
fs.rmSync(dir, { recursive: true, force: true });
console.log(fails.length ? 'FAILED: ' + fails.join(', ') : 'all passed');
process.exit(fails.length ? 1 : 0);
