#!/usr/bin/env python3
"""Build one lossless, image-per-page PDF for each Instagram photo folder."""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

import img2pdf
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "instagram_pdfs"
FOLDERS = [
    ("instagram_photos 1", "instagram_photos_1.pdf", 12),
    ("instagram_photos 2", "instagram_photos_2.pdf", 12),
    ("instagram_photos   3", "instagram_photos_3.pdf", 12),
    ("instagram_photos 4", "instagram_photos_4.pdf", 10),
    ("instagram_photos 5", "instagram_photos_5.pdf", 12),
    ("instagram_photos 6", "instagram_photos_6.pdf", 20),
]
IMAGE_PATTERN = re.compile(r"^photo_(\d+)\.(?:jpe?g|png|tiff?)$", re.IGNORECASE)


def numeric_images(folder: Path) -> list[Path]:
    found: list[tuple[int, Path]] = []
    for path in folder.iterdir():
        if not path.is_file():
            continue
        match = IMAGE_PATTERN.match(path.name)
        if match:
            found.append((int(match.group(1)), path))
    found.sort(key=lambda item: item[0])
    numbers = [number for number, _ in found]
    expected = list(range(1, len(found) + 1))
    if numbers != expected:
        raise RuntimeError(
            f"{folder.name}: image sequence is not continuous; found {numbers}"
        )
    return [path for _, path in found]


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    built: list[Path] = []
    total_pages = 0

    for folder_name, pdf_name, expected_count in FOLDERS:
        source = ROOT / folder_name
        if not source.is_dir():
            raise FileNotFoundError(f"Source folder missing: {source}")

        images = numeric_images(source)
        if len(images) != expected_count:
            raise RuntimeError(
                f"{folder_name}: expected {expected_count} images, found {len(images)}"
            )

        destination = OUTPUT / pdf_name
        pdf_bytes = img2pdf.convert([str(image) for image in images])
        destination.write_bytes(pdf_bytes)

        reader = PdfReader(str(destination), strict=True)
        if len(reader.pages) != expected_count:
            raise RuntimeError(
                f"{pdf_name}: expected {expected_count} pages, got {len(reader.pages)}"
            )

        # Each page must retain the source image's aspect ratio (no cropping/stretching).
        for image_path, page in zip(images, reader.pages, strict=True):
            from PIL import Image

            with Image.open(image_path) as image:
                image_ratio = image.width / image.height
            page_ratio = float(page.mediabox.width) / float(page.mediabox.height)
            if abs(image_ratio - page_ratio) > 0.002:
                raise RuntimeError(
                    f"Aspect ratio changed in {pdf_name}: {image_path.name}"
                )

        built.append(destination)
        total_pages += len(reader.pages)
        print(f"OK: {destination.relative_to(ROOT)} — {len(reader.pages)} pages")

    archive = OUTPUT / "instagram_photos_all_pdfs.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for pdf_path in built:
            bundle.write(pdf_path, arcname=pdf_path.name)

    if total_pages != 78:
        raise RuntimeError(f"Expected 78 total pages, generated {total_pages}")

    print(f"SUCCESS: {len(built)} PDFs, {total_pages} pages")
    print(f"ZIP: {archive.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
