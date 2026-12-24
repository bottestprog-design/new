from pathlib import Path
import re, json, csv, zipfile
import fitz

ROOT = Path(".")
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

FILES = [
    ("الوحدة_الثالثة.pdf", "الوحدة الثالثة"),
    ("الوحدة_الرابعة.pdf", "الوحدة الرابعة"),
    ("الوحدة_الخامسة.pdf", "الوحدة الخامسة"),
]
YEAR_RE = re.compile(r"(?:20)?(?:1[89]|2[0-9])\s*[/\\-]\s*(?:20)?(?:1[89]|2[0-9])|20\d{2}\s*[/\\-]\s*20\d{2}")
ROUND_RE = re.compile(r"الدور\s*(?:الأول|الاول|الثاني|الثانى)|الدورين|الفصل\s*الدراسي")
ANSWER_RE = re.compile(r"نموذج\s*الإجابة|نموذج\s*الاجابة|الإجابات|الاجابات|إجابة\s*الاختبار|مفتاح\s*الإجابة")
EXAM_RE = re.compile(r"امتحان|اختبار|الاختبار|الامتحان|نهاية\s*الفصل|الفصل\s*الدراسي")
def norm(s):
    return re.sub(r"\s+", " ", s).strip()

def main():
    inventory = ["فهرس تحليل ملفات الوحدات الثلاث", "=" * 42]
    meta = {}
    for filename, unit in FILES:
        path = ROOT / filename
        if not path.exists():
            inventory.append(f"\n[ملف غير موجود] {filename}")
            continue
        doc = fitz.open(path)
        rows = []
        inventory.append(f"\n\n{unit} — {filename} — عدد الصفحات: {len(doc)}")
        for i, page in enumerate(doc):
            txt = norm(page.get_text("text"))
            years = sorted(set(YEAR_RE.findall(txt)))
            rounds = sorted(set(ROUND_RE.findall(txt)))
            answers = ANSWER_RE.findall(txt)
            exams = EXAM_RE.findall(txt)
            # Keep a compact page synopsis to discover exact start/end pages and labels.
            head = txt[:520]
            rows.append({
                "page": i + 1, "chars": len(txt), "years": years,
                "round_terms": rounds, "answer_markers": len(answers),
                "exam_markers": len(exams), "text": txt
            })
            if years or rounds or answers or (exams and (i < 3 or len(txt) < 1200)):
                inventory.append(
                    f"\n[صفحة {i+1} | حروف {len(txt)} | سنوات={years} | دور={rounds} | إجابة={len(answers)} | اختبار={len(exams)}]\n{head}"
                )
        meta[unit] = {"file": filename, "pages": len(doc), "rows": rows}
    (OUT / "page_inventory.txt").write_text("\n".join(inventory), encoding="utf-8")
    (OUT / "page_inventory.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(inventory[:1200]))
    print(f"\nInventory generated for {len(meta)} units.")

if __name__ == "__main__":
    main()
