const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ offline: true });
    page.on("pageerror", error => { throw error; });
    for (const width of [360, 768, 1220]) {
      await page.setViewportSize({ width, height: 850 });
      await page.goto(pathToFileURL("results/receipt26/index.html").href);
      for (const id of ["model", "measure", "project", "pair"]) {
        const values = await page.locator("#" + id + " option").evaluateAll(os => os.map(o => o.value));
        for (const value of values) {
          await page.selectOption("#" + id, value);
          const ok = await page.evaluate(() => {
            document.querySelectorAll("details").forEach(x => x.open = true);
            return document.documentElement.scrollWidth <= innerWidth &&
              document.querySelectorAll("#chart .strip").length === 4 &&
              document.querySelectorAll("article").length === 4 &&
              document.querySelector("#pair").value &&
              document.querySelector("#source").textContent.length > 0;
          });
          if (!ok) throw Error([width, id, value].join("/"));
        }
        await page.selectOption("#" + id, values[0]);
      }
      console.log(width, "passed");
    }
  } finally {
    await browser.close();
  }
})();
