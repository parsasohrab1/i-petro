from __future__ import annotations
import csv, json, re
from pathlib import Path
from urllib.parse import quote
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "outputs/letters/فهرست-نامه-ها-شستا-و-حفاری.csv"
OUT = ROOT / "data/letters_registry.json"
PAGE = ROOT / "platform/index.html"
items = []
with SOURCE.open(encoding="utf-8-sig", newline="") as fh:
    for row in csv.DictReader(fh):
        rel = (row.get("فایل") or "").strip().replace("\\", "/")
        if not rel or not (ROOT / "outputs/letters" / rel).is_file():
            continue
        identity = "soshiant" if "سوشیانت" in (row.get("سربرگ") or "") else "ir"
        items.append({"id": f"{row.get('گروه','')}-{row.get('ردیف','')}", "company": row.get("شرکت", "").strip(), "group": row.get("گروه", "").strip(), "sector": row.get("حوزه", "").strip(), "identity": identity, "filename": Path(rel).name, "file": rel, "url": "https://raw.githubusercontent.com/parsasohrab1/i-petro/main/outputs/letters/" + quote(rel, safe="/"), "sent_date": row.get("تاریخ ارسال", "").strip() or None, "source": "repo-letter-manifest"})
OUT.write_text(json.dumps({"version": 1, "generated_from": str(SOURCE.relative_to(ROOT)), "count": len(items), "items": items}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
html = PAGE.read_text(encoding="utf-8")
start, end = "  // BEGIN GENERATED LETTER FILE REGISTRY\n", "  // END GENERATED LETTER FILE REGISTRY\n"
block = start + "  const LETTER_FILES = Object.freeze(" + json.dumps(items, ensure_ascii=False, separators=(",", ":")) + ");\n" + end
a, b = html.index(start), html.index(end, html.index(start)) + len(end)
PAGE.write_text(html[:a] + block + html[b:], encoding="utf-8")
print(f"Embedded {len(items)} letter files")
