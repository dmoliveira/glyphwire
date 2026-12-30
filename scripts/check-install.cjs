const assert = require("node:assert/strict");
const {execFileSync} = require("node:child_process");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

module.exports = async function checkInstall(browser) {
  const page = await browser.newPage({viewport:{width:1366,height:960}});
  const errors=[];
  page.on("pageerror",e=>errors.push(String(e)));
  await page.route(/^https?:/,r=>{errors.push(r.request().url());return r.abort()});
  await page.goto(pathToFileURL(path.resolve("docs/install/index.html")).href);
  const py=process.env.PYTHON || "python3";
  const results=JSON.parse(execFileSync(py,["-m","glyphwire","read","--demo"],{encoding:"utf8"}));
  const entries=Object.entries(results);
  assert.equal(entries.length,5);
  assert.deepEqual(await page.locator("#readCase option").allTextContents(),Object.keys(results));
  assert.match(await page.textContent("#readCommand"),/^uvx --from https:\/\/github\.com\/dmoliveira\/glyphwire\/releases\/download\/v([\d.]+)\/glyphwire-\1-py3-none-any\.whl glyphwire read --demo$/);
  for (let i=0;i<entries.length;i++) {
    const [question,out]=entries[i];
    assert.equal(await page.inputValue("#readCase"),question);
    assert.deepEqual(JSON.parse(await page.textContent("#readResult")),out);
    assert.equal(await page.textContent("#readNumber"),(i+1)+" / 5");
    assert.equal(await page.locator("#readBox").getAttribute("data-status"),out.status);
    await page.locator("#nextRead").focus();
    await page.keyboard.press("Enter");
  }
  assert.equal(await page.inputValue("#readCase"),entries[0][0]);
  await page.selectOption("#readCase",{index:2});
  assert.deepEqual(JSON.parse(await page.textContent("#readResult")),entries[2][1]);
  await page.selectOption("#readCase",{index:0});
  const trials=await page.evaluate(()=>{
    const el=id=>document.getElementById(id);
    let checks=0;
    for(const choice of el("host").options){
      el("host").value=choice.value;
      el("host").dispatchEvent(new Event("change"));
      for(const method of el("method").options){
        el("method").value=method.value;
        el("method").dispatchEvent(new Event("change"));
        for(const btn of document.querySelectorAll("[data-op]")){
          btn.click();
          const op=btn.dataset.op, host=choice.value;
          const expected=" "+(op==="preview"?"install":op)+" "+host+(op==="preview"?" --dry-run":"");
          const cmd=el("commands").textContent;
          const dest=el("dest").textContent;
          const dialect=["all","shared"].includes(host)?"generic":host;
          const nodeTarget=({codex:"codex","codex-app":"codex",cursor:"cursor",copilot:"github-copilot",antigravity:"antigravity",opencode:"opencode",gemini:"gemini-cli"})[host];
          if(el("nodeChoice").hidden!==(op!=="install"||!nodeTarget))throw Error("node availability");
          if(nodeTarget&&!el("nodeInstall").textContent.includes("--agent "+nodeTarget+" --copy --no-telemetry"))throw Error("node command");
          const binding=el("bindingCode").textContent, question=el("questionCode").textContent;
          const standalone=["pyz","uvx"].includes(method.value);
          const run=standalone?"python3 glyphwire.pyz":method.value==="pip"?"python -P -m glyphwire":"glyphwire";
          if (el("bindingDownload").hidden===standalone)throw Error("wrong CLI prerequisite");
          if (!binding.startsWith("(\n  set -eC\n  mkdir gw-demo\n"))throw Error("missing fresh sample directory");
          for (const target of ["read --example contract","read --example delivery","read --contract gw-demo/plan.json --receipt","config --host "+dialect+" --name ci-read"]) {
            if(!binding.includes(run+" "+target))throw Error(binding);
          }
          if(!binding.includes('--expect "$ref"')||!binding.includes("--reads gw-demo/events.json"))throw Error("unbound example");
          if (!question.startsWith("(\n  set -eC\n  mkdir gw-ci\n"))throw Error("missing CI folder check");
          for(const target of ["read --example history","read --example ci-binding","config --host "+dialect+" --name ci-read"]) {
            if(!question.includes(run+" "+target)) throw Error(question);
          }
          if(!question.includes("--reads gw-ci/events.json --bind gw-ci/plan.json"))throw Error(question);
          const jobs=el("jobsCode").textContent;
          if(!jobs.startsWith("(\n  set -eC\n  mkdir gw-jobs\n"))throw Error(jobs);
          for(const target of ["read --example jobs","read --actions 63 2 --ask 'Which job failed?'","config --host "+dialect+" --name ci-read"]) {
            if(!jobs.includes(run+" "+target))throw Error(jobs);
          }
          if(!jobs.includes("--make-binding < gw-jobs/events.json > gw-jobs/plan.json"))throw Error(jobs);
          if(!jobs.includes("--reads gw-jobs/events.json --bind gw-jobs/plan.json"))throw Error(jobs);
          const demo=el("mcpDemo").textContent;
          const amount=dialect==="gemini"?"185 → 102":"183 → 100";
          if(el("demoCount").textContent!==amount)throw Error("self-test count for "+host);
          const symbols=el("symbolDemo").textContent;
          if(!symbols.includes(" symbols --name Cart src/cart.py"))throw Error(symbols);
          if(dialect==="gemini"&&/config --host gemini --name [^ ]*_/.test(symbols))throw Error("ambiguous Gemini alias");
          if(method.value!=="uvx"&&!symbols.includes(" config --host "+dialect+" --name project-api --symbols src/cart.py"))throw Error(symbols);
          if(!demo.includes(" config --host "+dialect+" --demo")||!demo.includes(" selftest --host "+dialect))throw Error(demo);
          if(demo.includes("uv tool install")!==["pyz","uvx"].includes(method.value))throw Error("demo prereq");
          if(!cmd.includes(expected)||/undefined|null/.test(cmd))throw Error(cmd);
          const dir=host==="cline-cli"?".cline":["claude","cline"].includes(host)?"."+host:".agents";
          if(!dest.includes(dir+"/skills/glyphwire/"))throw Error(dest);
          if((!el("fetch").hidden)!==(method.value==="pyz"))throw Error("wrong download offer");
          if(method.value==="uvx"&&!cmd.includes("uvx --from"))throw Error("expected uvx");
          if(host==="all"&&dest.split("/skills/").length!==4)throw Error("all roots");
          if(op==="preview"&&cmd.includes("uv tool install"))throw Error("preview mutated");
          checks++;
        }
      }
    }
    return checks;
  });
  assert.equal(trials,240);
  const source=JSON.parse(await page.locator("#deliveryData").textContent());
  for (const size of [12,128]){
    await page.locator('[data-rows="'+size+'"]').click();
    const numbers=await page.locator("#deliveryBars b").allTextContents();
    assert.deepEqual(numbers,["codex","claude","dsh","gemini","opencode","copilot","copilot-only"].map(host=>{
      const row=source[host][size];
      return (100*(1-row.compact/row.base)).toFixed(1)+"%";
    }));
    const counts=source.gemini[size].text.map(n=>n.toLocaleString("en-US")).join(" → ");
    assert.ok((await page.textContent("#geminiTokens")).includes(counts));
    assert.equal(await page.textContent("#payloadTokens"),size===12?"183 → 100":"2,179 → 1,168");
  }
  await page.selectOption("#host","cline-cli");
  assert.equal(await page.textContent("#dest"),".cline/skills/glyphwire/");
  assert.match(await page.textContent("#mcpDemo"),/--host cline-cli/);
  await page.selectOption("#host","codex");await page.selectOption("#method","uv");
  await page.locator('[data-op="install"]').click();
  await page.locator("#binding summary").focus();
  await page.keyboard.press("Enter");
  assert.ok(await page.locator("#bindingCode").isVisible());
  assert.ok(await page.locator("#questionCode").isVisible());
  assert.ok(await page.locator("#jobsCode").isVisible());
  for(const width of [1366,1024,825,741,650,490,390,320]){
    await page.setViewportSize({width,height:960});
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
    assert.ok(overflow<=0,width+" overflow "+overflow);
    if(process.env.GLYPHWIRE_QA && [1366,390].includes(width)){
      await page.evaluate(()=>scrollTo(0,0));
      await page.screenshot({path:".local/install-"+width+".png"});
      await page.locator("#delivery").screenshot({path:".local/delivery-"+width+".png"});
    }
  }
  for(const [button,indicator] of [["copyRead","readStatus"],["copyBinding","bindingStatus"],["copyQuestion","questionStatus"],["copyJobs","jobsStatus"]]){
    await page.locator("#"+button).click();
    await page.locator("#"+indicator).filter({hasText:/copied|selected/i}).waitFor({timeout:10000});
  }
  await page.locator("#copy").click();
  await page.locator("#status").filter({hasText:/copied|selected/i}).waitFor({timeout:10000});
  await page.locator("#copyPrompt").click();
  await page.locator("#pstatus").filter({hasText:/copied|selected/i}).waitFor({timeout:10000});
  await page.locator("#copyMcp").click();
  await page.locator("#mstatus").filter({hasText:/copied|selected/i}).waitFor({timeout:10000});
  assert.deepEqual(errors,[]);
  console.log("Installer passed",trials,"variants, five preview cases, seven copy actions, eight widths.");
  await page.close();
};

// Supply the displayed examples to the optional offline shell test.
if(require.main===module && process.argv[2]==="--examples"){
  (async()=>{
    const browser=await require("playwright").chromium.launch({headless:true});
    try {
      const page=await browser.newPage();
      await page.route(/^https?:/,r=>r.abort());
      await page.goto(pathToFileURL(path.resolve("docs/install/index.html")).href);
      const samples=await page.evaluate(()=>{
        const el=id=>document.getElementById(id);
        const rows=[];
        for(const choice of el("host").options){
          for(const method of el("method").options){
            el("host").value=choice.value;
            el("method").value=method.value;
            el("method").dispatchEvent(new Event("change"));
            for (const kind of ["binding","question","jobs"]) rows.push({host:choice.value,method:method.value,kind,code:el(kind+"Code").textContent});
          }
        }
        return rows;
      });
      process.stdout.write(JSON.stringify(samples));
    } finally {await browser.close()}
  })().catch(err=>{console.error(err);process.exitCode=1});
}
