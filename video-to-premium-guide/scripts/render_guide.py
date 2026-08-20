#!/usr/bin/env python3
"""Render an editor-ready four-type upload pack and one complete DOCX."""

import argparse
import hashlib
import html
import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FONT_REG = Path("/System/Library/Fonts/Hiragino Sans GB.ttc")
FONT_BOLD = Path("/System/Library/Fonts/STHeiti Medium.ttc")
# Feishu-like monochrome tokens. Keep every generated surface in grayscale.
ORANGE = "222222"  # retained name for compatibility with existing helpers
NAVY = "222222"
INK = "222222"
MUTED = "666666"
PALE = "F5F5F5"
CREAM = "F7F7F7"


def verify_locked_assets():
    manifest = json.loads((ASSETS / "locked-assets.json").read_text(encoding="utf-8"))
    for name, expected in manifest.items():
        actual = hashlib.sha256((ASSETS / name).read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(f"Locked asset changed: {name}")


def load_font(size: int, bold: bool = False):
    path = FONT_BOLD if bold else FONT_REG
    return ImageFont.truetype(str(path), size=size, index=0)


def esc(value):
    return html.escape(str(value or ""), quote=True)


def host(url: str) -> str:
    parsed = urlparse(url or "")
    return parsed.netloc or "链接待补充"


def copy_media(source, target: Path):
    if not source:
        return None
    src = Path(source)
    if not src.exists():
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, target)
    return target


def extract_frame(video: Path, output: Path):
    if not video or not video.exists():
        return False
    cmd = ["swift", str(ROOT / "scripts" / "extract_frame.swift"), str(video), str(output)]
    result = subprocess.run(cmd, text=True, capture_output=True)
    return result.returncode == 0 and output.exists()


def fit_panel(image: Image.Image, size, focus="center"):
    centering = (0.5, 0.5)
    if focus == "top":
        centering = (0.5, 0.28)
    return ImageOps.fit(image.convert("RGB"), size, Image.Resampling.LANCZOS, centering=centering)


def make_landscape_upload(source: Path, output: Path, size=(1600, 900)):
    """Mount any source image on a clean 16:9 canvas without stretching it."""
    image = Image.open(source).convert("RGB")
    fitted = ImageOps.contain(image, (size[0] - 120, size[1] - 80), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, "#F5F5F5")
    x = (size[0] - fitted.width) // 2
    y = (size[1] - fitted.height) // 2
    canvas.paste(fitted, (x, y))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((x - 1, y - 1, x + fitted.width, y + fitted.height), outline="#DEDEDE", width=2)
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, quality=94)


