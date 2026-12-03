// Radio stack page. It changes the radios it tests, so run it against the plugin's test server (stub X-Plane), not a real flight:
//   GTN_TEST_SERVER=1 node automation/test_avionics.cjs   (see plugin/README.md)
const assert = require('node:assert/strict');
const {chromium} = require('playwright-core');
(async () => {
  const browser = await chromium.launch(process.env.CHROME_PATH ? {executablePath:process.env.CHROME_PATH} : {channel:'chrome'});
  const state = async () => (await fetch('http://localhost:8750/avionics-state')).json();
  const until = async (test, what) => {
    for (let i = 0; i < 40; i++) { if (test(await state())) return; await new Promise(r => setTimeout(r, 100)); }
    assert.fail('Aircraft did not show: '+what);
  };
  try {
    assert(process.env.GTN_TEST_SERVER, 'This test changes the radios: start the plugin test server and set GTN_TEST_SERVER=1.');
    const page = await browser.newPage({viewport:{width:800,height:1280},hasTouch:true});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto('http://localhost:8750/avionics');
    await page.waitForFunction(() => document.querySelector('output').hidden);
    assert.match(await page.locator('#connection').innerText(), /Controls enabled · X-Plane/);
    // Every radio fits a tablet in both orientations, with no scrolling.
    for (const size of [{width:800,height:1280},{width:1280,height:800},{width:412,height:915}]) {
      await page.setViewportSize(size);
      const fits = await page.evaluate(() => document.documentElement.scrollHeight <= innerHeight && document.documentElement.scrollWidth <= innerWidth &&
        [...document.querySelectorAll('.unit')].every(u => { const r = u.getBoundingClientRect(); return r.bottom <= innerHeight && r.right <= innerWidth && u.scrollHeight <= u.clientHeight+1; }));
      assert(fits, 'Radio stack overflows at '+size.width+'x'+size.height);
      // DME above the transponder; every COM and NAV knob sits right of its swap key.
      const order = await page.evaluate(() => {
        const box = id => document.getElementById(id).getBoundingClientRect();
        const knobsRight = [...document.querySelectorAll('.comnav .controls')].every(c =>
          c.querySelector('.knob').getBoundingClientRect().left > c.querySelector('.flip').getBoundingClientRect().right);
        return {dmeFirst: box('dme').bottom <= box('xpdr').top, knobsRight};
      });
      assert.deepEqual(order, {dmeFirst:true, knobsRight:true}, 'Radio order at '+size.width+'x'+size.height);
    }
    await page.setViewportSize({width:800,height:1280});
    const s0 = await state();
    // COM 1: center right raises the standby by 25 kHz, ring left lowers it by 1 MHz, then swap.
    await page.getByRole('button', {name:'COM 1 up kHz'}).dispatchEvent('pointerdown');
    await page.getByRole('button', {name:'COM 1 up kHz'}).dispatchEvent('pointerup');
    await until(s => s.com1Standby === s0.com1Standby+25, 'COM 1 standby +25 kHz');
    await page.getByRole('button', {name:'COM 1 down MHz'}).dispatchEvent('pointerdown');
    await page.getByRole('button', {name:'COM 1 down MHz'}).dispatchEvent('pointerup');
    await until(s => s.com1Standby === s0.com1Standby+25-1000, 'COM 1 standby -1 MHz');
    await page.getByRole('button', {name:'Swap COM 1 active and standby'}).click();
    await until(s => s.com1Active === s0.com1Standby-975 && s.com1Standby === s0.com1Active, 'COM 1 swap');
    // NAV 2 typed on the keypad.
    await page.locator('[data-k="nav2Standby"]').click();
    for (const d of '10850') await page.locator('#padKeys button', {hasText:new RegExp('^'+d+'$')}).click();
    await page.locator('#padSet').click();
    await until(s => s.nav2Standby === 108500, 'NAV 2 standby 108.50');
    // Audio panel.
    await page.getByRole('button', {name:'Transmit on COM 2'}).click();
    await until(s => s.mic === 7, 'COM 2 mic');
    await page.getByRole('button', {name:'Listen to NAV 1'}).click();
    await until(s => s.listen_nav1 === 1, 'NAV 1 audio');
    await page.getByRole('button', {name:'Transmit on COM 1'}).click();
    await page.getByRole('button', {name:'Listen to NAV 1'}).click();
    // Transponder code, mode and ident.
    for (const d of '4521') await page.getByRole('button', {name:'Digit '+d}).click();
    await until(s => s.xpdrCode === 4521, 'squawk 4521');
    await page.getByRole('button', {name:'Transponder SBY'}).click();
    await until(s => s.xpdrMode === 1, 'transponder standby');
    // The active mode key lights its green lamp; the others stay dark.
    await page.waitForFunction(() => document.querySelector('[aria-label="Transponder SBY"] .led') &&
      getComputedStyle(document.querySelector('[aria-label="Transponder SBY"] .led')).backgroundColor === 'rgb(109, 255, 138)' &&
      getComputedStyle(document.querySelector('[aria-label="Transponder ALT"] .led')).backgroundColor !== 'rgb(109, 255, 138)');
    await page.getByRole('button', {name:'Set VFR code 1200'}).click();
    await page.getByRole('button', {name:'Transponder ALT'}).click();
    await page.getByRole('button', {name:'Ident'}).click();
    await until(s => s.xpdrIdent === 1 && s.xpdrMode === 3 && s.xpdrCode === 1200, 'ident in ALT on 1200');
    // ADF: tune the standby, swap, BFO.
    const a0 = await state();
    await page.getByRole('button', {name:'ADF up 10 kHz'}).dispatchEvent('pointerdown');
    await page.getByRole('button', {name:'ADF up 10 kHz'}).dispatchEvent('pointerup');
    await until(s => s.adfStandby === a0.adfStandby+10, 'ADF standby +10');
    await page.getByRole('button', {name:'Swap ADF active and standby'}).click();
    await until(s => s.adfActive === a0.adfStandby+10, 'ADF swap');
    await page.getByRole('button', {name:'Beat frequency oscillator'}).click();
    await until(s => s.adfMode === 3, 'ADF BFO');
    await page.getByRole('button', {name:'Beat frequency oscillator'}).click();
    // DME shows the selected NAV receiver.
    await page.getByRole('button', {name:'DME from NAV 1'}).click();
    await page.getByRole('button', {name:'Show distance, ground speed and time'}).click();
    assert.match(await page.locator('[data-d="nm"]').innerText(), /^\d+\.\d$/);
    // DME and ADF selector keys light their green lamp only for the active choice.
    const lit = await page.evaluate(() => Object.fromEntries(['DME from NAV 1','DME from NAV 2','Show distance and frequency',
      'Show distance, ground speed and time','ADF power','Beat frequency oscillator'].map(name =>
      [name, getComputedStyle(document.querySelector(`[aria-label="${name}"] .led`)).backgroundColor === 'rgb(109, 255, 138)'])));
    assert.deepEqual(lit, {'DME from NAV 1':true,'DME from NAV 2':false,'Show distance and frequency':false,
      'Show distance, ground speed and time':true,'ADF power':true,'Beat frequency oscillator':false});
    // Swap COM 1 back.
    await page.getByRole('button', {name:'Swap COM 1 active and standby'}).click();
    assert.deepEqual(errors, []);
    console.log('avionics: ok');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
