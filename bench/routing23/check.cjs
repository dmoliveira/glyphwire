const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ offline: true });
    page.on("pageerror", error => { throw error; });
    for (const width of [360, 768, 1220]) {
      await page.setViewportSize({ width, height: 850 });
      await page.goto(pathToFileURL("results/routing23/index.html").href);
      for (const mode of ["single", "joint"]) {
        await page.selectOption("#mode", mode);
        const groups = await page.locator("#group option").evaluateAll(os => os.map(o => o.value));
        for (const group of groups) {
          await page.selectOption("#group", group);
          for (const model of ["", "gpt-6-luna", "gpt-6.1-terra"]) {
            await page.selectOption("#model", model);
            const ok = await page.evaluate(() => {
              document.querySelectorAll("details").forEach(x => x.open = true);
              return document.documentElement.scrollWidth <= innerWidth &&
                document.querySelectorAll("#chart i").length === 3 &&
                document.querySelectorAll("article").length >= 2 &&
                document.querySelector("#pair").value;
            });
            if (!ok) throw Error([width, mode, group, model].join("/"));
          }
        }
      }
      console.log(width, "passed");
    }
  } finally {
    await browser.close();
  }
})();
