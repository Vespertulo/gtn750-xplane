// Live test: this loads and activates the requested procedure on the simulator GPS.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright-core');

async function main() {
  const [airport, approach, transition] = process.argv.slice(2);
  assert(/^[A-Z0-9]{2,7}$/.test(airport) && approach && transition,
    'Usage: node test_approach_touch.cjs MMTO "ILS 15-Z" Vectors');
  const host = 'http://127.0.0.1:8750';
  const key = fs.readFileSync(path.join(__dirname, '..', '.panel-key'), 'utf8').trim();
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage({hasTouch:true, viewport:{width:1024,height:768}});
    const tap = name => page.getByRole('button', {name,exact:true}).tap();
    await page.goto(host+'/#key='+key);
    await tap('PROC');
    await tap('Approach');
    await page.getByRole('button',{name:/^Airport · /}).tap();
    await page.getByRole('textbox',{name:'Airport identifier or name'}).fill(airport);
    await page.getByRole('button',{name:new RegExp('^'+airport+' ·')}).tap();
    await tap('Select Approach');
    await tap(approach);
    if (transition !== 'Vectors') {
      const selector = page.getByRole('button',{name:/^(Vectors|Select Transition)$/});
      await selector.tap();
      await tap(transition);
    }
    const change=page.getByRole('button',{name:'Set Destination to '+airport,exact:true});
    if(await change.count()){
      assert(process.argv.includes('--replace-destination'),'Changing the existing destination requires --replace-destination');
      await change.tap();await change.waitFor({state:'detached'});
    }
    const response = page.waitForResponse(r =>
      r.url()===host+'/control' && r.request().postDataJSON()?.action==='activate-approach');
    await tap('Load Approach & Activate');
    assert.equal((await response).status(),204);
    await page.getByRole('heading',{name:'Active Flight Plan',exact:true}).waitFor();
    const plan = await page.locator('article').innerText();
    assert(plan.includes(airport+' · '+approach));
    const state = await (await page.request.get(host+'/cockpit')).json();
    assert.equal(state.airport,airport);
    assert.equal(state.transition,transition);
    const db = await (await page.request.get(host+'/procedure',{
      params:{airport,approach:state.procedure}
    })).json();
    const target = transition==='Vectors'?db.faf:db.transitions[transition][0].fix;
    await page.waitForFunction(fix=>aircraft?.gpsFix===fix,target);
    console.log(plan);
    console.log('GPS confirmed',airport,state.procedure,transition,target);
  } finally {
    await browser.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
