# ممیزی سبد محصولات و پوشش مقاله — 2026-12-28

- دامنه: ۲۳ محصول کاتالوگ و ۴ بسته توسعه مستقل؛ i-Petro سامانه مدیریت داخلی شرکت است و TRL ندارد.
- منابع: data/articles_registry_rows.json (174 ردیف، 2026-12-28T14:00+00:00)، تطبیق هدفمند ایمیل و شواهد مخزن.
- سابقه ارسال/ثبت: ۲۱؛ تنها چکیده: ۱؛ ثبت مستقل احراز نشده یا انتساب مبهم: ۵. این شواهد نشانه پذیرش یا فعال بودن پرونده نیست. پیشنهادها ثبت نشده‌اند و auto_submit=false است.
- مسیر داشبورد: Articles → وضعیت کلی مقالات، و زیرتب پوشش مقاله محصولات؛ Products Basket → داده‌ی واقعی و ارتقای TRL.
- داده: مالک سامانه باید داده واقعی/مجوز، هش، split بدون نشت، baseline، مدل قابل بازتولید، آزمون محیط مرتبط و تأیید متخصص را برای هر محصول ثبت کند. داده عمومی تنها دلیل TRL5 نیست.
- سه benchmark تازه: Gas Grid (12 فایل خام ENTSOG، 6 مدل)، HVAC (یک فایل روزانه مشتق‌شده از کنتور واقعی، 4 مدل)، NeuroPredict (195 رکورد صوتی UCI از نسخه عمومی mirror، 2 مدل گروه‌بندی‌شده). هیچ‌کدام TRL اظهارشده قبلی را به TRL5 تأییدشده تغییر نمی‌دهند. اختلاف 32 گروه شناسه در فایل با 31 فرد مستند UCI حل نشده؛ این آزمون ادعای اعتبار بالینی ندارد. مدل‌ها در فضای اجرایی محلی ذخیره شدند؛ داده خام و فایل مدل به Git عمومی ارسال نشده‌اند.
- Gas Grid: https://github.com/parsasohrab1/Gas-supply-and-demand-optimization-software-system/commit/525d9ddf5c2d820fcbf69fa8e1c7f35a04d24db4
- HVAC: https://github.com/parsasohrab1/inno-HVAC-efficiency-10-/commit/1590ce19c8e3b406bcbb77c3d1bf1c4c53930b0d
- NeuroPredict: https://github.com/parsasohrab1/NPA---Neuro-Predict-Ai/commit/5b0bb70128d6fee1105c10525c14b530c05667fa
- محدودیت: میزبان عملیاتی آفلاین بود؛ نسخه deployed، داده‌های محرمانه و رجیستری پویا در میزبان مستقل از Git بررسی نشده‌اند. برای بقیه محصولات شواهد موجود و دروازه توسعه ثبت شده، آموزش/تأیید جدید ادعا نمی‌شود.
- بررسی: `python -m unittest discover -s tests -p test_product_article_coverage.py` و syntax check هر script داشبورد.

داده‌های ماشین‌خوان: `data/product_article_coverage.json` و `data/product_trl5_backlog.json`. هیچ وضعیت پورتال یا مقاله ارسال‌شده با این ممیزی تغییر نکرده است.
