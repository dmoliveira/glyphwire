// Optional re-export from the checked-in HTML cards using Playwright and Chromium.
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

async function exportCards() {
  const sequence = ["agents", "paths", "columns", "contracts", "imports", "focused", "dispatch", "unique-binding", "operation-coverage", "mixed", "vocabulary", "routing", "discovery", "shared-evidence", "verification", "name-transfer", "relay", "finish-line", "upstream", "fallback", "edits", "workflow22", "routing23", "shape24", "options25", "receipt26", "recovery27", "guard28", "typed29"];
  const end = sequence.indexOf(process.argv[2] || "contracts");
  if (end < 3) throw Error("Unknown study");
  const studies = sequence.slice(0, end + 1);
  const folder = "results/" + studies.at(-1);
  const cards = studies.map(
    name => fs.readFileSync("results/" + name + "/card.html", "utf8")
  );
  const pdf = { printBackground: true, preferCSSPageSize: true, tagged: true };
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 1500 } });
    const names = studies.at(-1) === "relay" ? ["card", "handoff"] : ["card"];
    for (const name of names) {
      await page.goto(pathToFileURL(path.resolve(folder, name + ".html")).href);
      const fits = await page.evaluate(() => {
        const footer = document.querySelector("footer").getBoundingClientRect();
        const note = document.querySelector(".note").getBoundingClientRect();
        return document.documentElement.scrollWidth <= 1200 &&
          document.documentElement.scrollHeight <= 1500 && footer.top - note.bottom >= 12;
      });
      if (!fits) throw Error("Review the card layout before export");
      await page.screenshot({ path: folder + "/" + name + ".png" });
      await page.pdf({ ...pdf, path: folder + "/" + name + ".pdf" });
    }
    const pages = cards.map(card => card.match(/<main>[\s\S]*?<\/main>/)[0]);
    const book = await browser.newPage({ viewport: { width: 1200, height: 1500 } });
    await book.setContent(cards[0].split("<main>")[0] +
      "<style>main+main{break-before:page}</style>" + pages.join("") + "</html>");
    await book.pdf({ ...pdf, path: folder + "/glyphwire-studies.pdf" });
  } finally {
    await browser.close();
  }
}

exportCards().catch(error => { console.error(error); process.exitCode = 1; });
