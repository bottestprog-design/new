from pathlib import Path
import re, json, subprocess, shutil
import fitz

ROOT = Path(".")
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

FILES = [
    ("الوحدة_الثالثة.pdf", "الوحدة الثالثة"),
    ("الوحدة_الرابعة.pdf", "الوحدة الرابعة"),
    ("الوحدة_الخامسة.pdf", "الوحدة الخامسة"),
]
YEAR_RE = re.compile(r"(?:19|20)\s*\d{2}\s*[/\\-]\s*(?:19|20)\s*\d{2}|20\d{2}")
ROUND_RE = re.compile(r"الدور\s*(?:الأول|الاول|الثاني|الثانى)|الدور\s*الأول|الدور\s*الثاني")
ANSWER_RE = re.compile(r"نموذج\s*الإجابة|نموذج\s*الاجابة|الإجابات|الاجابات|إجابة\s*الاختبار|مفتاح\s*الإجابة|الإجابة\s*النموذجية")
EXAM_RE = re.compile(r"امتحان|اختبار|الاختبار|الامتحان|نهاية\s*الفصل|الفصل\s*الدراسي")
def norm(s):
    return re.sub(r"\s+", " ", s).strip()

def page_text(page):
    txt = norm(page.get_text("text"))
    if len(txt) >= 260:
        return txt, "embedded"
    pix = page.get_pixmap(matrix=fitz.Matrix(2.4, 2.4), alpha=False)
    png = OUT / "_ocr_page.png"
    pix.save(png)
    try:
        result = subprocess.run(
            ["tesseract", str(png), "stdout", "-l", "ara+eng", "--psm", "6"],
            capture_output=True, text=True, check=True, timeout=90
        )
        return norm(result.stdout), "ocr"
    finally:
        png.unlink(missing_ok=True)

def main():
    inventory = ["فهرس OCR لملفات الوحدات الثلاث", "=" * 48]
    meta = {}
    source_dir = OUT / "_source_pdfs"
    source_dir.mkdir(exist_ok=True)
    for filename, unit in FILES:
        src = ROOT / filename
        if src.exists():
            shutil.copy2(src, source_dir / filename)
        path = ROOT / filename
        if not path.exists():
            inventory.append(f"\n[ملف غير موجود] {filename}")
            continue
        doc = fitz.open(path)
        rows = []
        inventory.append(f"\n\n{unit} — {filename} — عدد الصفحات: {len(doc)}")
        for i, page in enumerate(doc):
            txt, method = page_text(page)
            years = sorted(set(YEAR_RE.findall(txt)))
            rounds = sorted(set(ROUND_RE.findall(txt)))
            answers = ANSWER_RE.findall(txt)
            exams = EXAM_RE.findall(txt)
            rows.append({
                "page": i + 1, "chars": len(txt), "method": method,
                "years": years, "round_terms": rounds,
                "answer_markers": len(answers), "exam_markers": len(exams),
                "text": txt
            })
            inventory.append(
                f"\n\n[صفحة {i+1} | {method} | حروف {len(txt)} | سنوات={years} | دور={rounds} | إجابة={len(answers)} | اختبار={len(exams)}]\n{txt[:1600]}"
            )
        meta[unit] = {"file": filename, "pages": len(doc), "rows": rows}
    (OUT / "page_inventory.txt").write_text("\n".join(inventory), encoding="utf-8")
    (OUT / "page_inventory.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(inventory))
    print(f"\nOCR inventory generated for {len(meta)} units.")

if __name__ == "__main__":
    main()
