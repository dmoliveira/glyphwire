// Offline UI smoke and numerical checks for the native client companion.
const assert=require("node:assert/strict");
const path=require("node:path");
const fs=require("node:fs");
const {pathToFileURL}=require("node:url");
module.exports=async function native(browser) {
  const page=await browser.newPage({viewport:{width:1366,height:960}});
  page.setDefaultTimeout(120000);
  const errors=[];
  page.on("pageerror",error=>errors.push(String(error)));
  await page.route(/^https?:/,route=>{errors.push(route.request().url());return route.abort()});
  await page.goto(pathToFileURL(path.resolve("docs/native/index.html")).href);
  const summary=JSON.parse(fs.readFileSync("results/native-cli/summary.json","utf8"));
  const evidence=JSON.parse(await page.textContent("#data"));
  assert.equal(Object.keys(evidence.tasks).length,32);
  assert.equal(evidence.rows.length,64);
  const groups=Object.keys(summary.comparisons.all);
  assert.equal(groups.length,5);
  let checks=0,marks=0;
  for (const group of groups){
    await page.selectOption("#pair",group);
    for (const size of ["all","24","48"]) {
      await page.selectOption("#size",size);
      const c=summary.comparisons[size][group];
      for(const kind of ["lost","gain","pass","miss"]){
        const n=await page.locator("#marks ."+kind).count();
        const expected={lost:c.lost.length,gain:c.gained.length,pass:c.same.base.n,
          miss:c.all.base.n-c.lost.length-c.gained.length-c.same.base.n}[kind];
        assert.equal(n,expected,group+" "+size+" "+kind);
      }
      for(const subset of ["all","same"]){
        await page.selectOption("#subset",subset);
        const s=c[subset];
        if(s.base.n){
          const times=await page.locator(".bar span").allTextContents();
          assert.deepEqual(times,[s.base,s.candidate].map(v=>v.elapsed_seconds.toFixed(2)+" s"));
          const actual=await page.locator("#metrics tr").nth(1).locator("td").allTextContents();
          assert.deepEqual(actual,["Total tokens",...[s.base,s.candidate].map(r=>r.tokens.toLocaleString("en-US"))]);
          assert.equal(await page.locator("#bars rect").count(),6);
        } else {
          assert.equal(await page.locator("#bars rect").count(),0);
        }
        checks++;
      }
      marks+=await page.evaluate(({group,size})=>{
        const data=JSON.parse(document.getElementById("data").textContent);
        const samples=data.rows.filter(r=>size==="all"||String(data.tasks[r.task].size)===size);
        const buttons=[...document.querySelectorAll("#marks button")];
        if(samples.length!==buttons.length)throw Error("unexpected sample count");
        buttons.forEach((button,i)=>{
          button.click();
          const r=samples[i];
          const ids=group.split("-");
          for (const [index,id] of ids.entries()){
            const view=document.querySelectorAll(".reply code")[index].textContent;
            if(view!==(r.runs[id].reply??"Outside vocabulary"))throw Error("reply mismatch");
            const log=document.querySelectorAll("#samples pre")[index].textContent;
            if(r.runs[id].delivered&&log!==data.tasks[r.task].logs[["raw","tsv"].includes(id)?id:"labels"])throw Error("packet mismatch");
          }
        });
        return samples.length;
      },{group,size});
    }
  }
  const nav=JSON.parse(fs.readFileSync("results/native-navigation/summary.json","utf8"));
  const tasks=evidence.navigation.tasks;
  assert.equal(Object.keys(tasks).length,37);
  assert.equal(evidence.navigation.direct.verified,37);
  assert.equal(Object.keys(evidence.edits.variants).length,30);
  const extras=await page.evaluate(({tasks,nav,edits})=>{
    const id=key=>document.getElementById(key);
    const pick=(key,value)=>{
      const el=id(key);
      el.value=value;
      el.dispatchEvent(new Event("change"));
    };
    const eq=(a,b)=>{if(a!==b)throw Error("actual "+a+" expected "+b)};
    for(let omit=0;omit<=1;omit++){
      pick("menu",String(omit));
      for(let i=0;i<16;i++){
        for(const b of document.querySelectorAll("#checks button")){
          if(b.getAttribute("aria-pressed")!==String(!!(i&Number(b.dataset.choice))))b.click();
        }
        const result=edits.variants[String(i)+String(omit)]?.result;
        eq(id("proposal").textContent,result?.status==="preview"?"preview\n"+result.source.trimEnd():result?.status||"no tests");
        if(result?.status==="needs-check"&&!id("proposalReason").textContent.includes(String(result.input)))throw Error("missing input");
      }
    }
    id("trap").click();
    eq(id("rivalWarning").hidden,false);
    eq(id("proposal").textContent,"needs-check");
    document.querySelector('[data-choice="8"]').click();
    eq(id("proposal").textContent,"no-match");
    for(const b of document.querySelectorAll("#checks button"))if(b.getAttribute("aria-pressed")==="false")b.click();
    pick("menu","0");
    for(const option of id("navMetric").options){
      const key=option.value;
      pick("navMetric",key);
      const cards=document.querySelectorAll("#navChart [data-view]");
      eq(cards.length,4);
      for(const card of cards){
        const row=nav.summary[card.dataset.view],value=row[key];
        const expected=["ok","delivered"].includes(key)?value+" / "+row.n:key.startsWith("p")?value.toFixed(3)+" s":key==="elapsed_seconds"?value.toFixed(2)+" s":value.toLocaleString("en-US");
        eq(card.querySelector("span").textContent,expected);
        eq(card.querySelectorAll("rect").length,2);
        const max=["ok","delivered"].includes(key)?row.n:Math.max(...Object.values(nav.summary).map(r=>r[key]));
        if(Math.abs(Number(card.querySelectorAll("rect")[1].getAttribute("width"))-1000*value/max)>0.0001)throw Error("chart mismatch");
      }
    }
    for(const option of id("navAgainst").options){
      pick("navAgainst",option.value);
      const c=nav.comparisons.all[option.value+"-installed"];
      eq(id("navScore").textContent,c.all.base.ok+" → "+c.all.candidate.ok+" correct out of "+c.all.base.n);
      if(!id("navLimits").textContent.endsWith(c.verdict+"."))throw Error("wrong verdict");
    }
    let answers=0;
    for(const [name,task] of Object.entries(tasks)){
      pick("navName",name);
      eq(id("navTarget").textContent,"Expected  "+task.target);
      const rows=document.querySelectorAll("#navAnswers tr");
      for(const [i,key] of ["index","text","literal","installed"].entries()){
        for(let rep=0;rep<2;rep++){
          const r=task.runs[rep][key];
          const cell=rows[i].children[rep+1];
          eq(cell.firstChild.textContent,r.reply??"Invalid reply");
          eq(cell.className,r.outcome==="correct"?"":"bad");
          answers++;
        }
      }
    }
    pick("navAgainst","index");
    pick("navMetric","tokens");
    pick("navName","duplicate-1");
    return answers;
  },{tasks,nav,edits:evidence.edits});
  assert.equal(extras,296);
  for(const [file,gain] of [["lint-22",false],["lint-10",true]]){
    const btn=page.locator('#duplicates button[data-file="'+file+'"]');
    await btn.click();
    assert.equal(await btn.getAttribute("aria-pressed"),"true");
    assert.equal(await page.locator("#lintExample").inputValue(),file);
    assert.equal(await page.locator("#lintReplies tr.selected td.bad").count(),gain?0:2);
    assert.ok((await page.textContent("#lintExplanation")).includes("appears on lines"));
  }
  const diagnostics=JSON.parse(fs.readFileSync("results/native-diagnostics/summary.json","utf8"));
  let trials=0;
  for(const arm of ["raw","minified","json","concise"]){
    await page.selectOption("#lintBase",arm);
    for(const n of ["all","18","36"]){
      await page.selectOption("#lintSize",n);
      const comp=diagnostics.comparisons[n][arm+"-fields"];
      assert.equal(await page.textContent("#lintScore"),comp.all.base.ok+" → "+comp.all.candidate.ok+" of "+comp.all.base.n);
      for(const subset of ["all","same"]){
        await page.selectOption("#lintScope",subset);
        const {base,candidate}=comp[subset];
        const expect=base.n?[base.tokens,candidate.tokens].map(x=>x.toLocaleString("en-US")).concat([base.elapsed_seconds,candidate.elapsed_seconds].map(x=>x.toFixed(2)+" s")):[];
        assert.deepEqual(await page.locator("#lintBars span").allTextContents(),expect);
        assert.equal(await page.locator("#lintBars rect").count(),expect.length);
        trials++;
      }
    }
  }
  assert.equal(trials,24);
  const seen = await page.evaluate(()=>{
    const id=k=>document.getElementById(k);
    const pick=(name,key)=>{id(name).value=key;id(name).dispatchEvent(new Event("change"))};
    const eq=(a,b)=>{if(a!==b)throw Error("incorrect Ruff example")};
    const data=JSON.parse(id("data").textContent).lint;
    let seen=0;
    eq(id("lintExample").options.length,24);
    for(const [n,e] of Object.entries(data.examples)){
      pick("lintExample",n);
      eq(e.answer,e.lines.length===0?"MISSING":e.lines.length>1?"MULTIPLE":String(e.lines[0]));
      for (const line of e.lines)eq(e.source.split("\n")[line-1].includes(e.name+"("),true);
      for(const arm of ["raw","minified","json","concise","fields"]){
        pick("lintFormat",arm);
        eq(id("lintSample").textContent,e.outputs[arm]);
        eq(id("lintCode").textContent,e.source);
        eq(id("lintTarget").textContent.endsWith("Expected "+e.answer),true);
        const selected=document.querySelector("#lintReplies tr.selected");
        eq(selected.cells[0].textContent,id("lintFormat").selectedOptions[0].text);
        eq(e.sweeps[arm].length,2);
        for(const [rep,run] of e.sweeps[arm].entries()){
          eq(selected.cells[rep+1].textContent,(run.outcome==="correct"?"":"× ")+(run.reply??"Invalid reply"));
          if(!id("lintAnswers").textContent.includes(run.elapsed_seconds.toFixed(2)+" s"))throw Error("wrong elapsed time");
          seen++;
        }
      }
    }
    pick("lintExample","lint-10");
    return seen;
  });
  assert.equal(seen,240);
  await page.selectOption("#lintSize","all");
  await page.selectOption("#lintScope","all");
  await page.selectOption("#lintBase","raw");

  assert.equal(checks,30);
  assert.equal(marks,640);
  await page.selectOption("#pair",groups[0]);
  await page.selectOption("#size","all");
  await page.selectOption("#subset","all");
  await page.locator("#next").click();
  assert.equal(await page.locator("#marks button").nth(1).getAttribute("aria-pressed"),"true");
  for(const width of [1440,1150,980,825,780,575,390,320]){
    await page.setViewportSize({width,height:960});
    await page.evaluate(()=>scrollTo(0,0));
    if(process.env.GLYPHWIRE_QA&&[1440,390].includes(width)){
      await page.screenshot({path:".local/native-"+width+".png"});
      await page.locator("#compare").screenshot({path:".local/native-cases-"+width+".png"});
      await page.locator("#lint").screenshot({path:".local/native-lint-"+width+".png"});
      await page.locator("#local").screenshot({path:".local/native-menu-"+width+".png"});
      await page.locator("#lookup").screenshot({path:".local/native-lookup-"+width+".png"});
      await page.locator(".timing").screenshot({path:".local/native-bars-"+width+".png"});
    }
    for(const open of [false,true]){
      await page.evaluate(open=>document.querySelector("details").open=open,open);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),width+"px overflow");
      for(const id of ["#case","#marks",".receipt","#navChart","#checks"]){
        assert.ok(await page.locator(id).evaluate(el=>el.scrollWidth<=el.clientWidth+1),width+"px "+id);
      }
    }
    await page.evaluate(()=>document.querySelector("details").open=false);
  }
  assert.deepEqual(errors,[]);
  await page.close();
  console.log("Native view passed",checks,"comparisons,",marks,"paired selections, 32 menu states, 296 lookup answers, 24 lint contrasts, 120 Ruff outputs and 240 replies and eight widths.");
};
