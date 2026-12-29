/* Browser checks for the self-contained report. Load only the tested public version on --public. */
const assert = require("node:assert/strict");
const fs = require("node:fs"), path = require("node:path"), pw = require("playwright");
let base = "https://dmoliveira.github.io/glyphwire/reads/";
const dir = "docs/reads";
const draft = process.argv.includes("--draft");
const online = process.argv.includes("--public");
const all = process.argv.includes("--all");
const read = file => fs.readFileSync(path.join(dir,file));
const load = file => JSON.parse(fs.readFileSync("results/reads/"+file));
const nums = n => n.toLocaleString("en-US");
const snapshots = process.env.GLYPHWIRE_QA && !online;
const csv = ["read-results.csv","read-speed.csv","read-direct.csv","read-integrity.csv","read-git.csv","read-projects.csv"];
const assets = [...csv,"glyphwire-reads.pdf","glyphwire-reads-linkedin.pdf","linkedin.txt"];
const urls = new Set(["index.html",...assets,"cover.png"]);
const widths = [1440,1100,960,820,768,750,620,490,390,360,320];
async function check(browser, name) {
  const page = await browser.newPage({viewport:{width:1440,height:930},acceptDownloads:true});
  page.setDefaultTimeout(90000);
  const errors = [];
  page.on("pageerror",e=>errors.push(String(e)));
  await page.route("**/*",r=>{
    const url=r.request().url(),file=(url.split("?")[0].slice(base.length)||"index.html");
    if(url.endsWith("favicon.ico"))return r.fulfill({status:204,body:""});
    if(!url.startsWith(base)||!urls.has(file)){
      errors.push("unexpected request "+url);
      return r.abort();
    }
    return r.continue();
  });
  const resp = await page.goto(base);
  assert.equal(resp.status(),200);
  assert.deepEqual(await resp.body(),read("index.html"),"stale HTML");
  assert.deepEqual(errors,[]);
  const $=s=>page.locator(s);
  const data=JSON.parse(await $("#data").textContent());
  const rowText=async id=>$(id+" tbody tr").evaluateAll(rows=>rows.map(r=>[...r.cells].map(c=>c.textContent)));
  const choose=async(group,value)=>{
    const b=$("#"+group+' button[data-value="'+value+'"]');
    await b.click();
    assert.equal(await b.getAttribute("aria-pressed"),"true");
    assert.equal(await $("#"+group+' [aria-pressed="true"]').count(),1);
  };
  assert.equal(await $("#hosts b").count(),6);
  assert.equal(await $("#faults .failrow").count(),4);
  assert.deepEqual(await $("#faults .failrow b").allTextContents(),["7,200 / 9,600 released","0 / 9,600 released","6,000 / 12,000 released","0 / 12,000 released"]);
  assert.equal(await $("#vocab tbody tr").count(),3);
  const vocab=load("vocabulary.json");
  for(const [i,k] of ["familiar","shift","challenge"].entries()){
    const r=vocab[k].methods.book;
    assert.deepEqual((await rowText("#vocab"))[i].slice(1,6),[r.n,r.correct,r.wrong,r.deferred].map(nums).concat(nums(r.correct)+" / "+nums(r.answerable)));
  }
  assert.deepEqual((await rowText("#changes")).map(r=>r.slice(1)),[["0","0","37","219"],["206","0","37","13"],["219","0","37","0"]]);
  for(const key of ["again","retry","absent","incomplete","changed"]){
    await choose("scenario",key);
    assert.deepEqual(JSON.parse(await $("#output").textContent()),data.demo[key]);
  }
  const pairs=load("pairs/report.json");
  for(const k of ["agreement","local_verified","verified"]){
    await choose("copyMode",k);
    const d=pairs.fresh.first[k];
    assert.equal(await $("#copyCorrect").textContent(),d.correct+" correct");
    assert.equal((await $("#copyOther").textContent()).replace(/\s+/g," "),d.wrong+" wrong · "+d.deferred+" deferred");
  }
  for(const g of ["previous","fresh"]){
    await choose("cohort",g);
    for(const scope of ["same","all"]){
      await choose("timingScope",scope);
      const d=pairs[g].model[scope];
      assert.deepEqual(await $("#timing .metrics b").allTextContents(),[
        d.base.ok+" → "+d.candidate.ok,"−"+d.token_saving.toFixed(1)+"%","−"+d.time_saving.toFixed(1)+"%"
      ]);
      assert.ok((await $("#timing p").textContent()).includes(pairs[g].model.lost.length+" became incorrect"));
      assert.ok((await $("#local p").first().textContent()).includes("got "+pairs[g].first.local_lookup.n+" of "));
    }
  }
  await $("#language summary").click();
  for(const m of ["coder","smol"]){
    const trial=load(m+"/report.json");
    await choose("model",m);
    for(const part of ["challenge","primary"]){
      await choose("split",part);
      const rows=await rowText("#methods");
      assert.equal(rows.length,Object.keys(trial[part]).length);
      for(const [key,r] of Object.entries(trial[part])){
        assert.deepEqual(rows.find(a=>a[0]===data.labels[key]).slice(1,4),[r.correct,r.wrong,r.deferred].map(nums));
      }
      const bars=await $("#bars .plotrow").evaluateAll(rows=>rows.map(row=>[row.firstChild.textContent,...[...row.querySelectorAll(".digits span")].map(t=>Number(t.textContent))]));
      assert.equal(bars.length,5);
      for(const [label,a,b,c] of bars){
        const r=trial[part][Object.keys(data.labels).find(k=>data.labels[k]===label)];
        assert.deepEqual([a,b,c],[r.correct,r.wrong,r.deferred]);
      }
    }
  }
  await $("#evidence summary").click();
  await $("#projects ~ details summary").click();
  assert.equal(await $("summary").count(),4);
  const external=load("external.json").projects;
  for(const [id,key] of [["histories","indexed"],["literal","literal"]]){
    const rows=await rowText("#"+id);
    assert.equal(rows.length,3);
    Object.values(external).forEach((trial,i)=>{
      const t=trial[key],r=t.score, f=t.faults;
      assert.deepEqual(rows[i].slice(1),[r.correct,r.nonempty,r.wrong,r.necessary+r.avoidable,r.coverage_pct.toFixed(1)+"%",f.rejected+" / "+(f.rejected+f.accepted)].map(String));
    });
  }
  assert.equal(await $("details[open]").count(),4);
  await choose("scenario","retry");
  await choose("copyMode","agreement");
  assert.deepEqual(await page.evaluate(()=>[...document.links].filter(a=>a.hash&&a.href.startsWith(location.href+"#")&&!document.getElementById(a.hash.slice(1))).map(a=>a.href)),[]);
  assert.doesNotMatch(await $("body").innerText(),/undefined|NaN|__BEHAVIOR__|\[object Object\]/);
  if(snapshots&&name==="chromium")fs.mkdirSync("tmp/pdfs",{recursive:true});
  for(const w of widths){
    await page.setViewportSize({width:w,height:910});
    const overflow=await page.evaluate(async()=>{
      await document.fonts.ready;
      await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      return [document.documentElement.scrollWidth>innerWidth+1,...Array.from(document.querySelectorAll("h1,h2,h3,button,code,.reply,.digits,.hero,.result,.copyDetail,.metrics>div,nav,.brand,.warning")).filter(e=>e.clientWidth>0&&e.scrollWidth>e.clientWidth+2).map(e=>e.tagName+"."+e.className+"#"+e.id+" "+e.scrollWidth+"/"+e.clientWidth)];
    });
    if(overflow.length>1||overflow[0])console.error("Overflow at",name,w,overflow);
    assert.deepEqual(overflow,[false]);
    if(snapshots&&name==="chromium"&&[1440,390,320].includes(w)){
      await page.evaluate(()=>scrollTo(0,0));
      await page.screenshot({path:"tmp/pdfs/web-"+w+".png"});
      for(const id of ["#try","#evidence","#language","#integrity","#time","#reproduce"]){
        await $(id).screenshot({path:"tmp/pdfs/web-"+w+id.slice(1)+".png"});
      }
    }
  }
  assert.deepEqual(await $("a[download]").evaluateAll(links=>links.map(a=>a.getAttribute("href"))),assets);
  for(const f of (draft?csv:assets)){
    if(process.env.DEBUG_DOWNLOADS)console.log("checking",f);
    const [download]=await Promise.all([page.waitForEvent("download"),$('a[download][href="'+f+'"]').click()]);
    assert.equal(download.suggestedFilename(),f);
    assert.deepEqual(fs.readFileSync(await download.path()),read(f),f+" changed");
    await download.delete();
  }
  assert.ok((await $("#cmd").innerText()).includes("glyphwire-0.4.0-py3-none-any.whl glyphwire read --demo"));
  assert.deepEqual(errors,[]);
  await page.close();
  console.log(name,widths.length,"widths, all views and downloads checked",online?"public":"local");
}
async function run(){
  let server;
  if(!online){
    server=require("node:http").createServer((req,res)=>{
      const file=req.url.slice(1).split("?")[0]||"index.html";
      if(!urls.has(file)||!fs.existsSync(path.join(dir,file))){res.writeHead(404);res.end();return}
      const types={".html":"text/html; charset=utf-8",".csv":"text/csv; charset=utf-8",".txt":"text/plain; charset=utf-8",".pdf":"application/pdf",".png":"image/png"};
      res.setHeader("Content-Type",types[path.extname(file)]);
      res.end(read(file));
    });
    await new Promise((resolve,reject)=>server.once("error",reject).listen(0,"127.0.0.1",resolve));
    base="http://127.0.0.1:"+server.address().port+"/";
  }
  try{
  for(const name of all?["chromium","firefox","webkit"]:["chromium"]){
    const browser=await pw[name].launch({headless:true,timeout:180000});
    try{await check(browser,name)}finally{await browser.close()}
  }
  }finally{if(server)server.close()}
}
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1});
module.exports=check;
