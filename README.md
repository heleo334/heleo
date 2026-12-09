# 销售数字人与口播底膜

把人物参考和场景参考做成一组定妆图。选定画面后，用它生成固定机位的 10 秒中文口播底膜。已有视频或底膜时，可以加音频走本地数字人合成。

- [技能说明与口播提示词](digital-human-base/SKILL.md)
- [本地合成技术文档与底膜要求](digital-human-base/references/local-avatar.md)
- [分类背景素材库](digital-human-base/assets/backgrounds/README.md)
- [场景总览](digital-human-base/assets/backgrounds/preview.jpg)

## 在 Codex 里使用

1. 下载仓库，把 `digital-human-base` 文件夹放入 `~/.codex/skills/`。
2. 重新打开 Codex，在对话里调用 `$digital-human-base`，按任务提供视频或人物参考。
3. 已有视频或底膜时，提供定稿音频或口播文案。新配音在本地生成后加速到 1.15 倍，确认视频与最终音频后用本机口型模型合成。制作新底膜时，先选定定妆图再生成视频。

Codex 内的定妆图统一调用内置生图工具。在其他环境可配置自己的生图 API Key；视频生成使用所选服务的独立配置。

## 默认口播要求

9:16 竖屏，固定机位，10 秒。人物看镜头说约 25 字的普通话，保留自然眨眼和轻微微笑，手势跟着语句重音，视线稳定。
