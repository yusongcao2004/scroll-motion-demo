# Scroll motion demo

[English](README.md) · 简体中文 · [Deutsch](README.de.md)

我直接在浏览器里打开 `index.html`，先向下滚动，再向上滚回来。页面上有两个标志物，在同一个滚动位置上可以同时观察。一个红点绕着圆环转动，三个方块沿着一条刻线滑动并倾斜。两个动画都用 CSS view timeline。基础布局画出静止状态的图形，减少动态效果的样式表会让红点停在顶部，让方块在中间保持竖直。

## 运行检查

我在仓库文件夹里用 POSIX shell 和 Python 3.9 或更高版本运行这个。我可以把 `PYTHON` 设成另一个 Python 3 解释器的路径。

```sh
./tests/run.sh
```

我检查页面加载了哪些样式表，以及每个场景使用哪个带动画的 class。对每个 class，检查器会读取它的 keyframes，并查找一条能取消动画、恢复被动画属性的减少动态效果规则。它能处理这个演示里的 CSS 写法。它不会评估任意的 CSS。

我保留了一个不完整的样式表作为失败示例。在同一个文件夹里，我运行这条命令，看看漏掉方块的减少动态效果规则会怎样。

```sh
python3 tools/check_motion.py motion.css tests/fixtures/incomplete.css
```

预期结果是 `FAIL: .tiles has no reduced-motion rule`，退出状态为 1。测试运行器会检查这两点。

## 对比截图

如果已经装好了 Node.js、Playwright 和匹配的 Chromium，运行器还会尝试截取页面。它离线工作，并遵循 `NODE_PATH`。出现 `SKIP:` 行表示截图对比没有运行。我按照 [capture.md](capture.md) 里的步骤保留图片。我还没有验证渲染结果，也没有验证手机上的触摸滚动。
