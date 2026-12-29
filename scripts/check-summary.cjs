// Offline browser checks and print production for the three-page evidence summary.
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const {pathToFileURL} = require("node:url");

const fmt = n => Number(n).toLocaleString("en-US");
const json = file => JSON.parse(fs.readFileSync(file, "utf8"));
const changes = n => (n > 0 ? "−" : "+") + Math.abs(n).toFixed(1) + "%";

async function checkNumbers(page) {
  const readRows = selector => page.locator(selector + " tbody tr")
    .evaluateAll(rows => rows.map(row => Array.from(row.cells, e => e.textContent)));
  await page.locator("#tradeoffs summary").click();
  assert.deepEqual((await readRows("#flags")).map(r=>r[1]),["21","8","6","8"]);
  assert.match(await page.locator("#tradeoffs").innerText(),/Both totals fell in 28/);
  await page.locator("#tradeoffs summary").click();
  await page.locator("#language summary").click();
  const formats=await readRows("#words");
  assert.equal(formats.length,9);
  let index=0;
  for(const folder of ["selection","instructions"]){
    const run=json("results/"+folder+"/summary.json")["All tasks"].summary;
    for(const key of folder==="selection"?["english","json","brief","bare","wire"]:["brief","bare","wire","skill"]){
      const r=run[key];
      assert.deepEqual(formats[index++].slice(2),[r.ok+"/"+r.n,String(r.invalid),String(r.turns),fmt(r.tokens),r.elapsed_seconds.toFixed(2)+" s"]);
    }
  }
  await page.evaluate(()=>scrollTo(0,0));
  const files = [
    ["workflow", "brief"], ["logclient", "brief"], ["lookclient", "brief"], ["selection", "english"],
    ["records", "brief"], ["holdout", "brief"], ["coder-lookup", "brief"], ["coder-git", "brief"]
  ];
  const native = [
    ["native-cli", "raw-labels"], ["native-cli", "tsv-labels"], ["native-cli", "labels-code"],
    ["native-navigation", "index-installed"], ["native-navigation", "text-installed"],
    ["native-navigation", "literal-installed"],
    ...["raw", "minified", "json", "concise"].map(k => ["native-diagnostics", k+"-fields"])
  ];
  for (const [table, inputs] of [["#studies",files],["#native",native]]) {
    const cells = await readRows(table);
    assert.equal(cells.length,inputs.length);
    inputs.forEach(([folder,key],i)=>{
      const data=json("results/"+folder+"/summary.json");
      const c=(folder.startsWith("native-") ? data.comparisons.all : data["All tasks"].comparisons)[key];
      const {base:a,candidate:b}=c.all;
      const verdict={positive:"Passed",failed:"Failed",inconclusive:"Unclear"}[c.verdict];
      assert.deepEqual(cells[i].slice(1),[
        a.ok+" → "+b.ok+" / "+a.n,String(c.lost.length),String(c.extra_turns.length),
        changes(c.all.token_saving),changes(c.all.time_saving),verdict
      ],folder+" "+key);
    });
  }
  const detail=json("results/labellogs/summary.json")["All tasks"].summary;
  const comps=await readRows("#other");
  assert.equal(comps.length,Object.keys(detail).length);
  ["brief","engine","trim","rtk","lines","wire"].forEach((k,i)=>{
    const v=detail[k];
    assert.deepEqual(comps[i].slice(1),[v.ok+"/"+v.n,fmt(v.tokens),v.elapsed_seconds.toFixed(2)+" s"]);
  });
  const deliveries = json("results/client-delivery.json");
  const version = json("results/native-diagnostics/environment.json").adapter.split(" ")[1];
  const run=deliveries.find(d=>d.platform==="macOS arm64" && d.release===version && d.run===1);
  assert.ok(run,"missing client measurements for "+version);
  const receipts = await readRows("#receipts");
  const bars=await page.locator(".bar strong").allTextContents();
  assert.equal(receipts.length,7);
  ["codex","claude","dsh","gemini","opencode","copilot","copilot-only"].forEach((host,i)=>{
    const values=[];
    for(const rows of [12,128]){
      const r=run.observations.find(x=>x.host===host&&x.rows===rows&&x.mode==="filtered");
      const shared=r.first_request_probe+(r.auxiliary_probe||0);
      const a=shared+r.raw_followup_probe,b=shared+r.compact_followup_probe;
      if(rows===12)values.push(String(r.requests));
      values.push(fmt(a)+" → "+fmt(b),(100*(1-b/a)).toFixed(1)+"%");
    }
    assert.deepEqual(receipts[i].slice(1),values);
    assert.equal(bars[i],values.at(-1));
  });
  const workflow=json("results/workflow/summary.json")["All tasks"].comparisons.brief.all;
  assert.deepEqual(await page.locator(".hero strong").allTextContents(),
    [changes(workflow.token_saving),changes(workflow.time_saving),workflow.base.ok+"/"+workflow.base.n]);
  assert.deepEqual(await page.locator("nav a[download]").evaluateAll(
    links=>links.map(a=>a.getAttribute("href")).sort()),["benchmarks.csv","glyphwire-results.xlsx","glyphwire-summary.pdf"]);
  assert.equal(await page.locator("script").count(),0);
  assert.doesNotMatch(await page.locator("main").innerText(), /NaN|undefined|__\w+__|[+-]null/);
}

