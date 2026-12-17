const assert = require("node:assert/strict");
const { mkdir, writeFile } = require("node:fs/promises");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

function findChromium() {
  for (const name of ["playwright", "playwright-core"]) {
    let entry;
    try {
      entry = require.resolve(name);
    } catch (error) {
      if (error.code === "MODULE_NOT_FOUND") continue;
      throw error;
    }
    return require(entry).chromium;
  }
}

async function sample(page, subject, offset) {
  await page.evaluate(async (y) => {
    window.scrollTo({ top: y, behavior: "instant" });
    for (let frame = 0; frame < 3; frame++) {
      await new Promise((resolve) => requestAnimationFrame(resolve));
    }
  }, offset);
  const state = await subject.evaluate((element) => {
    const style = getComputedStyle(element);
    const box = element.getBoundingClientRect();
    return {
      y: scrollY,
      appearance: [style.transform, style.opacity],
      animations: element.getAnimations().length,
      visible: style.visibility === "visible" && Number(style.opacity) > 0 &&
        box.width > 0 && box.height > 0 && box.bottom > 0 && box.top < innerHeight &&
        box.right > 0 && box.left < innerWidth,
    };
  });
  assert.equal(state.y, offset, "requested scroll offset was unreachable");
  return state;
}

async function captureScene(page, scene, number, directory) {
  const subject = scene.locator("[data-subject]");
  assert.equal(await subject.count(), 1, "each scene needs one subject");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  const [low, middle, high] = await scene.evaluate((element) => {
    const box = element.getBoundingClientRect();
    const top = box.top + scrollY;
    const limit = document.scrollingElement.scrollHeight - innerHeight;
    return [0.3, 0.5, 0.7].map((fraction) => {
      const offset = Math.round(top + fraction * box.height - innerHeight / 2);
      return Math.max(0, Math.min(offset, limit));
    });
  });
  assert.ok(low < middle && middle < high, "scene needs room to scroll in both directions");
  const screenshot = async (label) => {
    const bytes = await page.screenshot({ type: "png" });
    await writeFile(path.join(directory, `scene-${number}-${label}.png`), bytes, { flag: "wx" });
    return bytes;
  };

  const start = await sample(page, subject, low);
  const down = await sample(page, subject, middle);
  assert.ok(down.visible && down.animations > 0, "animated subject missing at midpoint");
  const downImage = await screenshot("down");
  const end = await sample(page, subject, high);
  assert.notEqual(start.appearance[0], end.appearance[0], "scrolling did not transform the subject");
  const up = await sample(page, subject, middle);
  const upImage = await screenshot("up");
  assert.deepEqual(up, down, "direction changed the subject at the same offset");
  assert.ok(upImage.equals(downImage), "direction changed the screenshot at the same offset");

  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const y of [low, middle, high]) {
    const current = await sample(page, subject, y);
    assert.deepEqual(current.appearance, ["none", "1"], "reduced subject is not in its resting pose");
    assert.equal(current.animations, 0, "reduced animation is active");
    if (y === middle) {
      assert.ok(current.visible, "reduced subject missing at midpoint");
      await screenshot("reduced");
    }
  }
  return middle;
}

async function main() {
  if (process.argv.length !== 3 || !process.argv[2]) {
    throw new Error("usage: node tools/capture.cjs OUTPUT_DIRECTORY");
  }
  const chromium = findChromium();
  if (!chromium) return console.log("SKIP: Playwright is unavailable");
  let browser;
  try {
    browser = await chromium.launch({ timeout: 10000 });
  } catch (error) {
    if (error.message.includes("Executable doesn't exist")) {
      return console.log("SKIP: Playwright Chromium is unavailable");
    }
    if (/bootstrap_check_in[^\n]*MachPortRendezvousServer[^\n]*Permission denied/.test(error.message)) {
      return console.log("SKIP: macOS sandbox denied Chromium startup");
    }
    throw error;
  }
  try {
    const page = await browser.newPage({ viewport: { width: 1100, height: 720 } });
    page.setDefaultTimeout(5000);
    await page.route(/^https?:/, (route) => route.abort());
    await page.goto(pathToFileURL(path.resolve(__dirname, "../index.html")).href);
    if (!await page.evaluate(() => CSS.supports("animation-timeline", "view()"))) {
      return console.log("SKIP: Chromium lacks CSS view timelines");
    }
    const scenes = page.locator("[data-scene]");
    assert.equal(await scenes.count(), 2, "expected two scenes");
    const output = path.resolve(process.argv[2]);
    await mkdir(output, { recursive: true });
    for (let i = 0; i < 2; i++) {
      const middle = await captureScene(page, scenes.nth(i), i + 1, output);
      console.log(`PASS: scene ${i + 1}, both directions matched at ${middle}px`);
    }
  } finally {
    await browser.close();
  }
}

if (require.main === module) {
  const deadline = setTimeout(() => {
    console.error("FAIL: capture exceeded 90 seconds");
    process.exit(1);
  }, 90000);

  main().catch((error) => {
    console.error(`FAIL: ${error.message}`);
    process.exitCode = 1;
  }).finally(() => clearTimeout(deadline));
}

module.exports = { captureScene };
