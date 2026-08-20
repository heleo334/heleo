#!/usr/bin/env python3
"""Verify the four-type upload pack, complete DOCX, and paid boundary."""

import argparse
import json
import zipfile
from pathlib import Path

from PIL import Image


def doc_text(path: Path):
    with zipfile.ZipFile(path) as z:
        return z.read("word/document.xml").decode("utf-8", errors="ignore")


def main():
    p=argparse.ArgumentParser(); p.add_argument("--spec",type=Path,required=True); p.add_argument("--out-dir",type=Path,required=True); p.add_argument("--strict",action="store_true")
    a=p.parse_args(); spec=json.loads(a.spec.read_text(encoding="utf-8")); out=a.out_dir
    expected=["complete-guide.docx","content-spec.json","upload-pack/upload-order.json","upload-pack/upload-order.md","upload-pack/01-text","upload-pack/02-images","upload-pack/03-videos","upload-pack/04-links/links.json","upload-pack/02-images/ai-learning-group.jpg","upload-pack/02-images/personal-wechat.png"]
    errors=[f"missing: {x}" for x in expected if not (out/x).exists()]
    if errors: raise SystemExit("\n".join(errors))
    full_doc=doc_text(out/"complete-guide.docx")
    manifest=json.loads((out/"upload-pack/upload-order.json").read_text(encoding="utf-8"))
    blocks=manifest.get("blocks",[])
    paid=spec["paid"]
    allowed={"text","image","video","link","editor_action"}
    for block in blocks:
        if block.get("type") not in allowed: errors.append(f"unsupported upload type: {block.get('type')}")
        if block.get("file") and not (out/"upload-pack"/block["file"]).exists(): errors.append(f"missing upload source: {block['file']}")
    dividers=[i for i,x in enumerate(blocks) if x.get("type")=="editor_action" and "付费分割符" in x.get("title","")]
    if len(dividers)!=1: errors.append("upload order must contain exactly one paid divider action")
    elif any(x.get("access")=="free" for x in blocks[dividers[0]+1:]): errors.append("free block appears after paid divider")
    if dividers:
        before=blocks[:dividers[0]]; after=blocks[dividers[0]+1:]
        case_images=[x for x in before if x.get("type")=="image" and "使用前→用了什么→使用后" in x.get("title","")]
        if not 2 <= len(case_images) <= 3: errors.append("free opening must contain 2 or 3 before/used/after case images")
        if not any(x.get("title")=="02 完整提示词系统" for x in before): errors.append("free section 02 prompt system must appear before paid divider")
        if not any(x.get("title")=="03 免费讨论与定期公益分析" for x in before): errors.append("free community section 03 must appear before paid divider")
        if not any(x.get("title")=="付费完整版包含什么" for x in before): errors.append("paid-content preview must appear before paid divider")
        if not any(x.get("title")=="04 完整操作与参数" for x in after): errors.append("paid section 04 must appear after paid divider")
    images=[x for x in blocks if x.get("type")=="image"]
    if not images or "personal-wechat.png" not in images[-1].get("file",""): errors.append("personal WeChat QR must be the last article image")
    if not blocks or "personal-wechat.png" not in blocks[-1].get("file",""): errors.append("personal WeChat QR must be the final article block")
    for item in images:
        rel=item.get("file","")
        if "personal-wechat.png" in rel or "ai-learning-group.jpg" in rel:
            continue
        path=out/"upload-pack"/rel
        if path.exists():
            with Image.open(path) as im:
                if im.width <= im.height or im.width / im.height < 1.4:
                    errors.append(f"article image is not landscape: {rel} ({im.width}x{im.height})")
    for phrase in ("01｜先看案例，直接复制模板","02｜完整提示词系统","03｜免费讨论与定期公益分析","付费完整版包含什么","04｜完整操作与参数","05｜视频同款操作画布","06｜常见问题与修复","07｜Skill 调用效果","08｜1V1 解答与持续更新"):
        if phrase not in full_doc: errors.append(f"premium DOCX missing section: {phrase}")
    placeholder=out/"UNRESOLVED_PLACEHOLDERS.txt"
    if a.strict and placeholder.exists(): errors.append("unresolved production placeholders remain")
    if errors: raise SystemExit("\n".join(errors))
    print("OK: four-type upload pack, complete DOCX, and paid boundary verified")
    if placeholder.exists(): print("WARN: draft contains unresolved placeholders")


if __name__=="__main__": main()
