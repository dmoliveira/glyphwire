const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

module.exports = async function checkInstall(browser) {
  const page = await browser.newPage({viewport:{width:1366,height:960}});
  const errors=[];
  page.on("pageerror",e=>errors.push(String(e)));
  await page.route(/^https?:/,r=>{errors.push(r.request().url());return r.abort()});
  await page.goto(pathToFileURL(path.resolve("docs/install/index.html")).href);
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
          const dialect=["all","shared","vibe","deepseek"].includes(host)?"generic":host;
          const nodeTarget=({codex:"codex","codex-app":"codex",cursor:"cursor",copilot:"github-copilot",antigravity:"antigravity",opencode:"opencode",gemini:"gemini-cli"})[host];
          if(el("nodeChoice").hidden!==(op!=="install"||!nodeTarget))throw Error("node availability");
          if(nodeTarget&&!el("nodeInstall").textContent.includes("--agent "+nodeTarget+" --copy --no-telemetry"))throw Error("node command");
          const demo=el("mcpDemo").textContent;
          const symbols=el("symbolDemo").textContent;
          if(!symbols.includes(" symbols --name Cart src/cart.py"))throw Error(symbols);
          if(method.value!=="uvx"&&!symbols.includes(" config --host "+dialect+" --name project_api --symbols src/cart.py"))throw Error(symbols);
          if(!demo.includes(" config --host "+dialect+" --demo")||!demo.includes(" selftest"))throw Error(demo);
          if(demo.includes("uv tool install")!==["pyz","uvx"].includes(method.value))throw Error("demo prereq");
          if(!cmd.includes(expected)||/undefined|null/.test(cmd))throw Error(cmd);
          const dir=["claude","cline"].includes(host)?"."+host:".agents";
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
  assert.equal(trials,224);
  await page.selectOption("#host","codex");await page.selectOption("#method","uv");
  await page.locator('[data-op="install"]').click();
  for(const width of [1366,1024,825,741,650,490,390,320]){
    await page.setViewportSize({width,height:960});
    const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
    assert.ok(overflow<=0,width+" overflow "+overflow);
    if(process.env.GLYPHWIRE_QA && [1366,390].includes(width))await page.screenshot({path:".local/install-"+width+".png"});
  }
  await page.locator("#copy").click();
  await page.locator("#status").filter({hasText:/copied|selected/i}).waitFor({timeout:10000});
  await page.locator("#copyPrompt").click();
  await page.locator("#pstatus").filter({hasText:/copied|selected/i}).waitFor({timeout:10000});
  await page.locator("#copyMcp").click();
  await page.locator("#mstatus").filter({hasText:/copied|selected/i}).waitFor({timeout:10000});
  assert.deepEqual(errors,[]);
  console.log("Installer passed",trials,"variants, three copy actions, eight widths.");
  await page.close();
};
