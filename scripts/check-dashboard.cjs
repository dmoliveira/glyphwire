// Optional browser test. Use a local Playwright install, no network or account.
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");
(async () => {
  const browser = await chromium.launch({headless:true});
  try {
    await require("./check-install.cjs")(browser);
    await require("./check-native.cjs")(browser);
    await require("./check-summary.cjs")(browser);
    await require("./check-site.cjs")(browser);
    const page = await browser.newPage({viewport:{width:1340,height:960}});
    const errors = [];
    page.on("pageerror",error=>errors.push(String(error)));
    await page.route(/^https?:/,r=>{errors.push(r.request().url()); return r.abort()});
    await page.goto(pathToFileURL(path.resolve("results/index.html")).href);
    assert.ok((await page.locator("#gate").innerText()).length);
    const keys=page.locator("#keys button");
    assert.equal(await keys.count(),26);
    assert.equal(await page.locator("#keys button.single").count(),23);
    assert.match(await page.locator("#tokenReport").innerText(),/split/i);
    if(process.env.GLYPHWIRE_QA) await page.locator("#codes").screenshot({path:".local/vocabulary.png"});
    await keys.first().click();
    assert.equal(await page.locator("#tokenReport .positive").count(),3);
    for(const op of ["search","test","patch","finding","choose","read"]){
      await page.selectOption("#op",op);
      assert.equal(await keys.count(),26)
    }
    await page.evaluate(()=>scrollTo(0,0));
    const list = page.locator("details");
    assert.equal(await list.count(),80);
    await page.selectOption("#filter","loss");
    assert.equal(await list.count(),8);
    await list.first().locator("summary").click();
    assert.equal(await list.first().locator("pre").count(),2);
    if(process.env.GLYPHWIRE_QA) await page.screenshot({path:".local/desktop.png"});
    await page.click("#same");
    assert.equal(await list.count(),48);
    await page.click("#all");
    const getOptions = id => page.locator("#"+id+" option").evaluateAll(opts=>opts.map(o=>o.value));
    let total=0;
    for (const run of await getOptions("run")){
      await page.selectOption("#run",run);
      for(const family of await getOptions("family")){
        await page.selectOption("#family",family);
        for(const base of await getOptions("base")){
          await page.selectOption("#base",base);
          assert.ok(await list.count(),run+"/"+family+"/"+base);
          assert.equal(await page.locator("#numbers tr").count(),2);
          assert.equal(await page.locator("#chart .metric").count(),3);
          assert.ok(!(await page.locator("main").innerText()).match(/undefined|NaN/));
          total++;
        }
      }
    }
    await page.selectOption("#run","confirmation");
    await page.selectOption("#family","unsupported");
    await page.click("#same");
    assert.equal(await list.count(),0);
    await page.selectOption("#filter","both");
    assert.equal(await list.count(),18);
    await page.selectOption("#run","records");
    assert.equal(await page.locator("#legend").innerText(),"JSON rows");
    await page.selectOption("#run","holdout");
    for (const width of [820,390,320]) {
      await page.setViewportSize({width,height:848});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),width+" overflow");
      await page.evaluate(()=>scrollTo(0,0));
      if(process.env.GLYPHWIRE_QA && width===390) await page.screenshot({path:".local/mobile.png"});
    }
    assert.deepEqual(errors,[]);
    console.log(total,"comparisons, 26 handles and 6 operations, matched-success filter, 8 lost pairs, expanded rows, 3 narrow viewports, no external requests");
  } finally {
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1});
