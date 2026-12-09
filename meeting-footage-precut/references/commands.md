# 脚本用法

需要 Python 3.9+、带 libx264 和 drawtext 的 FFmpeg 与 FFprobe、可用中文字体。默认在 PATH 中找命令，macOS 上也可使用已安装的 OpenChatCut 内置工具。命令位置可通过 `FFMPEG_BIN` 和 `FFPROBE_BIN` 指定。字体可用 `--font` 指定。只有实际使用增稳分析时才需要 NumPy 和 OpenCV-headless。

从技能目录运行：

```bash
python3 scripts/precut.py scan "/path/to/原片" > "/path/to/本批探测.json"
python3 scripts/precut.py sample "/path/to/原片/会场A.mp4" "/path/to/单条抽帧" 1.2 3.3 5.34
python3 scripts/precut.py render "/path/to/原片" "/path/to/已审核剪点.json" "/path/to/交付"
```

输入目录有子目录、且它们属于本批时，`scan` 和 `render` 都加 `--recursive`。使用独立的新输出路径。默认目标档为 3–5 秒，可通过 `--min-seconds`、`--max-seconds` 覆盖。审片用固定的阅读区显示分类、主体和动作，竖屏和横屏均保留完整画面。

## 剪点计划

计划是一个 JSON 数组。每个 `source` 与探测结果中的相对路径完全一致，每个原片只写一行。开始和结束为原片的十进制秒。标注字段来自实际画面。

```json
[
  {
    "source": "会场A.mp4",
    "start": 1.2,
    "end": 5.4,
    "category": "桌边辅导",
    "subcategory": "手机指屏",
    "subject": "戴橙色挂绳的指导者",
    "action": "俯身指向手机屏幕",
    "other": "坐姿学员持手机点按",
    "shot": "多人中景",
    "note": "手势可辨，屏幕界面不可读",
    "stabilize": false
  }
]
```

`other`、`shot`、`note`、`stabilize` 可省略。确认整条原片无可用画面并保留处理记录时，用 `{"source":"文件名.mp4","skip_reason":"全段失焦"}`。全批都不可用时交付原因索引。

确认选中区间存在非有意的轻抖时可以将 `stabilize` 设为 `true`。脚本在所选区间估计平移，采用刚够补偿的裁切量。如果帧间隔无法确认为恒定、匹配可信度不足或超过 `--max-zoom`，输出原构图并提示。使用这项处理后回放比较原片与成品，必要时取消该条增稳并重新渲染。脚本在出片时验证画幅、时长、音轨和审片总帧数，交付前再核对成品画面与标注。

验证剪点约束可运行 `python3 -m unittest discover -s tests`。
