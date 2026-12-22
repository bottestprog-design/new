#!/usr/bin/env python3
"""Inspect original PDFs on the GitHub runner without modifying source files."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "inspection"
INPUTS = ROOT / "build" / "inputs"
OUT.mkdir(parents=True, exist_ok=True)
INPUTS.mkdir(parents=True, exist_ok=True)

SOURCES = {
    "question_bank": "بنك أسئلة الاختبارات النهائية 2021-2026 مصنفة بالدروس (مع الإجابة).pdf",
    "merged_exams": "دمج امتحانات 12 هذا وطني 2026م أ.عمر العزري.pdf",
    "design_reference": "الوحده الاولى.pdf",
}

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def page_text(page) -> str:
    try:
        return page.get_text("text", sort=True)
    except Exception:
        return page.get_text("text")

def render_contact_sheets(doc, stem: str) -> list[str]:
    width, height, cols, rows = 250, 330, 5, 4
    per_sheet = cols * rows
    created = []
    font = ImageFont.load_default()
    for start in range(0, doc.page_count, per_sheet):
        sheet = Image.new("RGB", (cols * width, rows * (height + 26)), "white")
        draw = ImageDraw.Draw(sheet)
        end = min(start + per_sheet, doc.page_count)
        for pno in range(start, end):
            page = doc.load_page(pno)
            pix = page.get_pixmap(matrix=fitz.Matrix(0.35, 0.35), alpha=False)
            im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            im.thumbnail((width - 8, height - 8))
            slot = pno - start
            x = (slot % cols) * width
            y = (slot // cols) * (height + 26)
            sheet.paste(im, (x + (width - im.width)//2, y + 4))
            draw.text((x + 8, y + height + 2), f"PDF page {pno+1}", fill="black", font=font)
        name = f"{stem}_contact_{start+1:04d}-{end:04d}.jpg"
        sheet.save(OUT / name, quality=82, optimize=True)
        created.append(name)
    return created

def main():
    inventory = {
        "project": "Watani lesson question bank",
        "mode": "source inspection only; no questions invented and no originals altered",
        "sources": {},
    }
    for key, filename in SOURCES.items():
        path = ROOT / filename
        if not path.exists():
            matches = list(ROOT.glob("*.pdf"))
            norm = lambda s: re.sub(r"[\W_]+", "", s.casefold())
            target = norm(filename)
            found = next((p for p in matches if norm(p.name) == target), None)
            if found is None:
                raise FileNotFoundError(f"Source PDF missing: {filename}")
            path = found
        copied = INPUTS / path.name
        shutil.copy2(path, copied)
        doc = fitz.open(path)
        stem = key
        text_path = OUT / f"{stem}_pages.txt"
        text_chars = 0
        pages_with_text = 0
        with text_path.open("w", encoding="utf-8") as f:
            for i in range(doc.page_count):
                text = page_text(doc.load_page(i))
                text_chars += len(text)
                if text.strip():
                    pages_with_text += 1
                f.write(f"\n\n===== PDF PAGE {i+1} / {doc.page_count} =====\n")
                f.write(text)
        contacts = render_contact_sheets(doc, stem)
        inventory["sources"][key] = {
            "filename": path.name,
            "bytes": path.stat().st_size,
            "sha256": sha256(path),
            "pages": doc.page_count,
            "pages_with_extractable_text": pages_with_text,
            "extracted_characters": text_chars,
            "text_file": text_path.name,
            "contact_sheets": contacts,
            "metadata": doc.metadata,
        }
        doc.close()
        print(f"{key}: {inventory['sources'][key]['pages']} pages, {text_chars} extracted characters")
    (OUT / "inventory.json").write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Inspection completed: {OUT}; source copies: {INPUTS}")

if __name__ == "__main__":
    main()
