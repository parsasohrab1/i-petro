from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "platform" / "index.html"

def test_tire_industry_group_is_available():
    text = INDEX.read_text(encoding="utf-8")
    assert '["tire","صنعت تایر"]' in text
    assert 'tire:{label:"کارخانه‌های صنعت تایر و تیوب"' in text
    assert 'tire:{n:"صنعت تایر و تیوب"' in text

def test_all_companies_from_tire_guide_are_present():
    text = INDEX.read_text(encoding="utf-8")
    names = [
        "گروه صنعتی بارز", "لاستیک بارز کردستان", "آرتاویل تایر (گلدستون)",
        "سبلان تایر", "کویر تایر", "مجتمع صنایع لاستیک یزد (یزدتایر)",
        "شرکت تولیدی ایران تایر", "لاستیک دنا", "ایران یاسا تایر و رابر",
        "پارس‌تایر", "لاستیک البرز (کیان تایر)", "لاستیک خوزستان (تیوب‌ساز)",
        "پروژه آریا تایر هامون",
    ]
    assert all(f'["{name}","tire"' in text for name in names)

def test_tire_product_scope_and_r_and_d_are_defined():
    text = INDEX.read_text(encoding="utf-8")
    for term in [
        "دوقلوی دیجیتال", "اختلاط آمیزه", "اکستروژن", "پخت/ولکانش",
        "پیش‌بینی کیفیت", "نگهداری پیش‌بینانه", "واحد تحقیق و توسعه",
        "دانش‌بنیان شدن", "تولید تجاری و مدیرعامل تأیید نشده",
    ]:
        assert term in text
