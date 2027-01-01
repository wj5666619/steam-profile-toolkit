// Run with node tests/workshop_skin.mjs from the source directory, using the website's Playwright install.
// This fixture renders only the selection screen. All browser routes are offline.
import { createRequire } from "node:module";
const { chromium } = createRequire(
  new URL("../../../web/package.json", import.meta.url),
)("playwright");
import { readFileSync as read } from "node:fs";
import assert from "node:assert/strict";
const dir = "data/resource/",
  plugin = dir + "extension/steam-gif-uploader/";
const b = await chromium.launch({ channel: "msedge", headless: true });
try {
  const p = await b.newPage({
    locale: "zh-CN",
    viewport: { width: 1366, height: 860 },
  });
  p.setDefaultTimeout(3500);
  p.on("pageerror", (e) => console.log("ERR", e.message));
  await p.route("**/*", (r) =>
    r.fulfill({
      contentType: "text/html",
      body: "<!doctype html><body></body>",
    }),
  );
  await p.goto("http://localhost/?steamprofile_video=workshop");
  await p.addScriptTag({ path: plugin + "video-image.js" });
  const source = read(plugin + "video-ui.js", "utf8").replace(
    "checkConnection(); loadAssets();",
    "clearInterval(accountTimer);$('account').textContent='Uploading to wj5666619 · files will be public and visible to everyone';$('connection').dataset.connected='true';update();",
  );
  await p.addScriptTag({ content: source });
  await p.addScriptTag({ path: dir + "workshop-skin.js" });
  await p.waitForSelector(".neko-strip");
  await p.screenshot({ path: "build/workshop-empty.png" });
  const files = await p.evaluate(() =>
    Array.from({ length: 5 }, (_, i) => {
      const c = document.createElement("canvas");
      c.width = 150;
      c.height = 449;
      const ctx = c.getContext("2d");
      const grad = ctx.createLinearGradient(0, 0, 0, 449);
      ["#233574", "#8b7ac4", "#faac9e", "#223566"].forEach((col, j) =>
        grad.addColorStop(j / 3, col),
      );
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 150, 449);
      ctx.translate(-i * 150, 0);
      ctx.fillStyle = "#ffeac3";
      ctx.beginPath();
      ctx.arc(520, 140, 62, 0, 2 * Math.PI);
      ctx.fill();
      for (let j = 0; j < 3; j++) {
        ctx.fillStyle = ["#545287", "#343864", "#111f3c"][j];
        ctx.beginPath();
        ctx.moveTo(0, 449);
        for (let x = 0; x <= 750; x += 10)
          ctx.lineTo(
            x,
            208 +
              48 * j +
              Math.sin(x / 70 + j) * 36 +
              Math.cos(x / 29 - j) * 14 +
              Math.cos(x) * 4,
          );
        ctx.lineTo(750, 449);
        ctx.fill();
      }
      return c.toDataURL().split(",")[1];
    }),
  );
  await p
    .locator("#files")
    .setInputFiles(
      files
        .map((f, i) => ({
          name: "Workshop_0" + (i + 1) + ".png",
          mimeType: "image/png",
          buffer: Buffer.from(f, "base64"),
        }))
        .reverse(),
    );
  await p.waitForSelector(".neko-slot:nth-child(5) img");
  assert.equal(await p.innerText("#fileCount"), "5 / 5");
  assert.equal(
    await p.locator(".neko-slot img").first().getAttribute("alt"),
    "Workshop_01.png",
  );
  assert.equal(await p.locator(".neko-slot img").count(), 5);
  assert.ok(await p.locator("#upload").isDisabled());
  await p.screenshot({ path: "build/workshop-files.png" });
  await p
    .locator("#list .file")
    .first()
    .evaluate((el) => {
      el.dataset.state = "active";
      el.querySelector(".stage").textContent = "Sending file to Steam…";
    });
  assert.equal(
    await p.locator(".neko-slot").first().getAttribute("data-state"),
    "active",
  );
  await p.locator(".remove").first().click();
  await p.waitForFunction(
    () =>
      document
        .querySelector("#sp-video-uploader")
        .shadowRoot.querySelector("#fileCount").textContent === "4 / 5",
  );
  assert.equal(await p.innerText("#fileCount"), "4 / 5");
  await p.click("#langButton");
  await p.click("[data-lang=en]");
  assert.match(await p.innerText("h1"), /Workshop/);
  await p.click("#langButton");
  await p.click("[data-lang=zh]");
  assert.equal(await p.innerText("h1"), "上传到创意工坊");
  for (const width of [320, 390, 760, 1024]) {
    await p.setViewportSize({ width, height: 850 });
    assert.equal(
      await p
        .locator("#sp-video-uploader")
        .evaluate((e) => e.scrollWidth - e.clientWidth),
      0,
    );
  }
  await p.setViewportSize({ width: 1366, height: 860 });
  await p.locator("#success").evaluate((el) => {
    el.hidden = false;
  });
  assert.ok(await p.locator("#showcases").isVisible());
  assert.ok(await p.locator("#upload").isHidden());
  await p.locator("#success").evaluate((el) => {
    el.hidden = true;
  });
  await p.locator("#recovery").evaluate((el) => {
    el.hidden = false;
  });
  assert.ok(await p.locator("#recheck").isVisible());
  console.log("Workshop skin offline checks passed");
} finally {
  await b.close();
}
