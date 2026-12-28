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

## ادامه توسعه — 2026-12-28

- ۱۷ مدل جدید با داده واقعی در سه مخزن محصول آموزش و فایل‌های مدل در محیط تحقیقاتی محلی خوانده شدند. سه مجموعه رسمی UCI (فولاد 35,040، توربین 36,733، هیدرولیک 2,205) دانلود و بررسی شدند؛ داده و وزن‌ها به Git ارسال نشده‌اند، کد/هش/نتیجه/دستور بازتولید ثبت شده‌اند.
- iEMS: https://github.com/parsasohrab1/khalij-Intelligent-Energy-Carbon-and-Sustainability-Management-System/commit/a57ee04febf8a16bae92201506656991a736796d
- توربین: https://github.com/parsasohrab1/digital-twine-gas-turbine/commit/eb5069e8c8d19462ea8c1fb4ad530bd1cd9e5dbc
- CBM: https://github.com/parsasohrab1/inno---inteligent---ref---park-naft/commit/2570932f813c1bbe0af50ebbe6f55d63c3f9d611
- بسته اصلاح APEN-D-26-33173 در مخزن مقالات: https://github.com/parsasohrab1/articles-products-dev/commit/18dea71fd6ad8f838232727f94fda76b1fab2a5f (ثبت جدید یا ارسال نشده). SteelMind فقط شاهد مشترک انرژی iEMS دارد؛ ریپوی مستقل احراز نشده. شمارش مدل بین محصول تکرار نشده است.
- ضعف‌های اصلی: NOx از baseline ضعیف‌تر، مدل شیر سالم را اغلب غلط طبقه‌بندی می‌کند، پیش‌بینی پیک فولاد recall=0.60 دارد؛ هیچ TRL5 جدید تأییدشده نیست. وضعیت پنج پیشنهاد قبلی حفظ شده است. اعتبارسنجی محیط مرتبط و نصب عملیاتی هنوز انجام نشده‌اند.

همگام‌سازی تکمیلی: head رجیستری مقالات ۲۳۱ ردیفی و داشبورد ۳۳ محصول بررسی شد؛ ControlTune، ClinCal، Smart Triage، OmicsGuard، TeleCare-AI و LeakGraph به پوشش اضافه شدند. هر شش پرونده مقاله موجود دارند، پنج پیشنهاد قبلی بدون تغییر در وضعیت ارسال محفوظ‌اند. پنج مورد دارای شواهد قبلی واقعی (آموزش تازه این مرحله نیست)، LeakGraph با مانع دانلود HTTP 403 بدون آموزش واقعی. شواهد مفصل هم‌زمان iLift، ApexAsset و Process Twin حفظ شد.

## ادامه توسعه — دور بعدی 2026-12-28

- 12 مدل جدید: LeakGraph (3)، NOx (5)، شیر CBM (4). 33 محصول و 5 پیشنهاد مقاله بدون ارسال جدید حفظ شدند.
- LeakGraph: https://github.com/parsasohrab1/articles-LeakGraph-/commit/af79d15e9b980c2f92ed53e78c581e4045244fb9 — WDSEventDB داده واقعی CC BY 4.0 (25,165 ردیف و 3 آزمایش نشتی)، آرشیو و وزن منتخب در Git؛ آزمون مستقل run3 balanced accuracy 84.54%، recall 72.27%، FPR 3.19%. منبع Mendeley قبلی همچنان مسدود، داده جایگزین دریافت شد.
- NOx: https://github.com/parsasohrab1/digital-twine-gas-turbine/commit/e0b76ef1aa8278dbf9adef36603276a4c0d98eb1 — MAE 7.083 در آزمون گذشته‌نگر 2015؛ سابق 12.282؛ وزن منتخب و آرشیو UCI551 در Git. آموزش با داده جدیدتر؛ آزمون جدید مستقل لازم است.
- CBM: https://github.com/parsasohrab1/inno---inteligent---ref---park-naft/commit/2bda7e88cd9557b6833bdb7a98af627a08b2fc84 — 14 سنسور و 588 ویژگی، مدل HGB روی 523 چرخه قبلی 100%، نه آزمون مستقل تجهیز؛ مدل منتخب در Git، آرشیو بزرگ UCI447 محلی.
- بسته شواهد مقاله: https://github.com/parsasohrab1/articles-products-dev/commit/f03f3b943407521888914d98ef7ec0f74db1d223، ردیف‌های WRENG-8084/CMPB-D-26-10842 و NOx با شواهد محصول و اقدام بعدی تکمیل شدند؛ وضعیت ارسال و تاریخ مکاتبات بدون تغییر. هیچ TRL5 تأییدشده جدید یا استقرار عملیاتی ادعا نمی‌شود.
