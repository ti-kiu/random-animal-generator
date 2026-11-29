import fs from "node:fs";
import path from "node:path";
import puppeteer from "puppeteer-core";

const root = path.resolve("/workspace/random-animal-generator/site/screenshots");
fs.mkdirSync(root, { recursive: true });
const base = process.env.PREVIEW_URL || "http://127.0.0.1:8080";
const chrome = process.env.CHROME || "google-chrome-stable";

const browser = await puppeteer.launch({
  executablePath: chrome,
  headless: true,
  args: ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"],
  defaultViewport: { width: 1280, height: 800, deviceScaleFactor: 1 },
});

async function shot(page, name) {
  const dest = path.join(root, name);
  await page.screenshot({ path: dest, type: "png" });
  console.log("wrote", dest);
}

async function shotFull(page, name) {
  const dest = path.join(root, name);
  await page.screenshot({ path: dest, type: "png", fullPage: true });
  console.log("wrote", dest);
}

const desktop = await browser.newPage();
await desktop.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });

await desktop.goto(`${base}/`, { waitUntil: "networkidle0" });
await desktop.waitForSelector("#result-art");
await shot(desktop, "homepage-desktop-default.png");
await shotFull(desktop, "homepage-desktop-default-full.png");

await desktop.goto(`${base}/?view=wheel`, { waitUntil: "networkidle0" });
await desktop.waitForSelector("body.view-wheel #result-art");
await shot(desktop, "homepage-desktop-wheel.png");

await desktop.goto(`${base}/privacy`, { waitUntil: "networkidle0" });
await shot(desktop, "legal-privacy.png");
await desktop.goto(`${base}/terms`, { waitUntil: "networkidle0" });
await shot(desktop, "legal-terms.png");

// Save success state
await desktop.goto(`${base}/`, { waitUntil: "networkidle0" });
await desktop.waitForSelector("#btn-save");
await desktop.click("#btn-save");
await desktop.waitForSelector(".status.is-success");
await shot(desktop, "states-save-success.png");

const mobile = await browser.newPage();
await mobile.setViewport({ width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await mobile.goto(`${base}/`, { waitUntil: "networkidle0" });
await mobile.addStyleTag({content: ".keyboard-hint{display:none !important}"});
await mobile.waitForSelector("#result-art");
await shot(mobile, "homepage-mobile-default.png");
await shotFull(mobile, "homepage-mobile-full.png");

// Card actions: scroll so Save/Share are visible above the sticky CTA
await mobile.evaluate(() => {
  const actions = document.getElementById("result-actions");
  if (actions) actions.scrollIntoView({ block: "center" });
});
await new Promise((r) => setTimeout(r, 200));
await shot(mobile, "homepage-mobile-card-actions.png");

// Scroll so the default header would have left, proving sticky Card/Wheel
await mobile.evaluate(() => window.scrollTo(0, 900));
await new Promise((r) => setTimeout(r, 200));
await shot(mobile, "homepage-mobile-sticky-cta.png");

await mobile.goto(`${base}/?view=wheel`, { waitUntil: "networkidle0" });
await mobile.addStyleTag({content: ".keyboard-hint{display:none !important}"});
await mobile.waitForSelector("body.view-wheel");
await shot(mobile, "homepage-mobile-wheel.png");

await browser.close();
console.log("screenshots done");
