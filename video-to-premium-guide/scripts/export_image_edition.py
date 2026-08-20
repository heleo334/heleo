#!/usr/bin/env python3
"""Package approved DOCX page renders into publishable graphic editions."""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from PIL import Image


PAGE_RE = re.compile(r"page-(\d+)\.png$")


def page_files(folder: Path) -> list[Path]:
    pages: list[tuple[int, Path]] = []
    for path in folder.glob("page-*.png"):
        match = PAGE_RE.match(path.name)
        if match:
            pages.append((int(match.group(1)), path))
    pages.sort(key=lambda item: item[0])
    if not pages:
        raise SystemExit(f"No page PNGs found in {folder}")
    expected = list(range(1, len(pages) + 1))
    actual = [number for number, _ in pages]
    if actual != expected:
        raise SystemExit(f"Non-contiguous page sequence in {folder}: {actual}")
    return [path for _, path in pages]


def copy_pages(source: Path, destination: Path) -> list[Path]:
    destination.mkdir(parents=True, exist_ok=True)
    result: list[Path] = []
    for index, page in enumerate(page_files(source), 1):
        target = destination / f"page-{index:02d}.png"
        shutil.copy2(page, target)
        result.append(target)
    return result


def make_long_image(pages: list[Path], output: Path, quality: int) -> dict[str, int]:
    opened = [Image.open(path).convert("RGB") for path in pages]
    try:
        width = max(image.width for image in opened)
        normalized: list[Image.Image] = []
        for image in opened:
            if image.width == width:
                normalized.append(image)
            else:
                height = round(image.height * width / image.width)
                normalized.append(image.resize((width, height), Image.Resampling.LANCZOS))
        total_height = sum(image.height for image in normalized)
        canvas = Image.new("RGB", (width, total_height), "white")
        y = 0
        for image in normalized:
            canvas.paste(image, (0, y))
            y += image.height
        output.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(output, "JPEG", quality=quality, subsampling=0, optimize=True)
        return {"width": width, "height": total_height}
    finally:
        for image in opened:
            image.close()


def describe_pages(pages: list[Path]) -> dict[str, object]:
    dimensions = []
    for page in pages:
        with Image.open(page) as image:
            dimensions.append({"file": page.name, "width": image.width, "height": image.height})
    return {"page_count": len(pages), "pages": dimensions}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--public-render-dir", type=Path, required=True)
    parser.add_argument("--premium-render-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--jpeg-quality", type=int, default=94)
    args = parser.parse_args()

    if not 80 <= args.jpeg_quality <= 100:
        raise SystemExit("--jpeg-quality must be between 80 and 100")

    public_pages = copy_pages(args.public_render_dir, args.out_dir / "public")
    premium_pages = copy_pages(args.premium_render_dir, args.out_dir / "premium")
    public_long = make_long_image(public_pages, args.out_dir / "public-preview-long.jpg", args.jpeg_quality)
    premium_long = make_long_image(premium_pages, args.out_dir / "premium-guide-long.jpg", args.jpeg_quality)

    manifest = {
        "public": describe_pages(public_pages),
        "premium": describe_pages(premium_pages),
        "long_images": {
            "public-preview-long.jpg": public_long,
            "premium-guide-long.jpg": premium_long,
        },
    }
    (args.out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Exported {len(public_pages)} public pages and {len(premium_pages)} premium pages to {args.out_dir}"
    )


if __name__ == "__main__":
    main()