async function cover(page, dest) {
  await page.emulateMedia({media:"screen"});
  await page.setViewportSize({width:1200,height:630});
  await page.evaluate(()=>{
    const brand=document.querySelector(".brand");
    const hero=document.querySelector(".hero");
    const label=hero.querySelector(".label");
    const top=document.createElement("header");
    top.append(brand,label);
    hero.prepend(top);
    hero.querySelector("p").textContent="The model chose its own tool. We compared the original log with a reversible version on 48 test questions in both orders.";
    const note=document.createElement("div");
    note.className="tail";
    note.textContent="32 studies  /  10,876 attempts                    dmoliveira.github.io/glyphwire";
    hero.append(note);
    document.body.replaceChildren(hero);
  });
  await page.addStyleTag({content:`
  .hero{width:1200px;height:630px;border-radius:0;margin:0;padding:40px 62px;position:relative}
  .hero header{padding:0 0 18px;border-color:#45685e}
  .hero .brand{color:white;font-size:32px}.hero .brand svg{color:var(--glow)}
  .hero .label{font-size:17px}.hero h1{font-size:71px;line-height:1.0;margin:24px 0 13px}
  .hero p{font-size:23px;line-height:1.33;max-width:73ch;text-wrap:balance}
  .hero .triple{margin-top:26px;gap:35px}.hero .triple>div{padding-top:14px}
  .hero .triple strong{font-size:57px}.hero .triple b{font-size:24px}
  .hero .triple small{font-size:19px;margin-top:0}
  .tail{position:absolute;bottom:32px;color:#d3e3d7;font:18px/1.2 var(--mono);white-space:pre;letter-spacing:.03em}
  `});
  assert.ok(await page.evaluate(()=>document.querySelector(".tail").getBoundingClientRect().top >
      document.querySelector(".triple").getBoundingClientRect().bottom + 10), "social card overflow");
  if(process.env.GLYPHWIRE_QA) await page.screenshot({path:path.join(dest,"cover.png")});
}

async function inspect(browser, dest, check=true) {
  const page=await browser.newPage({viewport:{width:1344,height:920}});
  const errors=[];
  page.setDefaultTimeout(90000);
  page.on("pageerror",e=>errors.push(String(e)));
  page.on("console",m=>{if(m.type()==="error")errors.push(m.text())});
  await page.route(/^https?:/,r=>{errors.push(r.request().url());return r.abort()});
  await page.goto(pathToFileURL(path.resolve(dest,"index.html")).href);
  if(check) await checkNumbers(page);
  for(const width of [1440,1024,910,768,691,600,390,320]){
    await page.setViewportSize({width,height:880});
    const clips=await page.evaluate(()=>[...document.querySelectorAll("header,.hero,.triple>div,footer,.delivery,.bar,.matrix>div,.page,html")]
      .filter(el=>el.scrollWidth>el.clientWidth+1).map(e=>e.className||e.nodeName));
    assert.deepEqual(clips,[],"clipped at "+width+": "+clips);
    if(width>=1024)assert.ok(await page.evaluate(()=>[...document.querySelectorAll(".scroll")].every(e=>e.scrollWidth===e.clientWidth)));
    if(process.env.GLYPHWIRE_QA&&[1440,390].includes(width))
      await page.screenshot({path:".local/summary-"+width+".png"});
  }
  await page.setViewportSize({width:794,height:1123});
  await page.emulateMedia({media:"print"});
  const space=await page.evaluate(()=>[...document.querySelectorAll(".page")].map(p=>{
    const footer=p.querySelector("footer");
    let before=footer.previousElementSibling;
    while(before && !before.getClientRects().length)before=before.previousElementSibling;
    return {
      bottom:Math.round(p.getBoundingClientRect().bottom-footer.getBoundingClientRect().bottom),
      gap:Math.round(footer.getBoundingClientRect().top-before.getBoundingClientRect().bottom),
      wide:p.scrollWidth-p.clientWidth,
    };
  }));
  console.log("Summary print margins",space);
  if(process.env.GLYPHWIRE_QA)await page.pdf({path:path.join(dest,"glyphwire-summary.pdf"),preferCSSPageSize:true,
    printBackground:true,tagged:true,outline:true});
  assert.equal(space.length,3);
  if(check) assert.ok(space.every(s=>s.bottom>=32&&s.gap>=8&&s.wide<=1),"print overflow or crowded footer");
  await cover(page,dest);
  assert.deepEqual(errors,[]);
  await page.close();
  console.log("Summary has three pages, eight widths, no external requests.");
}
module.exports=browser=>inspect(browser,"docs/summary");
