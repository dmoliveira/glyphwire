// Inspect the entire offline dashboard in Chromium without a network connection.
const {chromium} = require("playwright");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const fs = require("node:fs");
async function main(){
  fs.mkdirSync("runs/upstream",{recursive:true});
  const browser=await chromium.launch({headless:true});
  try {
    for(const width of [360,768,1220]){
      const page=await browser.newPage({offline:true,viewport:{width,height:960}});
      const errors=[];
      page.on("pageerror",e=>errors.push(e.message));
      await page.goto(pathToFileURL(path.resolve("results/upstream/index.html")).href);
      const n=await page.evaluate(()=>{
        let count=0;
        const get=id=>document.getElementById(id);
        function check(){
          const text=document.querySelector("main").textContent;
          if(document.documentElement.scrollWidth>innerWidth||/undefined|Infinity/.test(text))throw Error("overflow or missing value at "+count);
          count++;
        }
        function set(id,i){get(id).selectedIndex=i;get(id).dispatchEvent(new Event("change"))}
        if(get("tokens").textContent!=="35.9%"||get("full").textContent!=="39/40"||get("short").textContent!=="39/40"||!get("flags").textContent.includes("8/16"))throw Error("default totals");
        for(let b=0;b<3;b++) for(let m=0;m<3;m++) for(let a=0;a<7;a++){
          set("block",b);set("model",m);set("metric",a);check();
          const bars=[...get("bars").children];
          if(bars.length!==(b===1?4:2)||get("grid").children.length!==11)throw Error("missing data");
          const rows=data.rows.filter(r=>(b===0||r.block===b)&&(m===0||r.model===get("model").value));
          const sum=(arm,k)=>rows.filter(r=>r.arm===arm).reduce((s,r)=>s+Number(r[k]),0);
          const k=get("metric").value;
          for (const bar of bars){
            const key=Object.keys(labels).find(t=>labels[t]===bar.firstChild.textContent);
            if(!key||bar.lastChild.textContent!==format(sum(key,k),k))throw Error("chart drift");
          }
          if(get("tokens").textContent!==pct(sum("whole","tokens"),sum("body","tokens")))throw Error("token drift");
        }
        for (const [i,cost,calls,passed] of [[0,"16,729","41","40/40"],[1,"24,848","41","40/40"],[2,"15,752","40","39/40"],[3,"24,576","40","39/40"]]){
          set("policy",i);check();
          if(get("cost").textContent!==cost||get("calls").textContent!==calls||get("success").textContent!==passed) throw Error("retry accounting");
        }
        document.querySelector("details").open=true;
        for(let t=0;t<10;t++) for(let m=0;m<2;m++) for(let b=0;b<2;b++){
          set("agent",m);set("issue",t);set("which",b);
          for(let a=0;a<(b===0?4:2);a++){
            set("arm",a);check();
            const r=data.rows.find(x=>x.block===b+1&&x.task===get("issue").value&&x.model===get("agent").value&&x.arm===get("arm").value);
            if(get("prompt").textContent!==r.prompt||get("reply").textContent!==r.reply||!get("diff").textContent.includes("+"))throw Error("patch missing");
          }
        }
        set("block",0);set("model",0);
        get("grid").children[5].querySelector("button").click();
        if(get("issue").value!=="integer"||!get("verdict").textContent.includes("NaN"))throw Error("switch missing");
        return count;
      });
      if(errors.length)throw Error(errors.join(", "));
      await page.reload();
      await page.screenshot({path:"runs/upstream/view-"+width+".png",fullPage:true});
      console.log(width,n);
      await page.close();
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
