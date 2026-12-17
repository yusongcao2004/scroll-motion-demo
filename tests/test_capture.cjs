const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const { mkdtemp, readFile, readdir, rmdir, unlink, writeFile } = require("node:fs/promises");
const { tmpdir } = require("node:os");
const path = require("node:path");
const { captureScene } = require("../tools/capture.cjs");

// Supply the computed styles a browser would return at three scroll positions.
function capture(directory, number, transform, resting = ["none", "1"]) {
  let y, reduced;
  const page = {
    evaluate: (_, offset) => { y = offset; },
    emulateMedia: ({ reducedMotion }) => { reduced = reducedMotion === "reduce"; },
    screenshot: () => Buffer.from("sample image"),
  };
  const subject = {
    count: () => 1,
    evaluate: () => ({
      y, visible: true, animations: reduced ? 0 : 1,
      appearance: reduced ? resting : [transform(y), String(y / 10)],
    }),
  };
  const scene = { evaluate: () => [1, 2, 3], locator: () => subject };
  return captureScene(page, scene, number, directory);
}

async function main() {
  const directory = await mkdtemp(path.join(tmpdir(), "scroll capture "));
  try {
    const empty = spawnSync(process.execPath, [require.resolve("../tools/capture.cjs"), ""],
      { cwd: directory, encoding: "utf8" });
    assert.equal(empty.status, 1);
    assert.match(empty.stderr, /usage:/);

    const slide = (y) => `matrix(1, 0, 0, 1, ${y}, 0)`;
    await assert.rejects(capture(directory, 1, () => "none"), /did not transform/);
    await assert.rejects(capture(directory, 2, slide, ["matrix(0, 1, -1, 0, 0, 0)", "1"]), /resting pose/);
    await assert.rejects(capture(directory, 3, slide, ["none", "0.5"]), /resting pose/);
    await capture(directory, 4, slide);

    const previous = path.join(directory, "scene-4-down.png");
    await writeFile(previous, "previous capture");
    await assert.rejects(capture(directory, 4, slide), { code: "EEXIST" });
    assert.equal(await readFile(previous, "utf8"), "previous capture");
    console.log("PASS: capture rejects invalid poses, empty paths and existing images");
  } finally {
    for (const name of await readdir(directory)) await unlink(path.join(directory, name));
    await rmdir(directory);
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
