// Run via test_tools.py. Exercise the exported file offline with the real engine and a neutral fixture.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createRequire} from 'node:module';
import {spawnSync} from 'node:child_process';
import {fileURLToPath, pathToFileURL} from 'node:url';

const [python, playwright] = process.argv.slice(2);
const {chromium} = createRequire(import.meta.url)(playwright);
const repo = fileURLToPath(new URL('../', import.meta.url));
const tools = path.join(repo, 'skills/resolve-show-me-tools');
const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'showme-map-'));
const file = name => path.join(folder, name);
const read = name => fs.readFileSync(path.join(tools, name), 'utf8');
const shots = file('shots');
fs.mkdirSync(shots);
const save = (name, data) => fs.writeFileSync(file(name), JSON.stringify(data));
const report = data => save('shots/shoot.json', {count:3, slides, config, errors:[], ...data});
const build = (out, options) => {
  const args = [path.join(tools,'scripts/canvas_map.py'), file('plain.html'), '--shots', shots, '-o', file(out)];
  if (options) {
    save('config.json', options);
    args.push('--config', file('config.json'));
  }
  return spawnSync(python, ['-B', ...args], {encoding:'utf8'});
};

const slides = ['', 'a', 'b'].map((sec, i) => ({n:i+1, title:'Page '+(i+1), sec, frags: i===0?1:0}));
const config = {sections:{a:{name:'First'},b:{name:'Second'}}};
const source = `<!doctype html><head><style>${read('assets/engine/show-me.css')}</style></head><body>
${slides.map(s => `<section class="slide" data-sec="${s.sec}" data-title="${s.title}">${s.title}
 ${s.frags ? '<p data-frag>Step</p>' : ''}</section>`).join('')}
<script type="application/json" id="showme-config">${JSON.stringify(config)}</script>
<script>${read('assets/engine/show-me.js').replaceAll('</script', '<\\/script')}</script></body>`;

try {
  fs.writeFileSync(file('plain.html'), source);
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const page = await browser.newPage({offline:true, reducedMotion:'reduce'});
    const errors = [];
    page.on('pageerror', e=>errors.push(e.message));
    page.setDefaultTimeout(3000);
    const open = (name,hash='') => page.goto(pathToFileURL(file(name)).href+hash);
    const state = () => page.evaluate(() => [ShowMeCanvas.view,ShowMeCanvas.selected,ShowMe.current()]);
    const key = k => page.keyboard.press(k);
    await open('plain.html');
    await key('ArrowUp');
    await key('c');
    assert.equal(await page.evaluate(()=>typeof window.ShowMeCanvas),'undefined');
    assert.equal(await page.locator('#sm-canvas').count(),0);
    assert.equal(await page.evaluate(()=>ShowMe.current()),1);
    for (const s of slides) {
      await page.evaluate(n=>ShowMe.go(n), s.n);
      const name='s0'+s.n;
      if (s.frags) await page.screenshot({path:path.join(shots,name+'_a.png')});
      await page.evaluate(()=>ShowMe.revealAll());
      await page.screenshot({path:path.join(shots,name+'.png')});
    }
    report({errors});
    const manual = build('manual.html');
    assert.equal(manual.status,0,manual.stderr);
    assert.notEqual(build('plain.html').status,0);
    assert.equal(fs.readFileSync(file('plain.html'),'utf8'),source);
    assert.notEqual(build('bad.html',{groups:[{from:2,title:'Gap'}]}).status,0);
    assert.notEqual(build('bad.html',{before:{4:'map'}}).status,0);
    const routed=build('routed.html',{start:'map',before:{2:'part'},groups:[{from:1,title:'A'},{from:2,title:'B'}],
      labels:{2:'</script><script>throw Error()</script>'}});
    assert.equal(routed.status,0,routed.stderr);
    function rejectShot(bad, expected) {
      report(bad);
      const failure = build('stale.html');
      assert.notEqual(failure.status,0);
      assert.match(failure.stderr,expected);
      assert(!fs.existsSync(file('stale.html')));
    }
    rejectShot({slides:[...slides].reverse()}, /촬영 기록/);
    rejectShot({config:{...config, title:'Different deck'}}, /발표 설정/);
    for (const fault of [{brokenImg:['missing.png']}, {vids:[{src:'bad.mp4',ready:0,err:null}]}]) {
      rejectShot({slides:[{...slides[0],...fault}, ...slides.slice(1)]}, /이미지나 영상/);
    }
    save('report.json',{fails:['missing asset']});
    rejectShot({}, /report.json/);
    save('report.json',{fails:[]});
    fs.renameSync(path.join(shots,'s01_a.png'),file('first.png'));
    rejectShot({}, /s01_a.png/);
    await open('manual.html');
    assert.deepEqual(await state(),['slide',1,1]);
    await key('ArrowRight');
    await key('c');
    assert.equal(await page.locator('.cm-group').count(),2);
    assert.equal(await page.locator('.cm-preview').evaluateAll(els=>els.every(i=>i.naturalWidth>0)),true);
    await key('ArrowRight');
    assert.deepEqual(await state(),['map',3,1]);
    await key('ArrowRight');
    await key('ArrowUp');
    assert.deepEqual(await state(),['map',3,1]);
    await key('ArrowLeft');
    await key('ArrowDown');
    assert.deepEqual(await state(),['part',1,1]);
    await key('ArrowRight');
    await key('ArrowRight');
    assert.deepEqual(await state(),['part',2,1]);
    await key('ArrowUp');
    await key('ArrowRight');
    await key('ArrowLeft');
    await key('ArrowDown');
    assert.deepEqual(await state(),['part',2,1]);
    await key('ArrowLeft');
    await key('ArrowDown');
    assert.deepEqual(await state(),['slide',1,1]);
    await key('ArrowUp');
    assert.deepEqual(await state(),['part',1,1]);
    await key('ArrowUp');
    assert.deepEqual(await state(),['map',1,1]);
    await key('c');
    await key('ArrowDown');
    assert.deepEqual(await state(),['slide',1,1]);
    assert.equal(await page.locator('.slide.active .sm-shown').count(),1);
    await key('ArrowRight');
    assert.deepEqual(await state(),['slide',2,2]);
    await open('routed.html');
    assert.deepEqual(await state(),['map',1,1]);
    await key('ArrowDown');
    await key('ArrowDown');
    await key('ArrowRight');
    assert.deepEqual(await state(),['slide',1,1]);
    await key('ArrowRight');
    assert.deepEqual(await state(),['part',2,2]);
    await page.locator('.cm-thumb').nth(2).click();
    assert.deepEqual(await state(),['slide',3,3]);
    await key('g');
    await key('ArrowUp');
    await key('c');
    assert.equal(await page.locator('#ov.on').count(),1);
    assert.deepEqual(await state(),['slide',3,3]);
    await open('routed.html','#2');
    await page.reload();
    assert.deepEqual(await state(),['slide',2,2]);
    await page.emulateMedia({reducedMotion:'no-preference'});
    await key('ArrowUp');
    await key('ArrowUp');
    await key('ArrowDown');
    await key('ArrowDown');
    await key('ArrowRight');
    assert.deepEqual(await state(),['slide',3,3]);
    await key('Shift+c');
    await key('Escape');
    await page.waitForTimeout(720);
    assert.deepEqual(await state(),['map',3,3]);
    assert.deepEqual(errors,[]);
    await page.close();
    console.log('canvas passed');
  } finally { await browser.close(); }
} finally { fs.rmSync(folder,{recursive:true,force:true}); }
