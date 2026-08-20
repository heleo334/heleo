---
name: video-to-premium-guide
description: Convert a Chinese short-video script or local video into an editor-ready paid tutorial product whose uploadable content is limited to four types—text, images, videos, and links—plus one complete Feishu-like monochrome DOCX master. Use when Codex needs to prepare 商品文章, 免费试读/付费完整版, 图文教程, 知识付费资料, or a direct-insertion upload pack with 2–3 front-loaded before/used/after cases, a free copy-only complete prompt system, free group discussion and periodic public-interest analysis, a paid-content preview before the divider, paid canvas and Skill-effect access, and final 1V1 support. Never output HTML by default.
---

# Video to Premium Guide

Turn one script or video into:

1. `upload-pack`: copy-ready text, images, videos, links, and an exact insertion order for the product editor;
2. `complete-guide.docx`: the complete free opening plus paid edition in one monochrome document.

Do not generate HTML. Do not treat page screenshots or long images as the primary article format. The target editor accepts only `text`, `image`, `video`, and `link`; treat its free/paid dividers as editor actions recorded in the insertion order.

Use a Feishu-like monochrome visual system: white canvas, black and neutral-gray hierarchy, thin dividers, restrained gray callouts, compact tables, and generous whitespace. Read `references/feishu-monochrome-guide.md` before drafting.

## Workflow

### 1. Prepare evidence

- Preserve claims, examples, prompts, and results from the script.
- Transcribe a supplied video and extract representative frames when useful. Read `references/video-evidence.md` for video tasks.
- Use authentic before/after media when supplied. Never fabricate a baseline or case result.
- Lead with one annotated landscape before/after image, not separate before/after videos. Label what changed, what prompt/setting was added, and what visible result it caused.
- Put one immediately usable tip inside the result module, before the longer diagnosis. Do not isolate it far below the result.

On macOS, extract a frame with:

```bash
swift scripts/extract_frame.swift /absolute/input.mp4 /absolute/frame.jpg
```

### 2. Design the free/paid boundary

Read `references/content-architecture.md` and `references/premium-value-design.md`.

Build the free portion as sections `01` through `03`:

- `01｜先看案例，直接复制模板`: place 2–3 authentic landscape cases first. For every case show `使用前 → 用了什么 → 使用后`, then provide one copy-ready template as text.
- `02｜完整提示词系统`: provide the complete copy-ready prompt system. Do not explain why it works, interpret individual clauses, teach the underlying mechanism, or add detailed usage commentary.
- `03｜免费讨论与定期公益分析`: state the free group benefits and place the locked AI-learning-group QR in this section.
- `付费完整版包含什么`: before the paid divider, list the concrete paid deliverables and outcomes without duplicating their full content.

Insert exactly one `editor_action` named `插入付费分割符` after the paid-content preview and after section `03`.

Build the paid portion as sections `04` through `08`:

- `04｜完整操作与参数`: reproducible steps, checkpoints, failure handling, and parameter decisions;
- `05｜视频同款操作画布`: a concise description, deterministic landscape access card, and direct canvas link;
- `06｜常见问题与修复`: symptom, cause, repair, and verification;
- `07｜Skill 调用效果`: show only input/output effects and the access link. Do not include Skill documentation, internal rules, implementation details, or the complete capability spec;
- `08｜1V1 解答与持续更新`: support scope, submission requirements, continued-update note, and the locked personal-WeChat QR as the final article block.

### 3. Create the content spec

Build JSON matching `references/spec-schema.md`. Use `additional_uploads` for extra user-provided text, images, videos, or links. Keep every extra item inside the four allowed upload types.

Use placeholders only for user-owned facts such as project URLs, Skill URLs, prices, refund rules, and support limits. Never turn placeholders into live claims.

Write each paid step with:

1. `why` — the decision principle;
2. `actions` — exact actions;
3. `checkpoint` — visible evidence of success;
4. `if_failed` — the next diagnostic move.

### 4. Build upload assets

Create or collect only uploadable content:

- **Text:** separate UTF-8 modules for direct copying into the editor;
- **Images:** evidence images, deterministic canvas/Skill-effect cards, step screenshots, the locked AI-learning-group QR in free section 03, and the locked personal-WeChat QR last;
- **Videos:** original or derived evidence clips supplied for the article;
- **Links:** titled canvas, Skill, download, or reference URLs.

Render Chinese labels and URLs deterministically. Never regenerate, crop, decorate, or obstruct either locked QR.

Use landscape images for article insertion. Prefer `16:9` at `1600×900`; allow `3:2` when source composition requires it. Never create or insert `9:16` long images. Mount portrait source screenshots inside a clean landscape canvas instead of stretching or aggressively cropping them. Keep only the two locked QR images square.

### 5. Render the delivery

Run:

```bash
python3 scripts/render_guide.py \
  --spec /absolute/path/spec.json \
  --out-dir /absolute/path/output
```

Expected output:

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
└── UNRESOLVED_PLACEHOLDERS.txt   # only when facts are missing
```

Treat `upload-order.md` as the operator checklist. Insert every item in sequence. For `editor_action`, click the named control in the product editor instead of uploading a file.

Treat `complete-guide.docx` as the full content master, review copy, and archive. It must contain both the free opening and every paid section, with the paid transition clearly marked.

### 6. Verify

Run:

```bash
python3 scripts/verify_bundle.py \
  --spec /absolute/path/spec.json \
  --out-dir /absolute/path/output
```

Render `complete-guide.docx` with the Documents workflow and inspect every page. On macOS, expose the bundled CJK font configuration:

```bash
FONTCONFIG_FILE="$PWD/assets/fonts.conf" \
  python /absolute/path/to/documents/render_docx.py \
  /absolute/path/to/complete-guide.docx --output_dir /absolute/path/to/qa
```

Confirm:

- the upload order uses only text, image, video, link, and explicit editor actions;
- exactly one paid divider action separates the two access levels;
- no free item occurs after the paid divider;
- text modules are concise and copy-ready;
- the first evidence image is a labeled landscape before/after comparison;
- every article image is landscape except the two locked square QR images;
- all referenced files and links are present;
- the opening contains 2–3 `使用前 → 用了什么 → 使用后` cases and a copy-ready template for each;
- section `02` contains copy-ready prompts without reasons or detailed explanation;
- section `03` contains free discussion, periodic public-interest analysis, and the unchanged group QR;
- the paid-content preview appears before the paid divider;
- the paid divider appears after section `03` and before section `04`;
- the DOCX contains sections `01` through `08` in the required order;
- section `07` shows Skill effects without leaking Skill documentation or internal implementation;
- the group QR is unchanged and appears only in the free community section;
- the personal QR is the final article block, unchanged, unobstructed, and scan-tested where possible;
- no unresolved placeholder remains in a production delivery.

If a URL, price, support scope, or media asset is missing, label the result as a draft.

## Handoff

Report the article topic, free/paid boundary, `upload-order.md`, four upload folders, complete DOCX path, unresolved placeholders, DOCX visual-QA status, and QR scan status.
