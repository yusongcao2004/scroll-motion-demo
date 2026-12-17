# Scroll motion demo

English · [简体中文](README.zh-CN.md) · [Deutsch](README.de.md)

I open `index.html` directly in a browser and scroll down, then back up. The page has two landmarks to follow at the same scroll position. A red dot turns around a ring, and three tiles slide and tilt across a ruled line. Both animations use CSS view timelines. The base layout draws the resting shapes, and the reduced motion stylesheet keeps the dot at the top and the tiles upright in the center.

## Run the checks

From the repository folder, I run this with a POSIX shell and Python 3.9 or later. I can set `PYTHON` to the path of a different Python 3 interpreter.

```sh
./tests/run.sh
```

I check which stylesheets the page loads and which animated class each scene uses. For each class, the checker reads its keyframes and looks for a reduced motion rule that cancels the animation and restores the animated properties. It handles the CSS patterns in this demo. It does not evaluate arbitrary CSS.

I keep one incomplete stylesheet as a failure example. From the same folder I run this command to see what happens when I leave out the tiles’ reduced motion rule.

```sh
python3 tools/check_motion.py motion.css tests/fixtures/incomplete.css
```

The expected result is `FAIL: .tiles has no reduced-motion rule` and exit status 1. The test runner checks both.

## Compare screenshots

The runner also tries to capture the page if Node.js, Playwright and a matching Chromium are already available. It works offline and honors `NODE_PATH`. A `SKIP:` line means that the screenshot comparison did not run. I use the steps in [capture.md](capture.md) to keep the images. I have not verified the rendered result or touch scrolling on a phone.
