// Verify every filter combination and all recorded jobs in offline Chromium.
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path");
const {pathToFileURL}=require("node:url");
async function main(){
 const root="results/edits/";
 const summary=JSON.parse(fs.readFileSync(root+"summary.json"));
 const replies=fs.readFileSync(root+"live.jsonl","utf8").trim().split("\n").map(s=>JSON.parse(s).reply);
 fs.mkdirSync("runs/edits",{recursive:true});
 const browser=await chromium.launch({headless:true});
 try{
  for(const width of [360,768,1220]){
   const page=await browser.newPage({viewport:{width,height:900},offline:true});
   const errors=[];
   page.on("pageerror",e=>errors.push(e.message));
   page.on("request",r=>{if(!r.url().startsWith("file:"))errors.push("network request")});
   await page.goto(pathToFileURL(path.resolve(root,"index.html")).href,{timeout:90000});
   const n=await page.evaluate(({rows,replies})=>{
    let n=0;
    const by=id=>document.getElementById(id);
    function check(ok,msg){if(!ok)throw Error(msg+" at state "+n)}
    function set(id,i){by(id).selectedIndex=i;by(id).dispatchEvent(new Event("change"))}
    function layout(){
     check(document.documentElement.scrollWidth<=innerWidth,"overflow");
     check(!/NaN|undefined|Infinity/.test(by("chart").textContent),"invalid metric");
     n++
    }
    check(rows.length===144&&by("jobs").length===144,"missing jobs");
    for(let i=0;i<3;i++)for(let j=0;j<3;j++){
     set("model",i);set("subset",j);
     const rs=rows.filter(r=>(!i||r.model===by("model").value)&&(!j||r.changed===(j===1)));
     check(by("heat").children.length===[24,20,4][j],"heat size");
     for(let pair=0;pair<3;pair++){
      set("pair",pair);
      const [a,b]=by("pair").value.split("_").map(k=>rs.filter(r=>r.arm===k));
      const score=g=>g.filter(r=>r.passed).length+"/"+g.length;
      const sum=g=>g.reduce((x,r)=>x+r.tokens,0);
      check(by("full").textContent===score(a)&&by("literal").textContent===score(b),"pair scores");
      check(by("saving").textContent===(100*Math.abs(1-sum(b)/sum(a))).toFixed(1)+"%","pair savings");
      layout()
     }
     for(let m=0;m<9;m++){
      set("metric",m);
      const k=by("metric").value;
      ["full","trim","literal"].forEach((arm,z)=>{
       const g=rs.filter(r=>r.arm===arm),total=g.reduce((n,r)=>n+r[k],0);
       const cells=by("bars").children[z].children;
       const display=["elapsed","generation","gate"].includes(k)?total.toFixed(2):total.toLocaleString("en-US");
       check(cells[2].textContent===display,"bar total");
       check(cells[3].textContent===g.filter(r=>r.passed).length+"/"+g.length,"pass count");
      });
      layout()
     }
     by("only").click();
     check(document.querySelectorAll("#heat .heat").length===new Set(rs.filter(r=>!r.passed||r.retries).map(r=>r.task)).size,"filter");
     layout();
     by("only").click();
     by("heat").querySelector("button").click();
     check(rs.some(r=>r.job===Number(by("jobs").value)),"wrong drill-down")
    }
    set("model",0);set("subset",0);set("metric",0);
    let index=0;
    for(let j=0;j<144;j++){
     set("jobs",j);
     const r=rows[j],steps=Array.from(document.querySelectorAll(".attempt"));
     check(steps.length===r.turns,"step count");
     check(document.querySelectorAll('.cell[aria-current="true"]').length===1,"highlight");
     steps.forEach((e,i)=>{
      const a=data.trace[r.job][i],details=e.querySelector(".prompt");details.open=true;
      check(e.querySelector(".reply").textContent===replies[index++],"reply");
      check(details.querySelector("pre").textContent===a.prompt.join("\n\n"),"prompt");
      if(a.diff!==null)check(e.querySelector(".diff").textContent===a.diff+"\n","diff")
     });
     layout();
     for(let k=0;k<3;k++){
      by("switches").children[k].click();
      const other=rows[by("jobs").selectedIndex];
      check(other.id===r.id&&other.arm===["full","trim","literal"][k],"wrong match")
     }
    }
    check(index===replies.length,"missing attempts");
    return n
   },{rows:summary.rows,replies});
   if(errors.length)throw Error(errors.join(" "));
   await page.reload({timeout:90000});await page.evaluate(()=>scrollTo(0,0));
   await page.screenshot({path:"runs/edits/report-"+width+".png",fullPage:true,timeout:90000});
   console.log(width,n);
   await page.close()
  }
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
