// Optional offline dashboard audit. Playwright must be installed locally.
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const path = require("node:path");

async function check() {
  const browser = await chromium.launch();
  try {
    for (const width of [360, 768, 1220]) {
      const page = await browser.newPage({ viewport: { width, height: 920 }, offline: true });
      const errors = [];
      page.on("pageerror", e => errors.push(e.message));
      await page.goto(pathToFileURL(path.resolve("results/relay/index.html")).href);
      if (errors.length) throw Error(errors.join(", "));
      const count = await page.evaluate(() => {
        let n = 0;
        const field = id => document.getElementById(id);
        const select = (id, i) => {
          field(id).selectedIndex = i;
          field(id).dispatchEvent(new Event("change"));
        };
        function validate() {
          if (document.documentElement.scrollWidth > innerWidth ||
              /NaN|undefined|Infinity/.test(document.body.innerText) ||
              !field("reply").textContent || !field("wiresummary").textContent ||
              field("agent").children.length !== (field("trial").value === "validation" ? 2 : 3) ||
              field("sessions").textContent !== "212") throw Error(JSON.stringify({n, width:document.documentElement.scrollWidth,expected:innerWidth,reply:field("reply").textContent,summary:field("wiresummary").textContent,sessions:field("sessions").textContent,count:field("agent").children.length,wide:[...document.querySelectorAll("*")].filter(e=>e.scrollWidth>innerWidth).map(e=>[e.tagName,e.id,e.className])}));
          n++;
        }
        function sweep(ids) {
          if (!ids.length) return validate();
          const [id,...rest] = ids;
          for(let i=0; i<field(id).options.length; i++){
            select(id, i);
            sweep(rest);
          }
        }
        document.querySelectorAll("details").forEach(d => d.open=true);
        sweep(["trial","subset","metric"]);
        sweep(["mode","case","who"]);
        sweep(["phase"]);
        sweep(["stage","direction","cost"]);
        sweep(["project","viewcost"]);
        sweep(["workload","reuse","wirecost"]);
        return n;
      });
      if (errors.length) throw Error(errors.join(", "));
      console.log(width, count);
      await page.close();
    }
  } finally {
    await browser.close();
  }
}
check().catch(e => { console.error(e); process.exitCode = 1; });
