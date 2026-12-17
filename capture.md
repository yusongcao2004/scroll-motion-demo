# Compare the same scroll position

Run this from the repository folder to keep the screenshots. Use an empty directory for each run. Node.js and an existing installation of `playwright` or `playwright-core` with its matching Chromium are required. If the package is outside the usual module search path, set `NODE_PATH` to its parent modules directory.

```sh
shots=$(mktemp -d) &&
node tools/capture.cjs "$shots" &&
printf '%s\n' "$shots"
```

The script opens the local page in a 1100 by 720 pixel viewport. For each scene it finds three scroll offsets that put the viewport center at 30%, 50% and 70% of the scene height, within the available scroll range.

1. Move from the first offset to the middle. Save the viewport.
2. Move to the last offset. Check that the computed transform changed from the first offset.
3. Return to the same middle offset. Check the scroll coordinate, the subject’s computed state and the PNG bytes against the first visit.
4. Emulate reduced motion and visit all three offsets. Check for no transform, full opacity and no active animation at each offset. Check visibility and save the image at the middle offset.

For the ring, the files are `scene-1-down.png`, `scene-1-up.png` and `scene-1-reduced.png`. The tiles use the same names starting with `scene-2-`. Compare the first two files within the same run. The reduced image shows the resting pose. If an image name already exists, the script stops and preserves that file. A capture failure exits with status 1 and can leave images from the steps that finished.

The script prints `SKIP:` if it cannot find Playwright or its Chromium executable, if the macOS sandbox denies Chromium startup, or if Chromium lacks CSS view timelines. Other launch errors fail the check. The repository test runner uses its own temporary directory and discards its captures. These comparisons sample one desktop viewport. They do not measure frame rate or exercise touch gestures.
