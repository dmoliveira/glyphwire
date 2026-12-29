// Regenerate original diagrams, social graphics, and the same eleven pages as a tagged PDF.
const {chromium}=require("playwright");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const assert=require("node:assert/strict");
const open=f=>pathToFileURL(path.resolve(f)).href;
(async()=>{
  const browser=await chromium.launch({headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1680,height:1150},deviceScaleFactor:1});
    const errors=[];
    page.on("pageerror",e=>errors.push(String(e)));
    await page.route(/^https?:/,route=>{errors.push(route.request().url());return route.abort()});
    fs.mkdirSync("docs/assets",{recursive:true});
    fs.mkdirSync("dist/slides",{recursive:true});
    await page.goto(open("bench/share/art.html"));
    for(const key of ["banner","social"]){
      await page.locator("#"+key).screenshot({path:"docs/assets/"+key+".png"});
    }
    await page.goto(open("docs/share/index.html"));
    const $=s=>page.locator(s);
    assert.equal(await $(".page").count(),11);
    assert.equal(await $(".points i").count(),80);
    assert.equal(await $(".points .bad").count(),8);
    assert.equal(await $(".points .gain").count(),8);
    assert.equal(await $(".mini-row").count(),11);
    assert.equal(await $("#post").inputValue(),fs.readFileSync("docs/share/linkedin.txt","utf8"));
    await page.emulateMedia({media:"print"});
    await page.setViewportSize({width:1080,height:1350});
    await page.evaluate(()=>document.fonts.ready);
    const geometry=await $(".page").evaluateAll(pages=>pages.map(el=>{
      const box=el.getBoundingClientRect(),bottom=el.querySelector(".foot").getBoundingClientRect();
      const end=el.querySelector(".sheet-body").getBoundingClientRect();
      return {size:[box.width,box.height],gap:Math.floor(bottom.top-end.bottom),
        clearance:Math.floor(box.bottom-bottom.bottom),extra:el.scrollWidth-el.clientWidth};
    }));
    console.log("PDF whitespace",geometry.map(g=>[g.gap,g.clearance,g.extra]));
    await page.pdf({path:"docs/share/glyphwire-linkedin.pdf",preferCSSPageSize:true,printBackground:true,tagged:true,outline:true});
    for(let i=0;i<11;i++){
      await $(".page").nth(i).screenshot({path:"dist/slides/glyphwire-"+String(i+1).padStart(2,"0")+".png"});
    }
    await page.emulateMedia({media:"screen"});
    await page.evaluate(()=>scrollTo(0,0));
    await page.keyboard.press("ArrowRight");
    assert.equal(await $("#counter").innerText(),"2 / 11");
    await $("#prev").click();
    assert.equal(await $("#counter").innerText(),"1 / 11");
    assert.equal(await $("#prev").isDisabled(),true);
    for(const width of [1440,1024,820,745,490,390,320]){
      await page.setViewportSize({width,height:930});
      await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth);
      assert.ok(overflow<=0,width+" overflow "+overflow);
      if(process.env.GLYPHWIRE_QA&&(width===1440||width===390))await page.screenshot({path:".local/share-"+width+".png"});
    }
    await $("#progress button").last().click();
    assert.equal(await $("#counter").innerText(),"11 / 11");
    assert.equal(await $("#next").isDisabled(),true);
    assert.deepEqual(errors,[]);
    for(const g of geometry) {
      assert.deepEqual(g.size,[1080,1350]);
      assert.ok(g.clearance>=55 && g.gap>=15 && !g.extra,"Overflow "+JSON.stringify(g));
    }
    console.log("Eleven portrait slides, two banners, print and keyboard verified");
  }finally{
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1});
