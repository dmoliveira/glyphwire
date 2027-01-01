// Optional re-export from the checked-in HTML cards using Playwright and Chromium.
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

async function exportCards() {
  const studies = ["agents", "paths", "columns", "contracts"];
  if (["imports", "focused", "dispatch"].includes(process.argv[2])) studies.push("imports");
  if (["focused", "dispatch"].includes(process.argv[2])) studies.push("focused");
  if (process.argv[2] === "dispatch") studies.push("dispatch");
  const folder = "results/" + studies.at(-1);
  const cards = studies.map(
    name => fs.readFileSync("results/" + name + "/card.html", "utf8")
  );
  const pdf = { printBackground: true, preferCSSPageSize: true, tagged: true };
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1200, height: 1500 } });
    await page.goto(pathToFileURL(path.resolve(folder, "card.html")).href);
    const fits = await page.evaluate(() => {
      const footer = document.querySelector("footer").getBoundingClientRect();
      const note = document.querySelector(".note").getBoundingClientRect();
      return document.documentElement.scrollWidth <= 1200 &&
        document.documentElement.scrollHeight <= 1500 && footer.top - note.bottom >= 12;
    });
    if (!fits) throw Error("Review the card layout before export");
    await page.screenshot({ path: folder + "/card.png" });
    await page.pdf({ ...pdf, path: folder + "/card.pdf" });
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
