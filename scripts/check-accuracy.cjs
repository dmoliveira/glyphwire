// Check the standalone study in a real browser, including the embedded charts.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const preview = process.argv.includes("--preview");
const capture = process.argv.includes("--capture");
const root = preview ? ".local/accuracy" : "docs/accuracy";
const file = path.join(root, "index.html");
const view = process.env.PAGE_URL || pathToFileURL(path.resolve(file)).href;
const engine = process.env.BROWSER || "chromium";
const output = ".local/accuracy-check";
if (capture) fs.mkdirSync(output,{recursive:true});
async function main(){
  const browser = await require("playwright")[engine].launch({headless:true, timeout:120000});
  try{
    const page = await browser.newPage({viewport:{width:1440,height:900}});
    page.setDefaultTimeout(60000);
    const errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    page.on("console",entry=>{ if(entry.type()==="error") errors.push(entry.text().slice(0,200)); });
    page.on("request",r=>{ if(r.url()!==view && !r.url().startsWith("data:")) errors.push(r.url()); });
    await page.goto(view,{waitUntil:"load",timeout:120000});
    assert.deepEqual(errors,[]);
    const data=JSON.parse(await page.locator("#data").textContent());
    assert.equal(data.clients.length,7);
    if(!preview)assert(data.clients.every(x=>x.n===10));
    assert.equal(await page.locator(".client").count(),7);
    assert.equal(Object.keys(data.models).length,2);
    if(!preview){
      assert.equal(Object.keys(data.workflows).length,2);
      assert.equal(Object.keys(data.transfer).length,2);
      assert.equal(data.jobs.all.observed_jobs,1609);
      assert.equal(data.jobs.all.correct,1076);
      assert.equal(data.parts.length,16);
      assert.deepEqual(await page.locator("#components .component-label b").allTextContents(),["5.8%","89.3%","5.3%","94.2%"]);
      assert.equal(data.jobs.all.necessary,124);
      assert.equal(data.jobs.transfer.outside,40);
      assert.equal(data.jobs.transfer.ambiguous,35);
      assert((await page.locator(".command").innerText()).includes("v"+data.version+"/glyphwire-"+data.version+"-py3-none-any.whl"));
      const links=await page.locator("a[download], a[href='third-party.txt']").evaluateAll(all=>all.map(a=>a.getAttribute("href")));
      for (const link of links) {
        assert.match(link,/^[\w.-]+$/);
        assert(fs.statSync(path.join(root,link)).size>20);
      }
    }
    const wrong=await page.locator('a[href^="#"]').evaluateAll(all=>all.filter(a=>!document.getElementById(a.hash.slice(1))).map(a=>a.hash));
    assert.deepEqual(wrong,[]);
    const screen=async (w,area)=> {
      if (!capture) return;
      const name=area.replace("#","");
      const opts={path:`${output}/${name}-${w}.png`,timeout:90000,animations:"disabled"};
      if (area==="hero") {
        await page.evaluate(()=>scrollTo(0,0));
        await page.screenshot(opts);
      } else await page.locator(area).first().screenshot(opts);
    };
    const noOverflow=async w=>{
      assert.deepEqual(await page.evaluate(()=>[...document.querySelectorAll("body, .wrap, .card, .dark, .matrix-row, .stat, .client, .flow, .switch, .demo-options, .event")].filter(el=>el.clientWidth+2 < el.scrollWidth).map(el=>[el.id||el.className,el.scrollWidth,el.clientWidth])),[],`overflow at ${w}`);
    };
    const press=async (area,key)=>page.locator(`#${area} [data-key="${key}"]`).click();
    const text=selector=>page.locator(selector).innerText();
    const num=x=>x.toLocaleString("en-US");
    for(const w of [1440,390,320,768,960]){
      await page.setViewportSize({width:w,height:w===390?844:900});
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      await noOverflow(w);
      if(w===390 || w===1440){
        await screen(w,"hero");
        await screen(w,"#demo");
        await screen(w,"#jobs");
        await screen(w,"#models");
        await screen(w,"#coverage");
        if(Object.keys(data.workflows).length)await screen(w,"#short-control");
      }
      for(const [i,d] of data.sample.entries()){
        await press("cases",i);
        assert.equal(await text("#decision .pill"),d.reply.status);
        assert((await text("#question")).includes(d.question));
      }
      await press("cases",2);
      for(const suite of ["stress","challenge","familiar","shift"]){
        await press("suite-filter",suite);
        const rows=data.language.filter(r=>r.suite===suite && (suite==="stress"||!r.policy.endsWith("_only")));
        assert.equal(await page.locator("#language-results .matrix-row:not(.head)").count(),rows.length);
        const answer=rows.find(r=>r.policy==="grammar");
        assert((await text("#language-results .focus")).includes(num(answer.correct)));
        if(suite==="stress") assert((await text("#language-results")).includes("2,399"));
        await noOverflow(w);
      }
      assert.equal(data.holdout.passes,false);
      assert((await text("#holdout-title")).includes("missed the 90%"));
      for(const key of [...Object.keys(data.holdout.projects),"all"]){
        const s=key==="all"?data.holdout.all:data.holdout.projects[key];
        await press("workflow-project",key);
        assert.equal(await text(".holdout-total"),`${num(s.n)} questions · ${num(s.correct)} correct · ${num(s.held)} held · ${num(s.wrong)} wrong`);
        const values=["count","one","list"].map(mode=>`${s[mode+"_correct"]} of ${s.attempts*5} correct · ${s[mode+"_held"]} held`);
        assert.deepEqual(await page.locator(".holdout-row>span").allTextContents(),values);
        assert((await text("#holdout-chart .small")).includes(num(s.blocked)));
        await noOverflow(w);
      }
      if(w===390||w===1440)await screen(w,"#holdout");
      await page.locator("#source-cost summary").click();
      for(const clock of ["cpu","elapsed"]){
        await press("source-clock",clock);
        const trials=data.sourceTimes.filter(r=>r.clock===clock && r.first==="all");
        assert.equal(trials.length,3);
        for(const metric of ["total_seconds","p99_ms","p95_ms","p50_ms"]){
          await press("source-metric",metric);
          const expected=trials.flatMap(r=>["baseline","candidate"].map(key=>r[key+"_"+metric].toFixed(3)+(metric==="total_seconds"?" s":" ms")));
          assert.deepEqual(await page.locator("#source-chart .clock-row b").allTextContents(),expected);
          const ratios=trials.map(r=>Math.abs(100*(1-r["candidate_"+metric]/r["baseline_"+metric])).toFixed(2)+"%");
          const displayed=await page.locator("#source-chart .split span").allTextContents();
          assert.deepEqual(displayed.map(s=>s.split(" ")[0]),ratios);
          await noOverflow(w);
        }
      }
      if(capture && (w===390||w===1440))await page.locator("#source-cost").screenshot({path:`${output}/source-${w}.png`});
      await page.locator("#source-cost summary").click();
      for(const key of ["failure","completed","control","transfer",...Object.keys(data.jobs.projects),"all"]){
        const j=data.jobs[key]||data.jobs.projects[key];
        await page.selectOption("#job-filter",key);
        const sets=data.lists[key];
        assert.equal(sets.n,j.n/2);
        assert.equal(sets.held,(j.outside||0)/2);
        assert.equal(sets.multiple,j.ambiguous||0);
        assert.ok((await text("#job-lists")).includes(num(sets.correct)+" correct lists"));
        assert.deepEqual(await page.locator("#job-lists .legend strong").allTextContents(),[sets.multiple,sets.single,sets.empty,sets.held].map(String));
        assert.deepEqual(await page.locator("#job-results .stat strong").allTextContents(),[j.n,j.correct,j.necessary||0,j.wrong||0].map(num));
      }
      for(const [model,m] of Object.entries(data.models)){
        await press("model-filter",model);
        if(!preview) assert.deepEqual(Object.keys(m.sets).sort(),["echo","new","profile","regression"]);
        for(const [name,s] of Object.entries(m.sets)){
          await press("study-filter",name);
          for(const [base,c] of Object.entries(s.comparisons)){
            if(Object.keys(s.comparisons).length>1)await press("base-filter",base);
            if(name==="profile"){
              assert((await text("#screen")).includes("128 extra turns"));
              assert((await text("#screen")).includes("time break-even"));
              if(model==="coder")assert((await text("#mistakes")).includes("46 were explicit holds"));
              if(model==="smol")assert.equal((await page.locator("#mistakes strong").allTextContents())[0],"416");
            }
            assert.equal(await page.locator("#arms tr").count(),Object.keys(s.arms).length);
            assert.equal((await page.locator("#arms .accent td").allTextContents())[0],num(s.arms[s.head].ok));
            assert.deepEqual((await page.locator("#pair-result strong").allTextContents()).slice(2,4),[c.faster,c.slower].map(num));
            assert.equal(await page.locator("#synthetic-splits tbody tr").count(),5);
            assert.equal((await page.locator("#synthetic-splits tr.accent td").allTextContents())[3],num(c.slower));
            const bins=await page.locator("#hist rect title").allTextContents();
            assert.equal(bins.reduce((n,b)=>n+parseInt(b,10),0),2*s.n);
            assert(!/NaN|undefined|Infinity/.test(await text("main")));
            await noOverflow(w);
          }
        }
      }
      for (const sample of ["workflows","transfer"]) {
       if (!Object.keys(data[sample]).length) continue;
       await press("job-study",sample);
       assert.equal(await page.locator("#unavailable").isDisabled(),sample==="workflows");
       for(const [key,m] of Object.entries(data[sample])){
        await press("job-model",key);
        for(const kind of [...Object.keys(m.groups).filter(k=>k!=="available"),"available"]){
          await page.selectOption("#job-kind",kind);
          const row=m.groups[kind].arms.pointer, cells=await page.locator("#job-arms tr.accent td").allTextContents();
          assert.deepEqual(cells.slice(0,4),[row.ok,row.wrong,row.held,row.tokens].map(num));
          if(["ambiguous","unavailable"].includes(kind))assert.equal(row.turns,0);
          if(sample==="transfer")assert.equal(m.policy,data.models[key].sets.profile.head);
          if(kind==="available")assert.equal(row.n,m.paired.pairs);
          assert.equal(await page.locator("#workflow-splits tbody tr").count(),kind==="available"?5:0);
          if(kind==="available"){
            await page.locator("#workflow-splits summary").click();
            assert.equal((await page.locator("#workflow-splits tr.accent td").allTextContents())[0],num(row.n));
          }
          if(kind==="available" && !m.same.pairs)assert((await text("#job-pairs")).includes("No pair had two correct answers"));
          assert(!/NaN|undefined|Infinity/.test(await text("#short-control")));
          if(kind==="available" && !row.ok)assert((await text("#job-pairs .alert")).includes("No answers"));
          if(kind==="available")assert.equal(await page.locator("#job-pairs .pill").count(),3);
          await noOverflow(w);
        }
      }
       }
      await press("job-study","workflows");
      await press("model-filter","coder");
      await press("study-filter",preview?"new":"profile");
      console.log("passed",engine,w,view);
    }
    assert.deepEqual(errors,[]);
  } finally { await browser.close(); }
}
main().catch(e=>{ console.error(e); process.exitCode=1; });
