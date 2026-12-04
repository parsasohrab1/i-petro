import json, re
from pathlib import Path
p = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\articles_reject_audit.json")
audit = json.loads(p.read_text(encoding="utf-8"))
# hydrogate already done; stamp policy onto ready items that have known reasons
out = []
for item in audit.get("ready", []):
    reason = item.get("reason") or ""
    themes = []
    low = reason.lower()
    if "نوآوری" in reason or "novelty" in low:
        themes.append("novelty")
    if "جذابیت" in reason or "سطح علمی" in reason or "significance" in low:
        themes.append("significance")
    if "scope" in low or "حوزه" in reason or "rebrand" in low:
        themes.append("scope")
    if "انتقال" in reason or "transfer" in low:
        themes.append("transfer_offer")
    if "تفصیلی" in reason or "ثبت نشده" in reason:
        themes.append("need_email_letter")
    if not themes:
        themes.append("unspecified_desk_or_content")
    out.append({
        "no": item.get("no"),
        "journal": item.get("journal"),
        "reg": item.get("reg"),
        "title": item.get("title"),
        "reason_fa": reason,
        "remediation_themes": themes,
        "product_folder": item.get("product_folder"),
    })
path = Path(r"C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\i petro\i-petro\data\articles_reject_reason_map.json")
path.write_text(json.dumps({"updated":"2026-12-04","items":out,"rule":"Every rewrite must map reject themes to concrete MS changes before portal submit."}, indent=2, ensure_ascii=False), encoding="utf-8")
print("mapped", len(out))
for x in out[:8]:
    print(x["no"], x["journal"], x["remediation_themes"])
