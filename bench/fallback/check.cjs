// Exercise every dashboard filter combination and all recorded attempts offline.
const {chromium}=require("playwright");
const fs=require("node:fs"),path=require("node:path");
const {pathToFileURL}=require("node:url");
async function main(){
  fs.mkdirSync("runs/fallback",{recursive:true});
  const folder="results/fallback/";
  const summary=JSON.parse(fs.readFileSync(folder+"summary.json"));
  const audit=JSON.parse(fs.readFileSync(folder+"audit.json"));
  const browser=await chromium.launch({headless:true});
  try{
    for(const width of [360,768,1220]){
      const page=await browser.newPage({offline:true,viewport:{width,height:920}});
      const errors=[];
      page.on("pageerror",e=>errors.push(e.message));
      await page.goto(pathToFileURL(path.resolve(folder+"index.html")).href);
      const states=await page.evaluate(({totals,requests})=>{
        let n=0;
        const by=id=>document.getElementById(id);
        function verify(ok,message){if(!ok)throw Error(message+" at state "+n)}
        function state(){
          verify(document.documentElement.scrollWidth<=innerWidth,"page overflow");
          // The original source includes “Version part undefined”. Verify raw code against its archive below.
          const numbers=[...document.querySelectorAll(".stats,.bar,.flags,.measure,.heat,.heroMetrics")].map(e=>e.textContent).join(" ");
          verify(!/undefined|NaN%|Infinity/.test(numbers),"broken value");
          const story=["paired","retries","escaped"].map(id=>by(id).textContent).join(" ");
          verify(!/\b1 (pairs|passing repairs|retries|jobs|passes)\b/.test(story),"singular count");
          n++;
        }
        function set(id,i){by(id).selectedIndex=i;by(id).dispatchEvent(new Event("change"))}
        verify(by("requests").textContent===String(requests),"call count");
        verify(by("job").value==="82"&&by("attempts").textContent.includes("count=-1"),"negative count");
        verify(by("parser").textContent.includes("864-token retry"),"parser replay");
        verify(by("paired").textContent.endsWith("in 1 pair."),"extra turn");
        by("syntax").click();
        verify(by("job").value==="18"&&by("attempts").children.length===2,"format retry");
        for(const arm of ["full","short"]){
          verify(by(arm).textContent===totals[arm].passed+"/"+totals[arm].n,"pass totals");
        }
        for(let b=0;b<3;b++)for(let m=0;m<3;m++)for(let a=0;a<3;a++){
          set("block",b);set("model",m);set("subset",a);
          const rows=data.rows.filter(r=>(!b||r.block===b)&&(!m||r.model===by("model").value)&&(!a||r.changed===(a===1)));
          const sum=(arm,k)=>rows.reduce((s,r)=>s+(r.first===arm?Number(r[k]):0),0);
          for(let i=0;i<8;i++){
            set("metric",i);
            const k=by("metric").value;
            verify(by("bars").children.length===2,"missing bars");
            verify(by("grid").children.length===[13,11,3][a],"issue count");
            const pct=(100*(1-sum("short","tokens")/sum("full","tokens"))).toFixed(1)+"%";
            verify(by("tokens").textContent===pct,"token accounting");
            ["full","short"].forEach((arm,j)=>{
              const v=sum(arm,k);
              const rendered=["generation","gate","elapsed"].includes(k)?v.toFixed(1)+" s":v.toLocaleString("en-US");
              verify(by("bars").children[j].lastChild.textContent===rendered,"metric drift");
              verify(by(arm).textContent===sum(arm,"passed")+"/"+rows.length/2,"scores");
            });
            state();
          }
        }
        let observed=0;
        for(let j=0;j<96;j++){
          set("job",j);
          const steps=[...document.querySelectorAll(".step")];
          verify(steps.length===data.rows[j].retries+1,"retry lost");
          steps.forEach((box,i)=>{
            box.querySelector("details").open=true;
            const attempt=data.details[j+1][i];
            verify(box.querySelector("details pre:last-child").textContent===attempt.reply,"answer lost");
            verify(box.querySelector("details pre").textContent===data.tasks[attempt.task].prompts[attempt.view],"source drift");
            verify(box.querySelector("pre").textContent.trimEnd()===(attempt.diff||attempt.reply).trimEnd(),"diff drift");
            observed++;
          });
          state();
          by("other").click();
          verify(data.rows[j].id===data.rows[by("job").selectedIndex].id&&by("job").selectedIndex!==j,"unmatched button");
        }
        verify(observed===requests,"request drift");
        by("grid").querySelector("button").click();
        verify(!data.rows[by("job").selectedIndex].changed,"control drilldown");
        verify(by("compare").children.length===4,"missing feedback");
        return n;
      },{totals:summary.totals,requests:audit.requests});
      if(errors.length)throw Error(errors.join(" "));
      await page.reload();
      await page.evaluate(()=>scrollTo(0,0));
      await page.screenshot({path:"runs/fallback/report-"+width+".png",fullPage:true});
      console.log(width,states);
      await page.close()
    }
  }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
