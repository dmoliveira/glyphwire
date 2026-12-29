// Offline browser check for the single-file research report.
const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

module.exports = async function checkSite(browser) {
  const page = await browser.newPage({viewport:{width:1440,height:990}, acceptDownloads:true});
  const errors=[];
  page.on("pageerror",e=>errors.push(String(e)));
  await page.route(/^https?:/,r=>{errors.push(r.request().url());return r.abort()});
  page.setDefaultTimeout(10000);
  await page.goto(pathToFileURL(path.resolve("docs/index.html")).href);
  const shot=async name=>{
    if(process.env.GLYPHWIRE_QA) await page.screenshot({path:".local/site-"+name+".png"});
  };
  const frame=async id=>{
    await page.evaluate(s=>document.querySelector(s).scrollIntoView(),id);
  };
  const read=selector=>page.locator(selector).innerText();
  const click=selector=>page.locator(selector).click();
  const choose=(id,value)=>page.locator("#"+id).selectOption(value);
  const count=selector=>page.locator(selector).count();
  const download=async selector=>{
    const [file]=await Promise.all([page.waitForEvent("download"),click(selector)]);
    const stream=await file.createReadStream();
    const data=[];
    for await(const chunk of stream)data.push(chunk);
    await file.delete();
    return Buffer.concat(data).toString();
  };
  assert.deepEqual(errors,[]);
  assert.equal(await read("#heroRate"),"38.2%");
  assert.equal(await count("#historyRows button"),13);
  assert.ok((await read("#inventory")).includes("3,684"));
  await shot("overview");
  await frame("#findings");await shot("findings");
  await page.emulateMedia({media:"print"});
  assert.equal(await count("#briefRows tr"),13);
  assert.equal(await count("#briefRows .clear"),2);
  assert.equal(await count(".sheet"),2);
  if(process.env.GLYPHWIRE_QA){
    require("node:fs").mkdirSync("output/pdf",{recursive:true});
    await page.pdf({path:"output/pdf/glyphwire-brief.pdf",printBackground:true,preferCSSPageSize:true,tagged:true});
  }
  const overflows=await page.locator(".sheet").evaluateAll(nodes=>nodes.map(el=>el.scrollHeight-el.clientHeight));
  assert.ok(overflows.every(x=>x<=1),"Print overflow "+overflows);
  await page.emulateMedia({media:"screen"});
  await frame("#journey");await shot("progress");
  await frame("#evidence");await shot("evidence");
  await click(".diagnostics summary");
  assert.equal(await count("#checks li"),6);
  assert.ok(await count("#checks .fail")>=3);
  await frame(".diagnostics");await shot("diagnostics");
  await click(".diagnostics summary");
  await frame("#vocabulary");await shot("words");
  await frame("#lessons");await shot("instructions");
  await click("summary:has-text('What does preprocessing cost?')");
  assert.equal(await count("#prepRows tr"),3);
  await frame("#methods");await shot("methods");
  await click('[data-key="selection"]');
  assert.equal(await read("#heroRate"),"6.9%");
  await click('[data-key="holdout"]');
  assert.equal(await read("#heroMetric"),"more tokens");
  await click("#heroExplore");
  assert.equal(await count("#pairMap .lost"),8);
  assert.equal(await count("#pairMap .won"),8);
  assert.equal(await count("#pairMap .both"),48);
  assert.equal(await count("#pairMap .miss"),16);
  await choose("outcomeFilter","lost");
  assert.equal(await count("#pairMap button"),8);
  const lost=await download("#exportPairs");
  assert.equal(lost.trim().split("\n").length,17);
  await page.locator("#pairMap button").first().click();
  await page.keyboard.press("ArrowRight");
  assert.match(await read("#pairTitle"),/2 of 8/i);
  await click('[data-scope="same"]');
  assert.equal(await count("#pairMap button"),48);
  const pairs=await download("#exportPairs");
  assert.equal(pairs.trim().split("\n").length,97);
  await click('[data-open="confirmation"]');
  assert.equal(await page.inputValue("#family"),"edit");
  await choose("family","unsupported");
  await click('[data-scope="same"]');
  assert.equal(await count("#pairMap button"),0);
  assert.ok(await page.isDisabled("#exportPairs"));
  await click('[data-open="selection"]');
  assert.equal(await page.inputValue("#control"),"english");
  assert.equal(await count("#pairMap button"),96);
  await click('[data-instruction="guided"]');
  assert.equal(await count("#instructionRows tr"),3);
  assert.match(await read("#echoText"),/96 of 96/);
  await click('[data-instruction="instructions"]');
  assert.equal(await count("#instructionRows tr"),2);
  assert.match(await read("#echoText"),/94 of 96/);
  await choose("operation","read");
  assert.equal(await count("#keypad .single"),23);
  await page.locator("#keypad button").first().click();
  assert.equal(await count("#codeCost .bright"),3);
  for(const metric of ["tokens","passes","time"]){
    await click('[data-metric="'+metric+'"]');
    assert.equal(await count("#historyRows button"),13);
  }
  await click('[data-run="records"]');
  await click("#storyLink");
  assert.equal(await page.inputValue("#study"),"records");
  assert.match(await read("#whatChanged"),/JSON rows/);
  assert.equal(await count("#checks .fail"),0);
  await click("#nextRun");
  assert.match(await read("#storyTitle"),/Menu without grammar/);
  const matrix=await page.evaluate(()=>{
    const values=id=>Array.from(document.getElementById(id).options,x=>x.value);
    const set=(id,k)=>{let e=document.getElementById(id);e.value=k;e.dispatchEvent(new Event("change"))};
    const data=JSON.parse(document.getElementById("archive").textContent);
    let comparisons=0;
    for(const r of data.runs) {
      set("study",r.id);
      for(const g of values("family")){
        set("family",g);
        for(const b of values("control")){
          set("control",b);
          for(const scope of ["all","same"]){
            document.querySelector('[data-scope="'+scope+'"]').click();
            const expected=r.summary[g][b][scope].base.n;
            const actual=document.querySelectorAll("#pairMap button").length;
            if(expected!==actual)throw Error(r.id+"/"+g+"/"+b+"/"+scope+" "+actual+"/"+expected);
            if(/undefined|NaN/.test(document.getElementById("evidence").textContent))throw Error("missing data");
          }
          comparisons++;
        }
      }
    }
    return comparisons;
  });
  const csv=await download("#csv");
  assert.equal(csv.trim().split("\n").length,3685);
  const summary=JSON.parse(await download("#exportSummary"));
  assert.equal(summary.runs.length,13);
  assert.equal(summary.totals.turns,4942);
  await choose("study","holdout");await click('[data-key="records"]');
  for (const width of [1280,1024,912,820,720,640,390,320]){
    await page.setViewportSize({width,height:860});
    await page.evaluate(()=>scrollTo(0,0));
    const offset=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
    assert.ok(offset<=0,width+" exceeded viewport by "+offset);
    if(width===390 || width===820)await shot("overview-"+width);
    if(width===390){await frame("#journey");await shot("timeline-phone");await frame("#evidence");await shot("pairs-phone")}
  }
  assert.deepEqual(errors,[]);
  console.log("Report passed",matrix,"comparisons in both scopes, 13 runs, 3 exports, 8 widths, no external requests");
  await page.close();
};
