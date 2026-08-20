# Content spec

```json
{
  "slug": "expression-depth-guide",
  "title": "让景深视频保留人物表情",
  "subtitle": "从效果对比、基础复现到完整排错系统",
  "audience": "AI 视频创作者",
  "before_video": "/absolute/path/before.mp4",
  "after_video": "/absolute/path/after.mp4",
  "before_frame": "/optional/before.jpg",
  "after_frame": "/optional/after.jpg",
  "comparison_annotations": {
    "before": "原始画面的主要问题",
    "after": "优化后发生的可见变化",
    "prompt_delta": "新增或修改的提示词 / 参数"
  },
  "additional_uploads": [
    {
      "type": "image",
      "access": "paid",
      "title": "步骤截图",
      "path": "/absolute/path/step.png",
      "note": "插入到对应步骤后"
    },
    {
      "type": "video",
      "access": "free",
      "title": "效果演示",
      "path": "/absolute/path/demo.mp4"
    },
    {
      "type": "link",
      "access": "paid",
      "title": "补充资料",
      "url": "https://example.com/replace-me"
    },
    {
      "type": "text",
      "access": "paid",
      "title": "补充说明",
      "content": "可直接粘贴到编辑器的文字。"
    }
  ],
  "teaser_tip": "先稳定脸部结构，再控制局部纹理混合。",
  "free": {
    "front_cases": [
      {
        "title": "案例名称",
        "before": "使用前的可见问题",
        "used": "加入的提示词、参数或操作",
        "after": "使用后的可见变化",
        "copy_template": "可以直接复制的模板",
        "before_frame": "/optional/case-before.jpg",
        "after_frame": "/optional/case-after.jpg"
      },
      {
        "title": "第二个真实案例",
        "before": "使用前",
        "used": "用了什么",
        "after": "使用后",
        "copy_template": "第二个可复制模板"
      }
    ],
    "prompt_system": {
      "base": "完整基础提示词",
      "variables": ["变量 A", "变量 B"],
      "constraints": ["必须保持的条件"],
      "negative": "负面约束",
      "repair": [{"symptom": "失败症状", "prompt": "修复提示词"}]
    },
    "community_title": "AI 学习群｜免费讨论与定期公益分析",
    "community_benefits": ["群内免费讨论", "定期公益案例分析", "常见问题集中答疑"],
    "community_note": "扫描群聊二维码加入 AI 学习群。",
    "result_summary": "一句话说明变化与适用对象。",
    "diagnosis": ["为什么常规方法失败。"],
    "why_this_works": ["这些修改为什么有效。"],
    "case_title": "案例：表情可读的黑白景深视频",
    "case_body": ["案例背景与观察。"],
    "starter_prompt": "可直接复制的基础提示词",
    "mini_method": ["动作 1", "动作 2", "动作 3"],
    "project_title": "免费示例工程",
    "project_summary": "包含什么，以及适用版本。",
    "project_url": "https://example.com/project"
  },
  "paid": {
    "transition": "免费部分到这里……",
    "outcomes": ["稳定复现", "迁移到新素材", "根据症状排错"],
    "framework": ["目标效果", "输入诊断", "核心变量", "参数基线", "局部修正", "导出检查"],
    "steps": [
      {
        "title": "检查输入",
        "why": "避免把输入问题误判为模型问题。",
        "actions": ["检查画面", "记录风险"],
        "checkpoint": "脸、头发和背景边界均可辨认。",
        "if_failed": "先换更清晰片段再继续。"
      }
    ],
    "parameters": [
      {"name": "参数名", "baseline": "起始值", "increase": "增大时", "decrease": "减小时", "symptom": "何时调整"}
    ],
    "case_variants": [
      {"scenario": "变体场景", "change": "修改项", "reason": "为什么"}
    ],
    "troubleshooting": [
      {"symptom": "症状", "cause": "可能原因", "fix": "修复", "verify": "验证"}
    ],
    "canvas_title": "视频同款操作画布",
    "canvas_summary": "点击进入并直接操作视频同款画布。",
    "canvas_url": "https://example.com/canvas",
    "package_version": "v1.0",
    "package_contents": ["工程文件", "提示词", "参数表"],
    "skill_name": "$your-skill",
    "skill_summary": "Skill 能做什么，不能做什么。",
    "skill_capabilities": ["能力 1", "能力 2", "能力 3"],
    "skill_examples": ["调用示例 1", "调用示例 2", "调用示例 3"],
    "skill_url": "https://example.com/skill",
    "skill_effect_summary": "说明调用前后产生的可见变化，不公开 Skill 文档或内部规则。",
    "skill_effects": ["输入更清楚", "提示词更完整", "结果更稳定"],
    "support_scope": ["提示词诊断", "参数建议", "效果复盘"],
    "support_requirements": ["原素材", "当前结果", "使用参数", "具体问题"],
    "support_note": "支持边界与响应说明"
  }
}
```

Never publish `example.com` links as production links. Treat them as unresolved placeholders.

## Upload rules

- Allow only `text`, `image`, `video`, and `link` in `additional_uploads`.
- Set `access` to `free` or `paid`.
- Use absolute local paths for images and videos.
- Supply concise `comparison_annotations.before`, `comparison_annotations.after`, and `comparison_annotations.prompt_delta` text for the opening image.
- Supply exactly 2–3 authentic `free.front_cases`. Every case needs `before`, `used`, `after`, and a copy-ready `copy_template`.
- Put the complete copy-ready system in `free.prompt_system`. Render its prompt content without reasons, principles, clause interpretation, or detailed explanation.
- Use `free.community_title`, `free.community_benefits`, and `free.community_note` for section 03. The renderer inserts the locked AI-learning-group QR unchanged.
- Use `paid.transition` and `paid.outcomes` as the free paid-content preview immediately before the paid divider.
- Place `paid.canvas_url` and `paid.skill_url` behind the paid divider.
- Keep section 07 limited to `skill_effect_summary`, `skill_effects`, and the access link. Do not include Skill documentation or internal instructions.
- Convert article images to landscape `16:9` upload copies. Never use `9:16` long images; preserve the two locked QR images as square.
- Preserve supplied links exactly; never invent a destination.
- The renderer creates the paid divider as an `editor_action` in `upload-order.json`. Do not model it as a fifth upload type.
- The renderer outputs one complete DOCX and one four-folder upload pack; it does not output HTML.