def draw_label(draw, box, label, fill):
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=18, fill=fill)
    draw.text(((x1+x2)//2, (y1+y2)//2), label, font=load_font(34, True), fill="white", anchor="mm")


def make_before_after(before: Path, after: Path, output: Path, tip: str, annotations=None):
    annotations = annotations or {}
    canvas = Image.new("RGB", (1600, 900), "#222222")
    left = fit_panel(Image.open(before), (800, 900), "top")
    right = fit_panel(Image.open(after), (800, 900), "top")
    left = ImageEnhance.Brightness(left).enhance(0.92)
    canvas.paste(left, (0, 0))
    canvas.paste(right, (800, 0))
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rectangle((0, 650, 1600, 900), fill=(34, 34, 34, 232))
    d.line((800, 0, 800, 900), fill=(255, 255, 255, 230), width=4)
    draw_label(d, (54, 54, 244, 120), "使用前", (34, 34, 34, 235))
    draw_label(d, (1356, 54, 1546, 120), "使用后", (96, 96, 96, 235))
    before_note = annotations.get("before") or "原始结果与主要问题"
    after_note = annotations.get("after") or "优化后的可见变化"
    prompt_delta = annotations.get("prompt_delta") or f"可以直接使用的小技巧：{tip}"
    d.text((54, 690), "原始问题", font=load_font(34, True), fill="white")
    d.text((854, 690), "调整结果", font=load_font(34, True), fill="white")
    note_font = load_font(25)
    for idx, line in enumerate(wrap_text(d, before_note, note_font, 650)[:2]):
        d.text((54, 740 + idx * 36), line, font=note_font, fill=(232, 232, 232))
    for idx, line in enumerate(wrap_text(d, after_note, note_font, 650)[:2]):
        d.text((854, 740 + idx * 36), line, font=note_font, fill=(232, 232, 232))
    d.line((54, 824, 1546, 824), fill=(120, 120, 120, 220), width=2)
    delta_font = load_font(24, True)
    delta = "提示词 / 参数：" + prompt_delta
    d.text((800, 860), delta[:58], font=delta_font, fill="white", anchor="mm")
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    canvas.save(output, quality=93)


def wrap_text(draw, text, font, max_width):
    lines, current = [], ""
    for char in str(text):
        trial = current + char
        if current and draw.textlength(trial, font=font) > max_width:
            lines.append(current)
            current = char
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


def make_link_card(kind, title, summary, url, output: Path, skill_name=""):
    w, h = 1400, 720
    bg = Image.new("RGBA", (w, h), "#F5F5F5")
    d = ImageDraw.Draw(bg, "RGBA")
    d.rounded_rectangle((48, 48, 1352, 672), radius=32, fill=(255, 255, 255, 255), outline=(224, 224, 224, 255), width=3)
    badge = {"project": "工程文件", "canvas": "操作画布", "skill": "SKILL EFFECT"}.get(kind, "打开链接")
    d.rounded_rectangle((94, 92, 330, 150), radius=16, fill=(34, 34, 34, 255))
    d.text((212, 121), badge, font=load_font(25, True), fill="white", anchor="mm")
    if skill_name:
        d.text((96, 190), skill_name, font=load_font(31, True), fill=(102, 102, 102))
        y = 246
    else:
        y = 194
    title_font = load_font(58, True)
    for line in wrap_text(d, title, title_font, 850)[:2]:
        d.text((94, y), line, font=title_font, fill=(34, 34, 34))
        y += 74
    body_font = load_font(29)
    for line in wrap_text(d, summary, body_font, 820)[:3]:
        d.text((96, y+18), line, font=body_font, fill=(102, 102, 102))
        y += 48
    d.rounded_rectangle((96, 560, 584, 630), radius=18, fill=(34, 34, 34, 255))
    d.text((340, 595), "点击打开链接  →", font=load_font(30, True), fill="white", anchor="mm")
    d.text((630, 596), host(url), font=load_font(25), fill=(102, 102, 102), anchor="lm")
    # Decorative code window: intentionally not a QR code.
    d.rounded_rectangle((1010, 170, 1258, 480), radius=28, fill=(247, 247, 247, 255), outline=(224, 224, 224, 255), width=2)
    labels = ["01", "FILES", "LINK"] if kind == "project" else (["▶", "OPEN", "USE"] if kind == "canvas" else ["$", "CALL", "RESULT"])
    for i, label in enumerate(labels):
        yy = 220 + i * 82
        d.rounded_rectangle((1050, yy, 1218, yy+54), radius=12, fill=(232, 232, 232, 255))
        d.text((1134, yy+27), label, font=load_font(25, True), fill=(34, 34, 34), anchor="mm")
    bg.convert("RGB").save(output, quality=95)


def video_module(spec, asset_prefix="assets/"):
    if spec.get("before_video") and spec.get("after_video"):
        return f"""
        <div class="compare" id="compare">
          <video id="beforeVideo" muted playsinline loop preload="metadata" poster="{asset_prefix}before-frame.jpg"><source src="{asset_prefix}before.mp4" type="video/mp4"></video>
          <video id="afterVideo" class="after" muted playsinline loop preload="metadata" poster="{asset_prefix}after-frame.jpg"><source src="{asset_prefix}after.mp4" type="video/mp4"></video>
          <span class="tag before-tag">使用前</span><span class="tag after-tag">使用后</span>
          <div class="divider" id="divider"></div>
          <input id="compareRange" aria-label="拖动查看使用前后" type="range" min="0" max="100" value="50">
        </div>
        <div class="media-controls"><button id="playBoth">播放对比</button><span>拖动滑杆查看细节，播放时两段视频保持同步</span></div>
        """
    return f'<img class="hero-image" src="{asset_prefix}before-after-cover.jpg" alt="使用前与使用后效果对比">'


def list_html(items, cls=""):
    return f'<ul class="{cls}">' + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>"


def base_css():
    return """
    :root{--ink:#222;--muted:#666;--paper:#fff;--line:#dedede;--soft:#f5f5f5;--soft2:#f7f7f7}
    *{box-sizing:border-box}body{margin:0;background:#f5f5f5;color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;line-height:1.72}
    main{max-width:980px;margin:0 auto;background:var(--paper);min-height:100vh;border-left:1px solid #e8e8e8;border-right:1px solid #e8e8e8}
    header{padding:64px 72px 44px;background:#fff;color:var(--ink);border-bottom:1px solid var(--line)}.kicker{color:var(--muted);font-weight:650;letter-spacing:.12em;font-size:13px}.title{font-size:44px;line-height:1.22;margin:18px 0 14px;letter-spacing:-.02em}.subtitle{font-size:19px;color:var(--muted);margin:0;max-width:760px}.audience{margin-top:24px;display:inline-flex;border:1px solid var(--line);border-radius:8px;padding:6px 12px;color:var(--muted);font-size:14px;background:var(--soft2)}
    section{padding:48px 72px;border-bottom:1px solid #ececec}h2{font-size:29px;line-height:1.32;margin:0 0 20px}h3{font-size:20px;margin:30px 0 10px}.lead{font-size:19px;color:#3c3c3c}.muted{color:var(--muted)}
    .compare{position:relative;aspect-ratio:16/9;border-radius:10px;overflow:hidden;background:#222;border:1px solid var(--line)}.compare video{position:absolute;width:100%;height:100%;object-fit:cover;inset:0}.compare .after{clip-path:inset(0 0 0 50%)}.tag{position:absolute;top:18px;padding:6px 12px;border-radius:6px;color:#fff;font-weight:650;font-size:14px;background:#222e}.before-tag{left:18px}.after-tag{right:18px;background:#606060eb}.divider{position:absolute;left:50%;top:0;bottom:0;width:2px;background:#fff;transform:translateX(-1px);pointer-events:none}.compare input{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:ew-resize}.media-controls{display:flex;align-items:center;gap:16px;margin-top:16px;color:var(--muted);font-size:14px}.media-controls button,.button{border:0;background:#222;color:#fff;border-radius:6px;padding:10px 16px;font-weight:650;text-decoration:none;cursor:pointer}
    .hero-image,.card-image{width:100%;display:block;border-radius:10px;border:1px solid var(--line)}.tip{margin:20px 0 0;background:var(--soft2);border-left:3px solid #222;padding:16px 20px;border-radius:0 6px 6px 0}.prompt{white-space:pre-wrap;background:var(--soft);color:var(--ink);border:1px solid var(--line);padding:20px;border-radius:8px;font:15px/1.75 ui-monospace,SFMono-Regular,Menlo,monospace}.steps{counter-reset:step}.step{position:relative;padding:0 0 34px 68px}.step:before{counter-increment:step;content:counter(step);position:absolute;left:0;top:1px;width:42px;height:42px;border-radius:8px;background:#222;color:#fff;display:grid;place-items:center;font-weight:750}.checkpoint,.recovery{padding:14px 16px;border-radius:6px;border:1px solid var(--line)}.checkpoint{background:#f7f7f7}.recovery{background:#f2f2f2}
    .paywall{background:#f7f7f7;text-align:left}.paywall .lock{font-size:34px;color:var(--muted)}.outcomes{display:grid;grid-template-columns:1fr 1fr;gap:10px;text-align:left;padding:0}.outcomes li{background:#fff;border:1px solid var(--line);border-radius:6px;padding:11px 14px;list-style:none}.framework{display:flex;flex-wrap:wrap;gap:8px;padding:0}.framework li{list-style:none;border:1px solid var(--line);background:var(--soft2);border-radius:6px;padding:7px 12px}
    table{width:100%;border-collapse:collapse;border:1px solid var(--line);font-size:14px}th,td{padding:12px 13px;text-align:left;vertical-align:top;border:1px solid var(--line)}th{background:var(--soft);font-weight:650}tr:last-child td{border-bottom:1px solid var(--line)}.two{display:grid;grid-template-columns:1fr 1fr;gap:18px}.panel{border:1px solid var(--line);border-radius:8px;padding:18px;background:#fff}.support{display:grid;grid-template-columns:1.25fr .75fr;gap:26px;align-items:center}.qr{width:100%;max-width:290px;background:#fff;padding:12px;border:1px solid var(--line);border-radius:8px}footer{padding:30px 72px;color:var(--muted);font-size:13px;background:var(--soft2)}
    @media(max-width:720px){header,section,footer{padding-left:24px;padding-right:24px}.title{font-size:36px}.two,.support,.outcomes{grid-template-columns:1fr}.media-controls{align-items:flex-start;flex-direction:column}}
    """


def html_script():
    return """
    <script>
    const before=document.getElementById('beforeVideo'),after=document.getElementById('afterVideo'),range=document.getElementById('compareRange'),divider=document.getElementById('divider'),btn=document.getElementById('playBoth');
    if(range){range.addEventListener('input',()=>{const v=range.value;after.style.clipPath=`inset(0 0 0 ${v}%)`;divider.style.left=`${v}%`;});}
    function sync(){if(before&&after&&Math.abs(before.currentTime-after.currentTime)>.12)after.currentTime=before.currentTime;}
    if(before&&after){before.addEventListener('timeupdate',sync);before.addEventListener('play',()=>after.play());before.addEventListener('pause',()=>after.pause());btn.addEventListener('click',()=>{if(before.paused){before.play();btn.textContent='暂停对比'}else{before.pause();btn.textContent='播放对比'}});}
    </script>
    """


def header_html(spec, edition):
    badge = "FREE PREVIEW · 免费试读" if edition == "public" else "COMPLETE EDITION · 完整版"
    return f"""<header><div class="kicker">{badge}</div><h1 class="title">{esc(spec['title'])}</h1><p class="subtitle">{esc(spec['subtitle'])}</p><span class="audience">适合：{esc(spec.get('audience','内容创作者'))}</span></header>"""


def free_html(spec):
    free = spec["free"]
    return f"""
    <section><h2>先看效果：同一段素材，信息保留完全不同</h2>{video_module(spec)}<div class="tip"><strong>先暴露一个技巧：</strong>{esc(spec['teaser_tip'])}</div></section>
    <section><h2>你会得到什么结果</h2><p class="lead">{esc(free['result_summary'])}</p>{''.join(f'<p>{esc(x)}</p>' for x in free['diagnosis'])}</section>
    <section><h2>{esc(free['case_title'])}</h2>{''.join(f'<p>{esc(x)}</p>' for x in free['case_body'])}<img class="hero-image" src="assets/before-after-cover.jpg" alt="案例前后对比"></section>
    <section><h2>可以直接用的基础提示词</h2><div class="prompt">{esc(free['starter_prompt'])}</div><p class="muted">这是可用的起点，不包含完整版的变量系统、修复提示词和排错顺序。</p></section>
    <section><h2>免费技巧：先结构，后局部</h2>{list_html(free['mini_method'])}</section>
    <section><h2>{esc(free['project_title'])}</h2><p>{esc(free['project_summary'])}</p><a href="{esc(free['project_url'])}"><img class="card-image" src="assets/project-files-card.png" alt="工程文件链接卡片"></a></section>
    """


def paywall_html(spec):
    paid = spec["paid"]
    return f"""<section class="paywall"><div class="lock">◐</div><h2>完整图文版从这里开始</h2><p class="lead">{esc(paid['transition'])}</p>{list_html(paid['outcomes'],'outcomes')}<p><a class="button" href="premium-guide.html">查看完整版本</a></p></section>"""


def premium_html(spec):
    paid = spec["paid"]
    steps = "".join(f"""<article class="step"><h3>{esc(s['title'])}</h3><p><strong>为什么：</strong>{esc(s['why'])}</p>{list_html(s['actions'])}<p class="checkpoint"><strong>检查点：</strong>{esc(s['checkpoint'])}</p><p class="recovery"><strong>如果失败：</strong>{esc(s['if_failed'])}</p></article>""" for s in paid["steps"])
    params = "".join(f"<tr><td>{esc(x['name'])}</td><td>{esc(x['baseline'])}</td><td>{esc(x['increase'])}</td><td>{esc(x['decrease'])}</td><td>{esc(x['symptom'])}</td></tr>" for x in paid["parameters"])
    repairs = "".join(f'<div class="panel"><strong>{esc(x["symptom"])}</strong><div class="prompt">{esc(x["prompt"])}</div></div>' for x in paid["prompt_system"]["repair"])
    variants = "".join(f'<div class="panel"><h3>{esc(x["scenario"])}</h3><p><strong>改什么：</strong>{esc(x["change"])}</p><p><strong>为什么：</strong>{esc(x["reason"])}</p></div>' for x in paid["case_variants"])
    trouble = "".join(f"<tr><td>{esc(x['symptom'])}</td><td>{esc(x['cause'])}</td><td>{esc(x['fix'])}</td><td>{esc(x['verify'])}</td></tr>" for x in paid["troubleshooting"])
    return f"""
    <section><h2>01｜先建立完整方法</h2><p>按固定顺序处理，避免在错误环节反复调参。</p>{list_html(paid['framework'],'framework')}</section>
    <section><h2>02｜按步骤完成操作</h2><p class="muted">每一步都说明为什么做、具体怎么做、如何验收，以及失败后回到哪里检查。</p><div class="steps">{steps}</div></section>
    <section><h2>03｜参数与判断依据</h2><table><thead><tr><th>参数</th><th>基线</th><th>增大</th><th>减小</th><th>何时调整</th></tr></thead><tbody>{params}</tbody></table></section>
    <section><h2>04｜完整提示词系统</h2><h3>基础目标</h3><div class="prompt">{esc(paid['prompt_system']['base'])}</div><div class="two"><div class="panel"><h3>可控变量</h3>{list_html(paid['prompt_system']['variables'])}</div><div class="panel"><h3>必须满足的约束</h3>{list_html(paid['prompt_system']['constraints'])}</div></div><h3>排除项</h3><div class="prompt">{esc(paid['prompt_system']['negative'])}</div><h3>出现问题时怎么改</h3><div class="two">{repairs}</div></section>
    <section><h2>05｜案例迁移</h2><p class="muted">案例不是重复同一套步骤，而是说明素材变化后应该改变哪个判断。</p><div class="two">{variants}</div></section>
    <section><h2>06｜常见问题排查</h2><table><thead><tr><th>现象</th><th>可能原因</th><th>处理方式</th><th>验收标准</th></tr></thead><tbody>{trouble}</tbody></table></section>
    <section><h2>07｜配套工程文件</h2><p><strong>{esc(paid['package_version'])}</strong></p>{list_html(paid['package_contents'])}<a href="{esc(spec['free']['project_url'])}"><img class="card-image" src="assets/project-files-card.png" alt="工程文件链接卡片"></a></section>
    <section><h2>08｜Skill 调用</h2><h3>{esc(paid['skill_name'])}</h3><p>{esc(paid['skill_summary'])}</p>{list_html(paid['skill_capabilities'])}<a href="{esc(paid['skill_url'])}"><img class="card-image" src="assets/skill-access-card.png" alt="Skill 调用链接卡片"></a><h3>三种调用方式</h3>{''.join(f'<div class="prompt">{esc(x)}</div>' for x in paid['skill_examples'])}</section>
    <section><h2>09｜1V1 结果诊断</h2><div class="support"><div><h3>可以解答什么</h3>{list_html(paid['support_scope'])}<h3>提交问题前请准备</h3>{list_html(paid['support_requirements'])}<p class="muted">{esc(paid['support_note'])}</p></div><img class="qr" src="assets/personal-wechat.png" alt="个人微信二维码"></div></section>
    """


def build_html(spec, public: bool):
    edition = "public" if public else "premium"
    body = header_html(spec, edition) + free_html(spec) + (paywall_html(spec) if public else premium_html(spec))
    notice = "公开试读版" if public else "完整付费版"
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(spec['title'])} · {notice}</title><style>{base_css()}</style></head><body><main>{body}<footer>{notice} · 内容规格随附在 content-spec.json · 最终发布前请核对链接、价格与支持边界</footer></main>{html_script()}</body></html>"""


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v)); node.set(qn("w:type"), "dxa")


def set_run(run, size=11, bold=False, color=INK, font_name="Arial Unicode MS"):
    run.font.name = font_name
    rfonts = run._element.get_or_add_rPr().rFonts
    rfonts.set(qn("w:ascii"), font_name)
    rfonts.set(qn("w:hAnsi"), font_name)
    rfonts.set(qn("w:eastAsia"), font_name)
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def add_hyperlink(paragraph, text, url):
    part = paragraph.part
    rel_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink"); hyperlink.set(qn("r:id"), rel_id)
    run = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    color = OxmlElement("w:color"); color.set(qn("w:val"), ORANGE); rpr.append(color)
    underline = OxmlElement("w:u"); underline.set(qn("w:val"), "single"); rpr.append(underline)
    fonts = OxmlElement("w:rFonts"); fonts.set(qn("w:ascii"), "Arial Unicode MS"); fonts.set(qn("w:hAnsi"), "Arial Unicode MS"); fonts.set(qn("w:eastAsia"), "Arial Unicode MS"); rpr.append(fonts)
    run.append(rpr)
    t = OxmlElement("w:t"); t.text = text; run.append(t); hyperlink.append(run)
    paragraph._p.append(hyperlink)


def setup_doc():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
    sec.header_distance = sec.footer_distance = Inches(.492)
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial Unicode MS"; normal._element.rPr.rFonts.set(qn("w:ascii"), "Arial Unicode MS"); normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Arial Unicode MS"); normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial Unicode MS"); normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6); normal.paragraph_format.line_spacing = 1.25
    for name, size, before, after in (("Heading 1",16,18,10),("Heading 2",13,14,7),("Heading 3",12,10,5)):
        s = styles[name]; s.font.name="Arial Unicode MS"; s._element.rPr.rFonts.set(qn("w:ascii"),"Arial Unicode MS"); s._element.rPr.rFonts.set(qn("w:hAnsi"),"Arial Unicode MS"); s._element.rPr.rFonts.set(qn("w:eastAsia"),"Arial Unicode MS"); s.font.size=Pt(size); s.font.bold=True; s.font.color.rgb=RGBColor.from_string(INK); s.paragraph_format.space_before=Pt(before); s.paragraph_format.space_after=Pt(after)
    header = sec.header.paragraphs[0]; header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run(header.add_run("CREATOR FIELD GUIDE"), 8.5, True, MUTED)
    footer = sec.footer.paragraphs[0]; footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(footer.add_run("短视频内容产品 · 免费试读 / 完整版"), 8.5, False, MUTED)
    return doc


def add_title_page(doc, spec, edition, cover):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(56); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(p.add_run("FREE PREVIEW" if edition == "public" else "COMPLETE EDITION"), 10, True, ORANGE)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(8)
    set_run(p.add_run(spec["title"]), 28, True, NAVY)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(20)
    set_run(p.add_run(spec["subtitle"]), 13, False, MUTED)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(cover), width=Inches(6.35))
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(p.add_run("动态效果请查看随附的视频素材；正文按上传装配清单插入。"), 9.5, False, MUTED)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(p.add_run(f"适合：{spec.get('audience','内容创作者')}"), 9.5, False, MUTED)
    doc.add_page_break()


def add_heading(doc, text, level=1):
    return doc.add_paragraph(text, style=f"Heading {level}")


def add_body(doc, text, bold_prefix=None):
    p = doc.add_paragraph()
    if bold_prefix and str(text).startswith(bold_prefix):
        set_run(p.add_run(bold_prefix), 11, True, INK)
        set_run(p.add_run(str(text)[len(bold_prefix):]), 11, False, INK)
    else:
        set_run(p.add_run(str(text)), 11, False, INK)
    return p


def add_list(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        set_run(p.add_run(str(item)), 11, False, INK)


def add_prompt(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER; table.autofit = False
    cell = table.cell(0,0); cell.width = Inches(6.5); shade_cell(cell, "F5F5F5"); set_cell_margins(cell, 160, 180, 160, 180)
    p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
    set_run(p.add_run(str(text)), 9.5, False, INK, "Arial Unicode MS")
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def add_picture(doc, path, width=6.35):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(width))


def add_fixed_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER; table.autofit = False
    for i, (head, width) in enumerate(zip(headers, widths)):
        cell=table.rows[0].cells[i]; cell.width=Inches(width); shade_cell(cell, "F2F2F2"); set_cell_margins(cell); cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p=cell.paragraphs[0]; set_run(p.add_run(head), 9, True, NAVY)
    for row in rows:
        cells=table.add_row().cells
        for i,(value,width) in enumerate(zip(row,widths)):
            cells[i].width=Inches(width); set_cell_margins(cells[i]); cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=cells[i].paragraphs[0]; set_run(p.add_run(str(value)), 9, False, INK)
    return table


def add_free_doc(doc, spec, generated):
    free=spec["free"]
    cases=free["front_cases"]
    add_heading(doc,"01｜先看案例，直接复制模板")
    add_body(doc,"每个案例只回答三件事：使用前是什么问题、用了什么、使用后发生了什么。模板可直接复制。")
    for index,(case,cover) in enumerate(zip(cases,generated["case_covers"]),1):
        add_heading(doc,f"案例 {index}｜{case['title']}",2)
        add_picture(doc,cover)
        add_body(doc,"用了什么："+case["used"],"用了什么：")
        add_heading(doc,"可以直接复制的模板",3)
        add_prompt(doc,case["copy_template"])
    ps=free["prompt_system"]
    add_heading(doc,"02｜完整提示词系统")
    add_heading(doc,"基础提示词",2); add_prompt(doc,ps["base"])
    add_heading(doc,"可替换变量",2); add_list(doc,ps["variables"])
    add_heading(doc,"必须保留",2); add_list(doc,ps["constraints"])
    add_heading(doc,"排除项",2); add_prompt(doc,ps["negative"])
    add_heading(doc,"修复模板",2)
    for x in ps["repair"]:
        add_body(doc,"症状："+x["symptom"],"症状："); add_prompt(doc,x["prompt"])
    add_heading(doc,"03｜免费讨论与定期公益分析")
    add_body(doc,free["community_title"])
    add_list(doc,free["community_benefits"])
    add_body(doc,free["community_note"])
    add_picture(doc,generated["group"],2.6)


def add_paywall_doc(doc, spec):
    paid=spec["paid"]
    # Keep the premium boundary on a fresh page without inserting an empty page
    # when the preceding media card already ends exactly at a page boundary.
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.page_break_before = True
    set_run(p.add_run("付费完整版包含什么"), 22, True, ORANGE)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    set_run(p.add_run(paid["transition"]), 12, False, INK)
    add_heading(doc,"完整版将解锁",2); add_list(doc,paid["outcomes"])


def add_premium_doc(doc, spec, generated):
    paid=spec["paid"]
    add_paywall_doc(doc,spec)
    add_heading(doc,"04｜完整操作与参数")
    add_body(doc,"固定处理顺序：" + " → ".join(paid["framework"]))
    add_body(doc,"每一步都说明为什么做、具体怎么做、如何验收，以及失败后回到哪里检查。")
    for index,s in enumerate(paid["steps"],1):
        add_heading(doc,f"{index}. {s['title']}",2)
        add_body(doc,"为什么："+s["why"],"为什么：")
        add_list(doc,s["actions"])
        add_body(doc,"检查点："+s["checkpoint"],"检查点：")
        add_body(doc,"如果失败："+s["if_failed"],"如果失败：")
    add_heading(doc,"参数与判断依据",2)
    add_fixed_table(doc,["参数","基线","增大","减小","何时调整"],[[x["name"],x["baseline"],x["increase"],x["decrease"],x["symptom"]] for x in paid["parameters"]],[1.15,.72,1.36,1.36,1.91])
    add_heading(doc,"05｜视频同款操作画布")
    add_body(doc,paid["canvas_summary"])
    add_picture(doc,generated["canvas"])
    p=doc.add_paragraph(); add_hyperlink(p,"点击进入视频同款操作画布",paid["canvas_url"])
    add_heading(doc,"06｜常见问题与修复")
    add_fixed_table(doc,["现象","可能原因","处理方式","验收标准"],[[x["symptom"],x["cause"],x["fix"],x["verify"]] for x in paid["troubleshooting"]],[1.25,1.65,1.8,1.8])
    add_heading(doc,"07｜Skill 调用效果")
    add_body(doc,paid["skill_effect_summary"])
    add_list(doc,paid["skill_effects"])
    add_picture(doc,generated["skill"])
    p=doc.add_paragraph(); add_hyperlink(p,"点击体验 Skill 调用效果",paid["skill_url"])
    add_heading(doc,"08｜1V1 解答与持续更新")
    add_heading(doc,"可以解答什么",2); add_list(doc,paid["support_scope"])
    add_heading(doc,"提交问题前请准备",2); add_list(doc,paid["support_requirements"])
    add_body(doc,paid["support_note"])
    # Keep the contact QR with its support scope instead of orphaning it on a
    # nearly empty final page.
    add_picture(doc,generated["wechat"],1.85)


def build_docx(spec, generated, public, output):
    doc=setup_doc(); add_title_page(doc,spec,"public" if public else "premium",generated["cover"]); add_free_doc(doc,spec,generated)
    if public:
        add_paywall_doc(doc,spec)
        add_body(doc,"公开版到此结束。完整操作参数、画布、排错、Skill 效果与 1V1 联系方式仅出现在完整版。")
    else:
        add_premium_doc(doc,spec,generated)
    doc.save(output)


def write_text_block(folder: Path, index: int, slug: str, title: str, body):
    """Write one copy-ready rich-text module as a UTF-8 plain-text source."""
    folder.mkdir(parents=True, exist_ok=True)
    parts = [title.strip()]
    if isinstance(body, list):
        parts.extend(str(x).strip() for x in body if str(x).strip())
    elif str(body).strip():
        parts.append(str(body).strip())
    path = folder / f"{index:03d}-{slug}.txt"
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return path


def build_upload_pack(spec, generated, out: Path, before_video, after_video):
    """Create the four upload categories plus a deterministic insertion order."""
    for i, extra in enumerate(spec.get("additional_uploads", []), 1):
        kind = extra.get("type")
        access = extra.get("access", "paid")
        if kind not in {"text", "image", "video", "link"}:
            raise SystemExit(f"additional_uploads[{i}] has unsupported type: {kind}")
        if access not in {"free", "paid"}:
            raise SystemExit(f"additional_uploads[{i}] has invalid access: {access}")
        if kind in {"image", "video"} and (not extra.get("path") or not Path(extra["path"]).exists()):
            raise SystemExit(f"additional_uploads[{i}] media path is missing")
        if kind == "link" and not extra.get("url"):
            raise SystemExit(f"additional_uploads[{i}] link URL is missing")
    pack = out / "upload-pack"
    text_dir = pack / "01-text"
    image_dir = pack / "02-images"
    video_dir = pack / "03-videos"
    link_dir = pack / "04-links"
    for folder in (text_dir, image_dir, video_dir, link_dir):
        folder.mkdir(parents=True, exist_ok=True)

    free, paid = spec["free"], spec["paid"]
    blocks = []
    seq = 1

    def add_block(access, block_type, title, file=None, url=None, note=None):
        nonlocal seq
        item = {"order": seq, "access": access, "type": block_type, "title": title}
        if file:
            item["file"] = str(file.relative_to(pack))
        if url:
            item["url"] = url
        if note:
            item["note"] = note
        blocks.append(item)
        seq += 1

    def add_extra_uploads(access_filter):
        nonlocal seq
        for i, extra in enumerate(spec.get("additional_uploads", []), 1):
            access = extra.get("access", "paid")
            if access != access_filter:
                continue
            kind = extra.get("type")
            title = extra.get("title", f"补充素材 {i}")
            if kind in {"image", "video"} and extra.get("path"):
                src = Path(extra["path"])
                if src.exists():
                    folder = image_dir if kind == "image" else video_dir
                    target = folder / (f"extra-{i:02d}.jpg" if kind == "image" else f"extra-{i:02d}{src.suffix.lower()}")
                    if kind == "image":
                        make_landscape_upload(src, target)
                    else:
                        shutil.copy2(src, target)
                    add_block(access, kind, title, target, note=extra.get("note"))
            elif kind == "link":
                add_block(access, "link", title, url=extra.get("url", ""), note=extra.get("note"))
            elif kind == "text":
                target = write_text_block(text_dir, seq, f"extra-{i:02d}", title, extra.get("content", ""))
                add_block(access, "text", title, target, note=extra.get("note"))

    title_file = write_text_block(
        text_dir, seq, "title", spec["title"],
        [spec.get("subtitle", ""), f"适合：{spec.get('audience', '内容创作者')}"]
    )
    add_block("free", "text", "标题与导语", title_file)

    section_01 = write_text_block(
        text_dir, seq, "01-cases", "01｜先看案例，直接复制模板",
        "每个案例只看三件事：使用前、用了什么、使用后。案例下方的模板可以直接复制。"
    )
    add_block("free", "text", "01 案例说明", section_01)

    for index,(case,source_cover) in enumerate(zip(free["front_cases"],generated["case_covers"]),1):
        cover = image_dir / f"case-{index:02d}-comparison.jpg"; shutil.copy2(source_cover, cover)
        add_block("free", "image", f"案例 {index}｜使用前→用了什么→使用后", cover, note=case["title"])
        template_file = write_text_block(
            text_dir, seq, f"case-{index:02d}-template", f"案例 {index}｜可以直接复制的模板",
            [f"用了什么：{case['used']}", case["copy_template"]]
        )
        add_block("free", "text", f"案例 {index} 可复制模板", template_file)

    ps = free["prompt_system"]
    prompt_lines = [
        "基础提示词", ps["base"], "可替换变量", *[f"• {x}" for x in ps["variables"]],
        "必须保留", *[f"• {x}" for x in ps["constraints"]], "排除项", ps["negative"], "修复模板"
    ]
    for repair in ps["repair"]:
        prompt_lines.extend([f"症状：{repair['symptom']}", repair["prompt"]])
    full_prompt_file = write_text_block(text_dir, seq, "02-prompt-system", "02｜完整提示词系统", prompt_lines)
    add_block("free", "text", "02 完整提示词系统", full_prompt_file, note="只提供可复制提示词，不讲原因或逐句解释。")

    community_file = write_text_block(
        text_dir, seq, "03-free-community", "03｜免费讨论与定期公益分析",
        [free["community_title"], *[f"• {x}" for x in free["community_benefits"]], free["community_note"]]
    )
    add_block("free", "text", "03 免费讨论与定期公益分析", community_file)
    group_qr = image_dir / "ai-learning-group.jpg"; shutil.copy2(generated["group"], group_qr)
    add_block("free", "image", "AI 学习群二维码", group_qr, note="保持原图，不裁切、不装饰、不重新生成。")

    add_extra_uploads("free")

    preview_file = write_text_block(
        text_dir, seq, "paid-preview", "付费完整版包含什么",
        [paid["transition"], *[f"• {x}" for x in paid["outcomes"]]]
    )
    add_block("free", "text", "付费完整版包含什么", preview_file)
    add_block("editor", "editor_action", "插入付费分割符", note="在后台点击“插入付费分割符”；从下一块开始仅购买后可见。")

    step_lines = []
    for i, step in enumerate(paid["steps"], 1):
        step_lines.extend([
            f"{i}. {step['title']}", f"为什么：{step['why']}",
            *[f"• {x}" for x in step["actions"]],
            f"检查点：{step['checkpoint']}", f"如果失败：{step['if_failed']}"
        ])
    step_lines.insert(0,"固定处理顺序：" + " → ".join(paid["framework"]))

    parameter_lines = [
        f"{x['name']}｜基线：{x['baseline']}｜增大：{x['increase']}｜减小：{x['decrease']}｜何时调整：{x['symptom']}"
        for x in paid["parameters"]
    ]
    operation_file = write_text_block(
        text_dir, seq, "04-operations", "04｜完整操作与参数",
        [*step_lines,"参数与判断依据：",*parameter_lines]
    )
    add_block("paid", "text", "04 完整操作与参数", operation_file)

    canvas_file = write_text_block(text_dir, seq, "05-canvas", "05｜视频同款操作画布", paid["canvas_summary"])
    add_block("paid", "text", "05 操作画布说明", canvas_file)
    canvas_image = image_dir / "video-canvas-card.png"; shutil.copy2(generated["canvas"], canvas_image)
    add_block("paid", "image", "视频同款操作画布卡片", canvas_image)
    add_block("paid", "link", paid["canvas_title"], url=paid["canvas_url"], note="点击进入并直接操作")

    trouble_lines = [
        f"现象：{x['symptom']}\n可能原因：{x['cause']}\n处理方式：{x['fix']}\n验收标准：{x['verify']}"
        for x in paid["troubleshooting"]
    ]
    trouble_file = write_text_block(text_dir, seq, "06-troubleshooting", "06｜常见问题与修复", trouble_lines)
    add_block("paid", "text", "06 常见问题与修复", trouble_file)

    skill_file = write_text_block(
        text_dir, seq, "07-skill-effect", "07｜Skill 调用效果",
        [paid["skill_effect_summary"], *[f"• {x}" for x in paid["skill_effects"]]]
    )
    add_block("paid", "text", "07 Skill 调用效果", skill_file, note="不包含 Skill 文档、内部规则或具体实现。")
    skill_image = image_dir / "skill-access-card.png"; shutil.copy2(generated["skill"], skill_image)
    add_block("paid", "image", "Skill 调用效果卡片", skill_image)
    add_block("paid", "link", "点击体验 Skill 效果", url=paid["skill_url"])

    # Insert optional paid items before the final support/QR module so the
    # locked personal QR always remains the last article image.
    add_extra_uploads("paid")

    support_file = write_text_block(
        text_dir, seq, "08-support", "08｜1V1 解答与持续更新",
        ["可以解答什么：", *[f"• {x}" for x in paid["support_scope"]],
         "提交问题前请准备：", *[f"• {x}" for x in paid["support_requirements"]], paid["support_note"]]
    )
    add_block("paid", "text", "08 1V1 解答与持续更新", support_file)
    wechat = image_dir / "personal-wechat.png"; shutil.copy2(generated["wechat"], wechat)
    add_block("paid", "image", "个人微信二维码（最后插入）", wechat, note="保持原图，不裁切、不装饰、不重新生成。")

    (pack / "upload-order.json").write_text(json.dumps({"title": spec["title"], "blocks": blocks}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    links = [{"order": x["order"], "access": x["access"], "title": x["title"], "url": x.get("url", ""), "note": x.get("note", "")} for x in blocks if x["type"] == "link"]
    (link_dir / "links.json").write_text(json.dumps(links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [f"# {spec['title']}｜后台上传装配顺序", "", "只按下面顺序插入。文字、图片、视频、链接来自四个对应文件夹；‘编辑器操作’不是上传素材。", ""]
    for item in blocks:
        source = item.get("file") or item.get("url") or item.get("note", "")
        lines.append(f"{item['order']:02d}. [{item['access']}] {item['type']}｜{item['title']}" + (f"｜{source}" if source else ""))
    (pack / "upload-order.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return pack


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--spec",type=Path,required=True); parser.add_argument("--out-dir",type=Path,required=True)
    args=parser.parse_args(); verify_locked_assets(); spec=json.loads(args.spec.read_text(encoding="utf-8")); out=args.out_dir; asset_out=out/"assets"; asset_out.mkdir(parents=True,exist_ok=True)
    before_video=copy_media(spec.get("before_video"),asset_out/"before.mp4")
    after_video=copy_media(spec.get("after_video"),asset_out/"after.mp4")
    before_frame=copy_media(spec.get("before_frame"),asset_out/"before-frame.jpg")
    after_frame=copy_media(spec.get("after_frame"),asset_out/"after-frame.jpg")
    if not before_frame and before_video: extract_frame(before_video,asset_out/"before-frame.jpg")
    if not after_frame and after_video: extract_frame(after_video,asset_out/"after-frame.jpg")
    before_frame,after_frame=asset_out/"before-frame.jpg",asset_out/"after-frame.jpg"
    if not before_frame.exists() or not after_frame.exists(): raise SystemExit("Need before/after videos or frames")
    free=spec["free"]; front_cases=free.get("front_cases",[])
    if not 2 <= len(front_cases) <= 3: raise SystemExit("free.front_cases must contain 2 or 3 cases")
    case_covers=[]
    for index,case in enumerate(front_cases,1):
        case_before=Path(case.get("before_frame","")) if case.get("before_frame") else before_frame
        case_after=Path(case.get("after_frame","")) if case.get("after_frame") else after_frame
        if not case_before.exists() or not case_after.exists(): raise SystemExit(f"front case {index} is missing before/after evidence")
        case_cover=asset_out/f"case-{index:02d}-comparison.jpg"
        make_before_after(case_before,case_after,case_cover,spec["teaser_tip"],{"before":case["before"],"after":case["after"],"prompt_delta":case["used"]})
        case_covers.append(case_cover)
    cover=case_covers[0]
    paid=spec["paid"]
    canvas=asset_out/"video-canvas-card.png"; make_link_card("canvas",paid["canvas_title"],paid["canvas_summary"],paid["canvas_url"],canvas)
    skill=asset_out/"skill-access-card.png"; make_link_card("skill","Skill 调用效果",paid["skill_effect_summary"],paid["skill_url"],skill)
    group=asset_out/"ai-learning-group.jpg"; shutil.copy2(ASSETS/"ai-learning-group.jpg",group)
    wechat=asset_out/"personal-wechat.png"; shutil.copy2(ASSETS/"personal-wechat.png",wechat)
    generated={"cover":cover,"case_covers":case_covers,"canvas":canvas,"skill":skill,"group":group,"wechat":wechat}
    build_upload_pack(spec,generated,out,before_video,after_video)
    build_docx(spec,generated,False,out/"complete-guide.docx")
    # Intermediate render assets are already copied into the four-type upload
    # pack and embedded in the DOCX; do not expose a duplicate fifth folder.
    shutil.rmtree(asset_out)
    (out/"content-spec.json").write_text(json.dumps(spec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    placeholders=[]
    for label,url in (("canvas_url",paid["canvas_url"]),("skill_url",paid["skill_url"])):
        if not url or "example.com" in url or "placeholder" in url: placeholders.append(f"{label}: {url or 'MISSING'}")
    if placeholders: (out/"UNRESOLVED_PLACEHOLDERS.txt").write_text("\n".join(placeholders)+"\n",encoding="utf-8")


if __name__=="__main__": main()
