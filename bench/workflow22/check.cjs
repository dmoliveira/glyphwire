// Inspect the published file without network resources.
const {chromium}=require("playwright"), fs=require("node:fs"),path=require("node:path");
const {pathToFileURL}=require("node:url");
async function run(){
 const dir="results/workflow22/";
 const {rows}=JSON.parse(fs.readFileSync(dir+"summary.json"));
 const original=fs.readFileSync(dir+"live.jsonl","utf8").trim().split("\n").map(line=>JSON.parse(line));
 const browser=await chromium.launch({headless:true});
 try{
  for(const width of [360,768,1220]){
   const page=await browser.newPage({viewport:{width,height:920},offline:true});
   const errors=[];
   page.on("pageerror",e=>errors.push(e.message));
   page.on("request",r=>{if(!r.url().startsWith("file:"))errors.push("external request")});
   await page.goto(pathToFileURL(path.resolve(dir+"index.html")).href,{timeout:90000});
   const states=await page.evaluate(({rows,original})=>{
    let n=0;
    const by=id=>document.getElementById(id);
    function check(ok,s){if(!ok)throw Error(s+" at "+n)}
    function layout(){
      check(document.documentElement.scrollWidth<=innerWidth,"overflow");
      check(!/NaN|undefined|Infinity/.test(by("bars").textContent),"invalid chart");
      n++
    }
    function set(id,i){by(id).selectedIndex=i;by(id).dispatchEvent(new Event("change"))}
    const arms=["full","trim","combined"],tasks=Array.from(new Set(rows.map(r=>r.key)));
    check(tasks.length===8&&rows.length===48,"job count");
    for(let m=0;m<3;m++){
      set("model",m);
      const group=rows.filter(r=>!m||r.model===by("model").value);
      for(let metric=0;metric<9;metric++){
        set("metric",metric);
        arms.forEach((k,z)=>{
          const g=group.filter(r=>r.arm===k);
          const value=g.reduce((t,r)=>t+r[by("metric").value],0);
          const bar=by("bars").children[z];
          check(bar.children[2].textContent===value.toLocaleString("en-US",{maximumFractionDigits:2}),"metric");
          check(bar.children[3].textContent===g.filter(r=>r.passed).length+"/"+g.length,"score")
        });
        layout()
      }
      for(let i=0;i<24;i++){
        const btn=by("grid").querySelectorAll("button")[i];
        btn.click();
        const active=group.filter(r=>r.key===tasks[Math.floor(i/3)]&&r.arm===arms[i%3]);
        const replies=Array.from(by("detail").querySelectorAll(".reply")).map(node=>node.textContent);
        const expected=original.filter(r=>active.some(a=>a.job===r.job)).map(r=>r.reply);
        check(JSON.stringify(replies)===JSON.stringify(expected),"wrong patch");
        check(by("grid").querySelectorAll('[aria-pressed=true]').length===1,"highlight");
        by("detail").querySelectorAll("details").forEach(d=>d.open=true);layout()
      }
    }
    check(by("pref").options.length===17,"prefetch count");
    for(let q=0;q<17;q++){
      set("pref",q);layout();
      if(q)check(by("inlineDetail").querySelectorAll(".reply").length===2,"inline replies")
    }
    check(by("checks").children.length===8,"upstream results");
    by("checks").querySelectorAll("details").forEach(e=>e.open=true);layout();
    return n
   },{rows,original});
   if(errors.length)throw Error(errors.join(" "));
   await page.reload({timeout:90000});await page.evaluate(()=>scrollTo(0,0));
   await page.screenshot({path:"runs/gw22/dashboard-"+width+".png",timeout:90000});
   console.log(width,states);
   await page.close()
  }
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
