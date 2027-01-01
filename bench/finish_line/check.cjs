// Run offline in Chromium. Verify every selector combination and every recorded diff.
const {chromium} = require("playwright");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
async function main(){
  const browser=await chromium.launch({headless:true});
  try {
    for(const width of [360,768,1220]){
      const page=await browser.newPage({offline:true,viewport:{width,height:960}});
      const errors=[];
      page.on("pageerror",e=>errors.push(e.message));
      await page.goto(pathToFileURL(path.resolve("results/finish-line/index.html")).href);
      const n=await page.evaluate(()=>{
        let count=0;
        const get=id=>document.getElementById(id);
        function check(){
          const text=document.querySelector("main").textContent;
          if(document.documentElement.scrollWidth>innerWidth||/NaN|undefined|Infinity/.test(text))throw Error("overflow or missing value");
          count++;
        }
        function set(id,i){get(id).selectedIndex=i;get(id).dispatchEvent(new Event("change"))}
        for(let b=0;b<3;b++) for(let m=0;m<3;m++) for(let a=0;a<5;a++){
          set("block",b);set("model",m);set("metric",a);check();
          if(get("bars").children.length!==(b===1?4:2)||get("grid").children.length!==9)throw Error("missing data");
          const rows=data.rows.filter(r=>(b===0||r.rep===b-1)&&(m===0||r.model===models[m-1]));
          const sum=(arm,k)=>rows.filter(r=>r.arm===arm).reduce((s,r)=>s+r[k],0);
          if(get("tokens").textContent!==pct(sum("rows","tokens"),sum("both","tokens")))throw Error("token drift");
          if(get("time").textContent!==pct(sum("rows","seconds"),sum("both","seconds")))throw Error("time drift");
        }
        for(let t=0;t<8;t++) for(let m=0;m<2;m++) for(let b=0;b<2;b++){
          set("agent",m);set("issue",t);set("which",b);check();
          const expected=get("issue").value.split("+").length*2;
          if(get("edits").querySelectorAll(".good").length!==expected)throw Error("diff missing");
        }
        return count;
      });
      if(errors.length)throw Error(errors.join(", "));
      await page.reload();
      await page.screenshot({path:"runs/finish-line/view-"+width+".png",fullPage:true});
      console.log(width,n);
      await page.close();
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
