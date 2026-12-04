from docx import Document
from pathlib import Path
paths = [
 Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\articles\submission-archive\rereg-from-scratch\01-hydrogate\hydrology-4687792.docx"),
 Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\articles-products-dev\فایل مقالات اصلاح شده\نسخه-ارسالی-الزویر\hydrology-4687792.docx"),
]
for p in paths:
    print("===", p, "exists", p.exists(), "===")
    if not p.exists():
        continue
    d = Document(str(p))
    texts = []
    for para in d.paragraphs:
        t = para.text.strip()
        if t:
            texts.append(t)
    print("\n".join(texts[:80]))
    print("---TOTAL PARAS", len(texts), "---")
