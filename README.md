# video-to-premium-guide

把中文短视频脚本或本地视频整理成可直接上传的付费图文商品：

- 免费区：2–3 个前后对比案例、可复制模板、完整提示词系统、AI 学习群讨论与公益分析；
- 付费区：完整操作与参数、视频同款画布、排错系统、Skill 调用效果、1V1 解答；
- 交付：四类后台上传包（文字、图片、视频、链接）和完整黑白飞书式 DOCX；
- 图片：正文优先 16:9 横图，两个锁定二维码保持方形原图；
- 默认不输出 HTML。

## 安装

将仓库中的 `video-to-premium-guide` 文件夹复制到个人 Codex 技能目录：

```text
~/.codex/skills/video-to-premium-guide
```

重新打开 Codex 会话后即可调用。

## 使用输入

建议提供：

- 短视频脚本或原始视频；
- 真实的使用前、使用后素材；
- 视频同款画布链接；
- Skill 调用链接；
- 可选的步骤截图、演示视频和补充链接。

## 主要输出

```text
output/
├── complete-guide.docx
├── content-spec.json
├── upload-pack/
│   ├── upload-order.md
│   ├── upload-order.json
│   ├── 01-text/
│   ├── 02-images/
│   ├── 03-videos/
│   └── 04-links/links.json
└── UNRESOLVED_PLACEHOLDERS.txt
```

`UNRESOLVED_PLACEHOLDERS.txt` 只在正式链接、价格或支持规则尚未补齐时出现。

## 公开素材说明

仓库包含固定的个人微信二维码与 AI 学习群二维码，供团队制作物料时直接调用。不得重绘、裁切、装饰或遮挡二维码。
