# 销售AI口播底膜

把人物参考和场景参考做成一组定妆图。选定画面后，用它生成固定机位的 10 秒中文口播底膜。

- [技能说明与口播提示词](digital-human-base/SKILL.md)
- [分类背景素材库](digital-human-base/assets/backgrounds/README.md)
- [场景总览](digital-human-base/assets/backgrounds/preview.jpg)

## 在 Codex 里使用

1. 下载仓库，把 `digital-human-base` 文件夹放入 `~/.codex/skills/`。
2. 重新打开 Codex，在对话里调用 `$digital-human-base`，提供人物参考并选一个场景。
3. 先看定妆图，确认脸、视线、构图和光线。选定一张后，再生成对应的口播视频。

Codex 内的定妆图统一调用内置生图工具。在其他环境可配置自己的生图 API Key；视频生成使用所选服务的独立配置。

## 默认口播要求

9:16 竖屏，固定机位，10 秒。人物看镜头说约 25 字的普通话，保留自然眨眼和轻微微笑，手势跟着语句重音，视线稳定。
