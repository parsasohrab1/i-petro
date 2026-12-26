# Manuscript Integrity Gate — i-Petro integration

The evidence-first quality gate is documented at [MANUSCRIPT_INTEGRITY_GATE.md](docs/articles/MANUSCRIPT_INTEGRITY_GATE.md). Its machine-readable policy is [manuscript_quality_gate_policy.json](data/manuscript_quality_gate_policy.json), and the read-only first-pass DOCX inventory utility is [agent/manuscript_quality_gate.py](agent/manuscript_quality_gate.py).

The standalone product specification and roadmap are maintained in [articles-products-dev/quality-gate](https://github.com/parsasohrab1/articles-products-dev/tree/main/quality-gate).

Important: the initial scanner is deliberately conservative. It reports presence hints only and leaves every scientific criterion as NOT_ASSESSED until the manuscript, source data, references and linked product evidence are reviewed. It never rewrites manuscript files or changes editorial/portal status.

Run locally from the i-Petro root:
`python -m unittest tests.test_manuscript_quality_gate`
`python agent/manuscript_quality_gate.py articles --output outputs/manuscript_quality_gate_report.json`

---

# Overseas Market Development
ایجنت توسعه‌ی بازار – Parsa International Group, Istanbul

ایجنتی که هر روز مناقصه‌ها و RFPهای بین‌المللی مرتبط با محصولات هوشمند شرکت را پیدا می‌کند و امکان شرکت در آن‌ها را بررسی می‌کند. برای هر فرصت، بسته‌ی اقدام آماده می‌کند: یا نامه‌ی شرکت مستقیم، یا ایمیل یافتن شریک تجاری همراه با پیش‌نویس تفاهم‌نامه. در پایان به شما خبر می‌دهد و هر RFP را تا نهایی شدن پیگیری می‌کند.

> English summary at the end of this file.

---

## فهرست
1. [چه کاری انجام می‌دهد](#۱-چه-کاری-انجام-میدهد)
2. [معماری و جریان کار](#۲-معماری-و-جریان-کار)
3. [ساختار پوشه‌ها](#۳-ساختار-پوشهها)
4. [راه‌اندازی آنلاین روی GitHub Actions](#۴-راهاندازی-آنلاین-روی-github-actions)
5. [اجرای محلی روی ویندوز](#۵-اجرای-محلی-روی-ویندوز)
6. [دستورها و پیگیری RFP تا نهایی شدن](#۶-دستورها-و-پیگیری-rfp-تا-نهایی-شدن)
7. [تنظیمات: حوزه‌ها، محصولات و منابع](#۷-تنظیمات-حوزهها-محصولات-و-منابع)
8. [خروجی‌ها](#۸-خروجیها)
9. [هزینه](#۹-هزینه)
10. [امنیت، حریم خصوصی و انطباق](#۱۰-امنیت-حریم-خصوصی-و-انطباق)
11. [عیب‌یابی](#۱۱-عیبیابی)
12. [نقشه‌ی راه](#۱۲-نقشهی-راه)
13. [English summary](#english-summary)

---

## ۱. چه کاری انجام می‌دهد

| مرحله | کار ایجنت | خروجی برای شما |
|---|---|---|
| استخراج | **بین‌المللی:** TED (اتحادیه اروپا)، بانک جهانی، Find a Tender (بریتانیا) · **داخلی:** سامانه ستاد (setadiran.ir)، فقط حوزه‌ی هوش مصنوعی | — |
| غربالگری | حذف موارد نامرتبط با کلیدواژه‌های حوزه‌های فعالیت و مهلت (حداقل ۷ روز باقی‌مانده) | فهرست فرصت‌های مرتبط در داشبورد |
| تحلیل (Claude) | سنجش تناسب با محصولات شرکت، استخراج الزامات و تصمیم درباره‌ی امکان شرکت، با این فرض که شرکت **هیچ سابقه‌ی اجرایی** در هوشمندسازی ندارد | خلاصه‌ی فارسی، الزامات، ملاحظات انطباق، گام‌های بعدی |
| شرکت مستقیم (`direct`) | نگارش نامه‌ی ابراز علاقه یا Cover Letter و چک‌لیست مدارک | پیش‌نویس در **Drafts وب‌میل** + فایل Word چک‌لیست |
| نیاز به شریک (`partner_required`) | جست‌وجوی ۳ تا ۵ شرکت مناسب در کشور هدف، نگارش ایمیل همکاری و تنظیم **تفاهم‌نامه‌ی همکاری در مناقصه (Teaming MoU)** | پیش‌نویس ایمیل در **Drafts وب‌میل** با پیوست MoU (Word) |
| غیرقابل‌انجام (`not_feasible`) | کنار گذاشتن مورد با ذکر دلیل | — |
| اعلان | پیام تلگرام و/یا ایمیل: «اسکن انجام شد – فلان نیاز در فلان کشور در انتظار شماست» | پیام روزانه |
| شرایط در یک نگاه | استخراج قیمت (برآورد یا قیمت پایه)، شرایط ضمانت‌نامه، شرایط رزومه، رفرنس و نمونه‌کار، و شرایط پذیرش شرکت‌های بین‌المللی | تب «شرایط شرکت در مناقصه در یک نگاه» |
| پیگیری | ثبت وضعیت هر RFP و یادآوری مهلت‌ها در ۱۴، ۷، ۳ و ۱ روز مانده | داشبورد فارسی |

### داشبورد: چهار صفحه
| صفحه | منبع | تب‌ها | به‌روزرسانی |
|---|---|---|---|
| **Iran AI Projects** (پروژه‌های هوش مصنوعی ایران) | سامانه ستاد + سامانه ساتع – فقط فراخوان‌های حوزه‌ی هوش مصنوعی | فرصت‌ها · شرایط شرکت در مناقصه در یک نگاه | روزانه |
| **Overseas AI Projects** (بازار بین‌المللی) | TED، بانک جهانی، Find a Tender | فرصت‌ها · شرایط در یک نگاه · **شرکای کشورهای ستاره‌دار** | روزانه (شرکا: هفتگی برای هر کشور) |
| **Web Design & SEO Projects** (طراحی سایت و سئو) | درخواست‌های طراحی سایت و سئو از همه‌ی منابع داخلی و بین‌المللی، با کشور مبدأ | فرصت‌ها · شرایط در یک نگاه | روزانه |
| **AI Events** (رویدادهای هوش مصنوعی و اختراعات) | تقویم رویدادهای ایران/جهان + بانک ۲۳ مسابقه و نمایشگاه بین‌المللی اختراعات، شرط پتنت، پذیرش نمونه اولیه و تناسب محصولات | ایران · جهان · مسابقات جهانی اختراعات · همه | روزانه/بازبینی دستی |
| **AI Investors & Accelerators** (سرمایه‌گذاران و شتاب‌دهنده‌ها) | ۳۳ صندوق خطرپذیر، سرمایه‌گذار شرکتی و شتاب‌دهنده (تحقیق‌شده با منبع) + جست‌وجوی هفتگی | همه · صندوق خطرپذیر · سرمایه‌گذار شرکتی · شتاب‌دهنده | هفتگی |
| **Project Tracking** (روند پیگیری) | همه‌ی پروژه‌های فعال داخلی، بین‌المللی و طراحی سایت | همه · بدون مسئول · سررسیدشده | با هر تغییر |

- **شرایط در یک نگاه:** قیمت پیشنهادی یا برآورد، شرایط ضمانت‌نامه، شرایط رزومه، رفرنس و نمونه‌کار، و شرایط پذیرش شرکت‌های بین‌المللی.
- **بخش دولتی یا خصوصی:** برای همه‌ی RFPها مشخص است، مثل دولتی، شرکت دولتی/عمومی، سازمان بین‌المللی یا خصوصی دارای حقوق ویژه. در TED از نوع حقوقی خریدار و در ستاد از نام دستگاه استخراج می‌شود.
- **طراحی سایت:** برای مشتریان داخل ایران، پیشنهاد پیش‌فرض «طراحی سایت + سئو» است.
- **جوایز جهانی پزشکی:** در AI Events → «جوایز جهانی پزشکی»، ۱۵ جایزه/مسیر معتبر از نوبل پزشکی، لاسکر، گایردنر، بریک‌ترو، ولف، شاو، ملک فیصل، شوبرگ، WHO و جوایز محصول‌محور سلامت فهرست شده‌اند. مسیر پژوهشی و مسیر محصول از هم تفکیک شده‌اند؛ نقشه راه ۶ مرحله‌ای، تناسب محصولات پزشکی پتروپالاتوس، شواهد موردنیاز، محدودیت نامزدی و منابع رسمی در `data/medical_awards_seed.json` آمده است. این بخش وعده مدال یا جایزه نمی‌دهد؛ معیار آن دستاورد علمی/بالینی مستقل و اثر واقعی است.
- **رویدادها:** هر رویداد شامل تاریخ (با لینک منبع)، حوزه، دلیل اهمیت و نحوه‌ی مشارکت است. در AI Events → «مسابقات جهانی اختراعات»، شرط پتنت، پذیرش نمونه اولیه، مهلت و تناسب محصولات پتروپالاتوس ثبت شده است. وضعیت موارد تقویم عمومی را با `python -m agent event <id> registered` ثبت کنید. منبع مسابقات: `data/patent_competitions_seed.json`؛ راهنما: `docs/PATENT_COMPETITIONS.md`.
- **مسابقات و هکاتون‌های هوش مصنوعی جهان:** در AI Events → «مسابقات و هکاتون‌های هوش مصنوعی»، مهلت‌ها، جایزه، شرایط شرکت، لینک منبع/ثبت‌نام و امتیاز تناسب با محصولات پتروپالاتوس نمایش داده می‌شود. داده مرجع: `data/ai_competitions_seed.json`؛ راهنما: `docs/AI_COMPETITIONS.md`.

### بورسیه‌ی فول‌فاند (ارشد و دکتری، بدون چین و روسیه)
فهرست تحقیق‌شده در `scholarships_seed.json` است و هر روز با جست‌وجوی وب Claude به‌روز می‌شود (بریتانیا و اروپا در اولویت). هر اجرا سه فایل Word در `outputs/` می‌سازد: `SCHOLARSHIPS_OPPORTUNITIES.docx` (فرصت‌ها بر اساس کشور و مهلت)، `SCHOLARSHIP_OWNER_TODO.docx` (کارهای شما) و `DERBY_AI_PHD_APPLICATION_KIT.docx` (پیش‌نویس‌های انگلیسی). اجرای دستی: `python -m agent scholarship [--no-llm]`؛ تغییر وضعیت: `python -m agent scholarship --set ID applied`.

### روند پیگیری پروژه‌ها (Project Tracking)
برای هر پروژه ثبت می‌شود: **مسئول پیگیری**، **مرحله‌ی پیگیری**، **اقدام بعدی و تاریخ آن**، و تاریخچه‌ی یادداشت‌ها. مراحل به این ترتیب‌اند:
`identified` شناسایی ← `documents` دریافت مدارک ← `partner_email` ارسال ایمیل به شریک تجاری ← `partner_meeting` پاسخ یا جلسه با شریک ← `mou` امضای تفاهم‌نامه ← `proposal` تهیه‌ی پروپوزال ← `submitted` ارسال پیشنهاد ← `result` اعلام نتیجه
```bash
python -m agent track WB-OP00465889 --owner "Narges Farahani" --stage documents --next "دریافت اسناد از سایت بانک جهانی" --date 2026-10-25 --note "ثبت‌نام انجام شد"
```
- **به‌روزرسانی خودکار:** وقتی ایجنت ایمیل شریک و MoU را آماده می‌کند، مرحله خودکار «ارسال ایمیل به شریک تجاری» می‌شود. برای مسیر شرکت مستقیم، مرحله «دریافت مدارک» می‌شود.
- **یادآوری:** اقدام‌هایی که تاریخشان رسیده یا گذشته، هر روز در پیام تلگرام با نام مسئول یادآوری می‌شوند.
- **اعضای تیم:** فهرست اعضا در `config.json` ← `team` است.

### تولیدکنندگان بدون سایت (تب سوم صفحه‌ی Web Design & SEO Projects)
فهرست هفتگی تولیدکنندگانی که در سایت‌های آگهی آگهی می‌دهند ولی وب‌سایت ندارند، برای تماس تلفنی و پیشنهاد «طراحی سایت + سئو». ستون‌ها: نام یا مسئول، حوزه‌ی فعالیت، شهر، شماره تماس، منبع و وضعیت.
- **sellfree.ir:** آگهی‌های جدید بررسی می‌شوند. فقط آگهی‌دهندگانی ثبت می‌شوند که تولیدکننده‌اند و در آگهی‌شان وب‌سایت ندارند. نام، موبایل، تلفن و شهر همان‌هایی است که خودشان در بخش تماس آگهی منتشر کرده‌اند.
- **abcagahi.ir:** شماره فقط پس از ورود نمایش داده می‌شود. برای همین فقط عنوان و لینک آگهی ثبت می‌شود، مگر اینکه آگهی‌دهنده خودش شماره را در عنوان آگهی نوشته باشد.
- **منابع حذف‌شده:** دیوار و شیپور (شماره فقط پس از ورود)، دیجی‌کالا (شماره‌ی فروشنده منتشر نمی‌شود)، iranniaz.com (دامنه‌ی فروشی) و irantejarat (در دسترس نبود). ایجنت ورود، دکمه‌ی «نمایش شماره» یا کپچا را دور نمی‌زند و درخواست‌ها را با فاصله ارسال می‌کند.
- **درخواست عدم تماس:** اگر مخاطبی نخواست تماس بگیرید، دستور `python -m agent lead <id> do_not_call` را اجرا کنید. شماره‌اش حذف می‌شود و دیگر در فهرست نمی‌آید.
- **سایر وضعیت‌ها:** `called` · `interested` · `proposal` · `won` · `not_interested`

### سرمایه‌گذاران و شتاب‌دهنده‌ها
برای هر سرمایه‌گذار این موارد نمایش داده می‌شود: مقر، حوزه‌های مرتبط با ما، مرحله و مبلغ سرمایه‌گذاری، اندازه‌ی صندوق یا بودجه، سرمایه‌گذاری‌های انجام‌شده، حوزه‌ی علاقه‌مندی، راه ارتباط (وب‌سایت، صفحه‌ی ارائه‌ی طرح، ایمیل منتشرشده توسط خود سرمایه‌گذار) و ملاحظات انطباق.
- **ثبت وضعیت مذاکره:** `python -m agent investor <id> contacted` (یا researching / meeting / due_diligence / term_sheet / declined).
- **ایمیل معرفی به سرمایه‌گذاران منتخب:** فهرست منتخب در `config.json` ← `selected_investors` است و با `python -m agent select <id>` یا `unselect` تغییر می‌کند. برای هر منتخب یک ایمیل معرفی اختصاصی در **Drafts وب‌میل** ذخیره می‌شود و نسخه‌ی پشتیبان آن در `outputs/investors/` قرار می‌گیرد. هفت پیش‌نویس اولیه (Revo، 212، Hub71، Aramco Ventures، Antler MENAP، Equinor و Shell) دستی نوشته شده‌اند و در `investor_drafts.json` هستند. منتخب‌های بعدی را Claude می‌نویسد. گیرنده فقط وقتی پر می‌شود که سرمایه‌گذار خودش ایمیلی منتشر کرده باشد. در غیر این صورت، کانال پیشنهادی (فرم تماس یا ثبت‌نام) در داشبورد آمده است.
- **انتخاب تسک / واگذاری (تب بازار):** تب «انتخاب تسک / واگذاری» فهرست تسک‌های تماس با سرمایه‌گذار (از درخواست‌های ثبت‌شده + تسک‌های دستی) را نشان می‌دهد. هر تسک با «برای انجام برمی‌دارم» یا «تعریف برای شخص دیگر» برداشته می‌شود؛ به‌محض انتخاب یا واگذاری، تسک **از فهرست حذف** و به‌صورت تسک واقعی در BPMS برای انجام‌دهنده ثبت می‌شود.
- **پیگیری روند پیشرفت (تب بازار):** چهار گام ثابت برای هر سرمایه‌گذار: ۱ ارسال ایمیل ← ۲ ارسال پیچ دک ← ۳ ارائه آنلاین یا جلسه آنلاین ← ۴ اقدام بعدی. هر گام با تاریخ و نام ثبت‌کننده ذخیره می‌شود. همین تب وضعیت اتصال Outlook / وب‌میل parsaint.group و پیش‌نمایش درفت ایمیل هر سرمایه‌گذار (با نام فایل پیچ دک ضمیمه) را نشان می‌دهد.
- **پیچ دک حرفه‌ای هر محصول:** برای هر محصولِ درخواست‌ها یک فایل PPTX حرفه‌ای در `outputs/pitch_decks/` ساخته می‌شود (اسلایدهای: کاور، مسئله و فرصت با داده‌ی بازار مستند، محصول، معماری، اعتبارسنجی و TRL با شواهد، بازار با ارجاع، نقشه‌ی راه و درخواست، تماس). شواهد واقعی: IntelliLift (Petrobras 3W، ۱٬۱۱۹ نمونه‌ی واقعی، FAR ۱۴.۷٪ در هدف ۱۰٪)، ApexAsset (NASA IMS، ۴ خرابی واقعی)، FIDPS (FORCE 2020، ۶۲ چاه)، HQCA (ChEMBL EGFR، ۳٬۸۸۴ ترکیب). بازتولید: `python scripts/generate_pitch_decks.py`.
- **درفت ایمیل با پیوست پیچ دک:** `python -m agent investor-outreach` همه‌ی پیچ دک‌ها را بازتولید می‌کند، برای هر سرمایه‌گذار درفت را از `info@parsaint.group` می‌نویسد (دستی‌ها دست‌نخورده می‌مانند)، فایل `.eml` با پیوست را در `outputs/investors/` می‌گذارد و اگر `IMAP_HOST/IMAP_USER/IMAP_PASSWORD` در `.env` تنظیم شده باشد، همه را در پوشه‌ی **Drafts صندوق info@parsaint.group** می‌نویسد. تست اتصال: `python -m agent investor-outreach --check`. هیچ ایمیلی ارسال نمی‌شود؛ ارسال فقط با خود شماست. نقشه‌ی درفت‌ها برای داشبورد با `python -m agent export-platform` به سند `settings/investor_mail` می‌رود.
- **ملاحظه‌ی تحریم:** بیشتر صندوق‌ها و شتاب‌دهنده‌های آمریکایی مشمول قوانین OFAC هستند. هر نوع مالکیت، مدیریت یا وابستگی ایرانی می‌تواند مانع سرمایه‌گذاری آن‌ها شود. پیش از مذاکره، ساختار مالکیت شرکت در ترکیه را با مشاور حقوقی بررسی کنید. گزینه‌های ترکیه و حوزه‌ی خلیج فارس (Revo، 212، Hub71، Aramco Ventures، Antler MENAP) معمولاً نقطه‌ی شروع عملی‌تری هستند.

### کشورهای ستاره‌دار و شریک‌یابی
1. روی ☆ کنار نام کشور در صفحه‌ی بین‌المللی بزنید تا روش کار را ببینید. نام کشور را در `config.json` ← `starred_countries` اضافه کنید (در GitHub ویرایش مستقیم ممکن است) یا دستور `python -m agent star "Pakistan"` را اجرا کنید.
2. در اجرای بعدی، ایجنت برای هر کشور ستاره‌دار حدود ۶ شرکت فعال در حوزه‌های مشابه را پیدا می‌کند. منبع، وب‌سایت شرکت‌ها و صفحه‌ی عمومی LinkedIn آن‌هاست که در نتایج جست‌وجو آمده. ایجنت وارد LinkedIn نمی‌شود و صفحه‌های آن را جمع‌آوری خودکار نمی‌کند.
3. برای هر شرکت یک **ایمیل اختصاصی با موضوع** نوشته می‌شود و در **Drafts وب‌میل parsaint.group** ذخیره می‌شود. **آدرس گیرنده** فقط وقتی پر می‌شود که شرکت یک ایمیل عمومی کسب‌وکار (مثل info@ یا sales@) را روی سایت خودش منتشر کرده باشد. لینک صفحه‌ی منبع در تب «شرکا» آمده است. ایمیل شخصی افراد جمع‌آوری یا حدس زده نمی‌شود.
4. بعد از ارسال، وضعیت را ثبت کنید: `python -m agent partner <key> sent` (یا replied / meeting / mou / not_interested).

### سامانه ساتع (sate.atf.gov.ir)
«سامانه اجرایی تقاضا و عرضه پژوهش و فناوری» است. شرکت‌های دولتی و بانک‌ها نیازهای پژوهشی و فناوری خود را در آن به فراخوان می‌گذارند. ایجنت هر روز فهرست عمومی نیازها را می‌خواند و فراخوان‌ها را در صفحه‌ی **Iran AI Projects** نمایش می‌دهد. چهار فیلتر اعمال می‌شود:
1. **پژوهش:** گروه تقاضا شامل «پژوهش»، مثل پژوهش کاربردی
2. **فناوری:** ماهیت تقاضا = «فناوری»
3. **دارای سررسید و زنده:** وضعیت «فعال» و مهلت ارسال پیشنهاده نگذشته
4. **هوش مصنوعی:** عنوان شامل واژه‌های هوش مصنوعی، داده، پایش هوشمند، سامانه پشتیبان تصمیم و…

همه‌ی فیلترها در `config.json` ← `sources.sate` قابل تغییرند. ارسال پیشنهاده نیاز به ثبت‌نام فناور در ساتع دارد.

**ایجنت هیچ ایمیلی را ارسال نمی‌کند.** همه‌ی مکاتبات فقط به‌صورت پیش‌نویس در `parsaint.group/webmail` ذخیره می‌شوند و مطالعه، ویرایش و ارسال با خود شماست.

---

## ۲. معماری و جریان کار

```
 GitHub Actions (هر روز ۰۷:۳۰ استانبول)
        │
        ▼
 sources.py ──► TED API  │  World Bank API  │  UK Find a Tender (OCDS)  │  ستاد (setadiran.ir)
        │
        ▼
 screening.py   کلیدواژه + مهلت  ──►  store.py (وضعیت هر RFP)
        │
        ▼
 analyst.py  (Claude Opus 5.5)
   ├─ analyse()          تناسب، الزامات، direct / partner_required / not_feasible
   ├─ partner_package()  جست‌وجوی وب برای شریک + ایمیل + MoU
   └─ direct_package()   نامه‌ی ابراز علاقه + چک‌لیست
        │
        ├─► documents.py  فایل‌های Word (MoU، چک‌لیست) در outputs/
        ├─► mailbox.py    ذخیره‌ی پیش‌نویس در Drafts وب‌میل (IMAP)
        ├─► dashboard.py  داشبورد فارسی docs/index.html
        └─► notify.py     تلگرام / ایمیل
```

---

## ۳. ساختار پوشه‌ها

| مسیر | توضیح |
|---|---|
| `agent/sources.py` | جمع‌آورنده‌های مناقصه (یک تابع برای هر منبع) |
| `agent/screening.py` | غربالگری با کلیدواژه و مهلت |
| `agent/analyst.py` | تحلیل و نگارش با Claude (پرامپت‌ها و ساختار خروجی JSON) |
| `agent/portfolio.py` | پروفایل توانمندی شرکت از `products.json` |
| `agent/documents.py` | ساخت فایل‌های Word |
| `agent/mailbox.py` | ذخیره‌ی پیش‌نویس در وب‌میل از طریق IMAP |
| `agent/notify.py` | اعلان تلگرام و ایمیل |
| `agent/store.py` | وضعیت RFPها در `data/tenders.json` |
| `agent/dashboard.py` | داشبورد HTML فارسی |
| `agent/pipeline.py` | ترتیب اجرای روزانه |
| `config.json` | حوزه‌ها، کلیدواژه‌ها، منابع، سقف‌ها و مدل |
| `products.json` | خطوط محصول، میزان بلوغ و نیاز به بررسی مالکیت فکری |
| `.github/workflows/daily.yml` | زمان‌بندی روزانه روی GitHub |
| `run_daily.ps1` | اجرای روزانه روی ویندوز (جایگزین GitHub) |
| `.env.example` | فهرست متغیرهای محرمانه |

---

## ۴. راه‌اندازی آنلاین روی GitHub Actions

### گام ۱ – ریپازیتوری را خصوصی کنید (مهم)
Settings ← General ← Danger Zone ← **Change repository visibility ← Private**

در ریپازیتوری عمومی، ایجنت کار می‌کند ولی پیش‌نویس‌ها، MoUها، فهرست شرکا و داشبورد را **commit نمی‌کند**. وضعیت در کش خصوصی Actions نگه داشته می‌شود و پیش‌نویس‌ها همچنان به وب‌میل می‌روند، اما داشبورد در ریپازیتوری به‌روز نمی‌شود. حساب رایگان GitHub برای ریپازیتوری خصوصی ماهانه ۲۰۰۰ دقیقه Actions دارد. هر اجرای روزانه حدود ۵ تا ۱۵ دقیقه طول می‌کشد.

### گام ۲ – کلید Claude API
در [platform.claude.com](https://platform.claude.com) ← API Keys یک کلید بسازید و اعتبار حساب را شارژ کنید.

### گام ۳ – ربات تلگرام
1. در تلگرام به `@BotFather` پیام دهید ← `/newbot` ← نام ربات ← **توکن** را کپی کنید.
2. به ربات جدید یک پیام (مثلاً `سلام`) بدهید.
3. آدرس `https://api.telegram.org/bot<TOKEN>/getUpdates` را باز کنید و عدد `"chat":{"id": ...}` را بردارید. این همان **chat id** است.

### گام ۴ – Secrets
Settings ← Secrets and variables ← Actions ← **New repository secret**

| نام Secret | مقدار | الزامی؟ |
|---|---|---|
| `ANTHROPIC_API_KEY` | کلید گام ۲ | برای تحلیل و نگارش، بله |
| `IMAP_HOST` | `mail.parsaint.group` | برای ذخیره‌ی پیش‌نویس، بله |
| `IMAP_PORT` | `993` | اختیاری |
| `IMAP_USER` | `info@parsaint.group` | بله |
| `IMAP_PASSWORD` | رمز همین صندوق | بله |
| `TELEGRAM_BOT_TOKEN` | توکن گام ۳ | برای اعلان |
| `TELEGRAM_CHAT_ID` | chat id گام ۳ | برای اعلان |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USER` / `SMTP_PASSWORD` / `NOTIFY_EMAIL` | برای اعلان ایمیلی به صندوق خودتان | اختیاری |

در بخش **Variables** (نه Secrets) می‌توانید `DASHBOARD_URL` را برای نمایش لینک داشبورد در اعلان‌ها تعریف کنید.

### گام ۵ – اولین اجرا
تب **Actions** ← `daily-tender-scan` ← **Run workflow**. از این به بعد، هر روز ساعت ۰۷:۳۰ به وقت استانبول خودکار اجرا می‌شود.

### گام ۶ (اختیاری) – داشبورد آنلاین
داشبورد در `docs/index.html` ساخته می‌شود. در ریپازیتوری خصوصی می‌توانید آن را دانلود کنید یا از Code ← docs ← index.html ← Raw ذخیره و باز کنید. GitHub Pages برای ریپازیتوری خصوصی به حساب پولی نیاز دارد و برای ریپازیتوری عمومی توصیه نمی‌شود، چون اطلاعات تجاری را عمومی می‌کند.

---

## ۵. اجرای محلی روی ویندوز

```powershell
pip install -r requirements.txt
copy .env.example .env      # سپس .env را با Notepad پر کنید
python -m agent run --no-llm   # تست رایگان: فقط استخراج و غربالگری
python -m agent run            # اجرای کامل
```
برای اجرای خودکار روزانه: Task Scheduler ← Create Basic Task ← Daily ← Action: `powershell.exe -File "<مسیر>\run_daily.ps1"`. در این حالت کامپیوتر باید روشن باشد.

---

## ۶. دستورها و پیگیری RFP تا نهایی شدن

```bash
python -m agent run [--no-llm] [--no-mail] [--no-notify]   # اجرای روزانه
python -m agent list            # RFPهای فعال
python -m agent list --all      # همه، از جمله کنارگذاشته و منقضی
python -m agent status <ID> <وضعیت> "یادداشت"   # جلو بردن یک RFP
python -m agent redo <ID>       # تحلیل و پیش‌نویس دوباره
python -m agent dashboard       # ساخت دوباره‌ی داشبورد
```

**وضعیت‌ها:**

| کد | معنی | معمولاً بعد از |
|---|---|---|
| `new` | جدید، تحلیل نشده | استخراج |
| `analysed` | تحلیل شده | تحلیل Claude |
| `partner_search` | ایمیل شریک و MoU در Drafts | نیاز به شریک |
| `bid_prep` | نامه و چک‌لیست شرکت مستقیم آماده | امکان شرکت مستقیم |
| `mou_negotiation` | شریک پاسخ داده و MoU در حال مذاکره است | پاسخ شریک |
| `proposal_drafting` | نگارش پروپوزال فنی و مالی | امضای MoU |
| `submitted` | پیشنهاد ارسال شد | ارسال |
| `won` / `lost` | نتیجه | اعلام نتیجه |
| `skipped` / `expired` | کنار گذاشته شد / مهلت گذشت | — |

**همراهی تا نهایی شدن:** این پوشه را در Claude Code باز کنید و مثلاً بگویید «روی WB-OP00465889 کار کنیم». تحلیل، MoU و پیش‌نویس‌های آن مورد در `outputs/<ID>/` هستند و از آن‌ها برای نگارش پروپوزال فنی، پاسخ به پرسش‌های کارفرما و نهایی کردن MoU استفاده می‌شود.

---

## ۷. تنظیمات: حوزه‌ها، محصولات و منابع

- **`config.json` ← `domains`:** پنج دسته‌ی حوزه‌ی فعالیت، هر کدام با کلیدواژه‌های انگلیسی خودش:

  | دسته | نمونه کلیدواژه‌ها | محصولات مرتبط |
  |---|---|---|
  | `energy` انرژی | digital twin، predictive maintenance، refinery، oil and gas، energy management system، carbon management، smart grid | OGIM، FIDPS، IntelliLift، ApexAsset، دوقلوی دیجیتال فرایند، iEMS، توربین گازی، ترمینال مخازن |
  | `medical` پزشکی | clinical decision support، medical imaging، hospital information system، genomics، drug discovery | NeuroPredict-AI، سرطان مری، کیت‌های تشخیصی، کلان‌داده‌ی سلامت، فارماکوژنومیک، IPIND، LNP، CAR-T، HQCA |
  | `aviation` هوانوردی | airport operations، aircraft maintenance، aircraft engine monitoring، air traffic management | توربین گازی (پایش موتور)، ApexAsset، داشبوردهای نگهداری مبتنی بر وضعیت |
  | `nuclear` هسته‌ای | nuclear power plant، reactor monitoring، radiation monitoring | دوقلوی دیجیتال راکتور، نگهداری پیش‌بینانه‌ی هسته‌ای |
  | `urban` شهری | smart city، traffic management system، smart building، water distribution network، crisis management | بهینه‌سازی HVAC، iEMS، تصمیم‌یار بحران و لجستیک، بهینه‌سازی شبکه‌ی گاز |

- **`domestic_keywords`:** همان پنج دسته با کلیدواژه‌های فارسی برای جست‌وجو در ستاد.
- **`domestic_required_any`:** هر فراخوان داخلی باید در عنوانش حداقل یکی از واژه‌های فناوری (هوشمند، سامانه، نرم‌افزار، هوش مصنوعی، پایش و…) را داشته باشد. این قاعده تعمیرات ساختمان و خرید قطعه را حذف می‌کند.
- **`domestic_exclude_keywords`:** حذف مزایده، حراج، کالاهای مصرفی، مرمت و موارد مشابه.

  گروه `ai_cross_cutting` شامل کلیدواژه‌های عمومی هوش مصنوعی است که در همه‌ی دسته‌ها امتیاز می‌دهند. برای هوانوردی هنوز محصول اختصاصی وجود ندارد و فرصت‌ها بر اساس قابلیت‌های مشترک (نگهداری پیش‌بینانه، دوقلوی دیجیتال، پایش توربین) سنجیده می‌شوند.
- **`exclude_keywords`:** کلیدواژه‌هایی که آگهی را حذف می‌کنند، مثل نظامی، ساختمانی یا پذیرایی.
- **`screening`:** حداقل روز باقی‌مانده تا مهلت، حداقل امتیاز کلیدواژه، و سقف روزانه‌ی تحلیل و بسته‌ی شریک.
- **`products.json`:** خطوط محصول فقط با نام عمومی، همراه با میزان بلوغ واقعی. هیچ نام کارفرما، مکان یا ریپازیتوری در آن نیست. با هر محصول جدید یک ردیف اضافه کنید.
- **`sources`:** روشن یا خاموش کردن هر منبع و تعداد روزهای بازنگری.

---

## ۸. خروجی‌ها

| مسیر | محتوا |
|---|---|
| `outputs/<ID>/analysis.json` | تحلیل کامل |
| `outputs/<ID>/partner_package.json` | شرکای پیشنهادی، متن ایمیل، بندهای MoU |
| `outputs/<ID>/MoU-draft.docx` | پیش‌نویس تفاهم‌نامه |
| `outputs/<ID>/checklist.docx` | چک‌لیست شرکت مستقیم |
| `outputs/<ID>/draft.eml` | نسخه‌ی پشتیبان پیش‌نویس ایمیل |
| `data/tenders.json` | وضعیت و تاریخچه‌ی همه‌ی RFPها |
| `docs/index.html` | داشبورد فارسی |
| Drafts وب‌میل | پیش‌نویس ایمیل‌ها، آماده‌ی ویرایش و ارسال |

---

## نامه‌نگاری و گزارش عملکرد در پلتفرم (پترو پالا توس)

- **Letters ← نامه‌ی جدید:** موضوع، گیرنده و متن را وارد می‌کنید؛ سربرگ شرکت (لوگو، نام، نشانی)، شماره، تاریخ و جای امضا خودکار در یک فایل **Word (.docx)** آماده‌ی ارسال قرار می‌گیرد. امضای مسئول دفتر و مدیرعامل از فهرست نامه‌ها ثبت می‌شود و با دریافت دوباره‌ی فایل، امضای مدیرعامل روی نامه می‌نشیند.
- **Letters ← بایگانی نامه‌های پیشین و پیگیری:** بخشی کاملاً جدا برای نامه‌هایی که بدون ایجنت ارسال شده‌اند. هر نامه مرحله دارد (ارسال شد ← دبیرخانه‌ی گیرنده ← در دست بررسی ← پاسخ ← جلسه ← نتیجه‌گیری)، وضعیت (در جریان / متوقف / بسته)، مسئول، اقدام بعدی و تاریخچه‌ی پیشرفت؛ موارد سررسیده یا بدون پیگیری بیش از ۱۴ روز هشدار می‌گیرند.
- **BPMS ← بایگانی گزارش‌ها:** بایگانی روزانه‌ی گزارش عملکرد هر عضو (مدیر همه را می‌بیند، عضو فقط خودش را)، با روزهای ثبت‌نشده، ثبت گزارش با تأخیر و خروجی CSV.
- **اعلان گزارش ثبت‌نشده:** عضو در پلتفرم هشدار و اعلان می‌بیند؛ مدیر هم فهرست اعضای بدون گزارش را. برای اعلان تلگرام، اسناد `members` و `reports` را با ArtifactData در یک پوشه ذخیره کنید و اجرا کنید: `python -m agent remind-reports <پوشه>` (هر عضو با شناسه‌ی تلگرام خود پیام می‌گیرد و مالک یک خلاصه).

---

## ۹. هزینه

- استخراج، غربالگری، داشبورد و GitHub Actions: **رایگان**.
- Claude Opus 5.5: حداکثر ۸ تحلیل و ۳ بسته‌ی شریک در روز. به‌طور تقریبی **۱ تا ۵ دلار در روز**، بسته به تعداد فرصت‌ها. سقف‌ها در `config.json` قابل تغییرند.
- برای تست رایگان از `--no-llm` استفاده کنید.

---

## ۱۰. امنیت، حریم خصوصی و انطباق

- **رمزها** فقط در GitHub Secrets یا فایل `.env` محلی نگه‌داری می‌شوند. `.env` در `.gitignore` است و هرگز commit نمی‌شود.
- **ارسال نکردن:** ایجنت فقط پیش‌نویس می‌سازد و هیچ ایمیلی ارسال نمی‌کند.
- **ریپازیتوری عمومی:** نتایج commit نمی‌شوند (گام ۱ بخش ۴).
- **صداقت:** ایجنت سابقه، گواهی، تعداد کارکنان یا پروژه‌ی جعلی نمی‌سازد و بلوغ محصولات را واقعی (نمونه‌ی اولیه، TRL 4–5) بیان می‌کند.
- **مالکیت فکری:** محصولات با `ip_check: true` برای یک کارفرمای مشخص ساخته شده‌اند. پیش از ارائه در مناقصه‌ی خارجی، مالکیت حقوقی را روشن کنید. نام کارفرمایان در هیچ مکاتبه‌ای ذکر نمی‌شود.
- **تحریم و انطباق:** در هر تحلیل، ریسک‌های انطباق علامت زده می‌شوند، از جمله قواعد واجد شرایط بودن بانک جهانی، تحریم‌ها، کنترل صادرات و ثبت محلی. ایجنت هرگز پنهان‌کاری درباره‌ی مالکیت یا مبدأ را پیشنهاد نمی‌کند. **پیش از اولین ارسال با مشاور حقوقی مشورت کنید.**
- **داده‌ی اشخاص:** در جست‌وجوی شریک فقط اطلاعات عمومی شرکت‌ها (نام، وب‌سایت و ایمیل عمومی مثل info@) جمع می‌شود، نه اطلاعات شخصی افراد.

---

## تسک روزانه رویدادهای هوش مصنوعی ایران با Cursor

تقویم رویدادهای هوش مصنوعی ایران در سال ۱۴۰۵ در تب `AI Events → ایران` قرار دارد و رویدادهای برگزارشده همین سال نیز برای مرور سوابق نمایش داده می‌شوند. تاریخ‌های متعارض یا فاقد تأیید رسمی با وضعیت «نیاز به تأیید» مشخص می‌شوند.

برای اجرای روزانه با Cursor CLI در ویندوز، در PowerShell و ریشه مخزن اجرا کنید:

```powershell
.\scripts\register_cursor_daily_events_task.ps1
```

زمان پیش‌فرض ۰۷:۳۰ به وقت محلی رایانه است. اجرای دستی:

```powershell
.\scripts\run_cursor_daily_events.ps1
```

در Cursor نیز دستور `/update-iran-ai-events` قابل اجراست. راهنمای کامل، پیش‌نیازها و کنترل کیفیت: `docs/CURSOR_DAILY_IRAN_AI_EVENTS.md`.

## ۱۱. عیب‌یابی

| مشکل | راه‌حل |
|---|---|
| `ANTHROPIC_API_KEY not set` | Secret را اضافه کنید. تا آن زمان فقط استخراج انجام می‌شود. |
| `could not save webmail draft` | IMAP_HOST، رمز و پورت ۹۹۳ را بررسی کنید. نسخه‌ی پشتیبان در `outputs/<ID>/draft.eml` است. |
| پیش‌نویس در Drafts دیده نمی‌شود | در Roundcube پوشه‌ی Drafts را رفرش کنید. نام پوشه در `config.json` ← `mail` قابل تنظیم است. |
| اعلان تلگرام نمی‌آید | باید قبلاً به ربات پیام داده باشید. chat id را دوباره از getUpdates بخوانید. |
| موارد نامرتبط زیاد است | کلیدواژه‌ها را دقیق‌تر کنید یا `min_keyword_score` را بالا ببرید. |
| مورد مهمی جا افتاده | کلیدواژه‌ی آن را به حوزه‌ی مربوط اضافه کنید یا `lookback_days` را بیشتر کنید. |
| در ریپازیتوری فایلی ذخیره نمی‌شود | ریپازیتوری عمومی است. آن را Private کنید. |
| `Setad unreachable from this network` | سامانه ستاد ممکن است درخواست‌های سرورهای خارج از ایران (GitHub) را مسدود کند. در این صورت `run_daily.ps1` را روی کامپیوتری در ایران زمان‌بندی کنید تا بازار داخلی هم پوشش داده شود. |

---

## ۱۲. نقشه‌ی راه

- منابع بیشتر: UNGM (سازمان ملل)، ADB، AfDB، EBRD، IsDB، پورتال‌های کشورهای حوزه‌ی خلیج فارس، EKAP ترکیه، سامانه‌های مناقصات شرکت ملی نفت، گاز و پتروشیمی
- تحلیل هوشمند و پیش‌نویس فارسی برای فراخوان‌های داخلی
- دریافت و خلاصه‌سازی خودکار اسناد کامل مناقصه (PDF)
- پیش‌نویس پروپوزال فنی بر اساس الزامات استخراج‌شده
- پیگیری خودکار پاسخ شرکا در صندوق ورودی و پیشنهاد گام بعدی

---

## English summary

**What it does.** Every day the agent collects new tenders/RFPs from TED (EU), the World Bank and UK Find a Tender, screens them against five business categories (energy, medical, aviation, nuclear, urban), also lists Iranian domestic procurement notices from Setad (setadiran.ir) on a separate dashboard page, shows bid conditions at a glance (price, guarantees, references, acceptance of international firms), and uses Claude (Opus 5.5) to assess fit with the GitHub product portfolio and whether Parsa International Group, which has no prior contract references, can bid directly. If it can, the agent drafts an expression-of-interest letter and a bid checklist. If a local partner is needed, it researches 3–5 candidate partners in the buyer's country, drafts a teaming outreach email and a teaming MoU (Word), and saves the email as a draft in the parsaint.group webmail via IMAP. **It never sends email.** A Telegram/email notification summarises the day ("X need in country Y is waiting for you"), deadlines are reminded at 14/7/3/1 days, and every RFP is tracked through statuses until it is won or lost.

**Setup.** Make this repository private, add the secrets listed in section 4 (`ANTHROPIC_API_KEY`, `IMAP_*`, `TELEGRAM_*`), then trigger *Actions → daily-tender-scan → Run workflow*. The workflow runs daily at 07:30 Istanbul time. In a public repository, results are kept in the private Actions cache and not committed.

**Commands.** `python -m agent run | list | status <id> <status> | redo <id> | dashboard`.

**Compliance.** The agent states product maturity honestly, never invents references, flags IP-ownership checks and sanctions/eligibility risks in every analysis, and never suggests concealing ownership or origin. Seek legal advice before the first submission.

## Platform additions (Go/No-Go, pipeline, memory, calendar, backup)

- **Go / No-Go** (Market tables): one score per analysed tender (relevance 40, eligibility 25, time 15, foreign access 10, compliance 10) with the reasons listed under "دلایل"; hard stops for infeasible, expired or foreign-closed tenders.
- **Pipeline** (Market): one Kanban over the tracking stages with value (USD), win probability and a weighted forecast.
- **Team Memory** (Market): outcome + reason recorded on a tracked item (`tracking/<id>.outcome`, `outcome_reason`). `python -m agent` merges them via `platform_sync.import_tracking` and `agent/memory.py` appends the last 25 decided tenders to the analyst's system prompt.
- **Calendar** (BPMS): tender deadlines, events, follow-ups, tasks, finance dues, letter follow-ups and meetings, ICS export, reminders in the bell.
- **Backup** (ERP): full JSON and per-collection CSV export for admins, weekly reminder banner.
- **International identity**: letters can be written as *Parsa International Group* (English, Istanbul letterhead, `PIG-<year>-<n>` numbering); company data in "مشخصات شرکت".
- New members are asked to register as soon as they open the platform.


---

## PetroMind 360 — FanTop product package

پلتفرم جامع هوشمندسازی، پایش و بهینه‌سازی عملیات پتروشیمی با ۹ زیرسامانه؛ شامل MVP نمایشی، BRS، SRS، معماری و برنامه پایلوت.

- [PetroMind 360 product package](products/petromind360/README.md)
- [BRS](products/petromind360/docs/BRS.md)
- [SRS](products/petromind360/docs/SRS.md)
- [Architecture](products/petromind360/docs/ARCHITECTURE.md)
- [Pilot plan](products/petromind360/docs/PILOT_PLAN.md)
- [Product catalog](products/petromind360/catalog/PETROMIND360_CATALOG.md)


## Daily execution monitoring and assignee notifications

- Cross-tab monitor covers Articles, Scholarships, Iranian and international AI projects, AI Events/competitions, Investors & Accelerators, Web Design & SEO, and Project Tracking/Tasks.
- The daily GitHub Actions workflow runs at 06:17 UTC after the tender and article trackers: `.github/workflows/daily-task-notifications.yml`.
- Tasks with known assignees notify the mapped executor; tasks with no reliable assignee fall back to repository owner `parsasohrab1`.
- Daily digest and follow-up are recorded in [Daily Execution Monitor](https://github.com/parsasohrab1/i-petro/issues/147). Articles and scholarship work have dedicated tracking issues: [Articles](https://github.com/parsasohrab1/i-petro/issues/145) and [Scholarships](https://github.com/parsasohrab1/i-petro/issues/146).
- The public-repository digest contains aggregate counts and task IDs only. It does not publish manuscript titles, contact details, or private notes. The monitor never submits articles/applications or makes payments.
- Implementation details: [docs/DAILY_TASK_MONITOR.md](docs/DAILY_TASK_MONITOR.md).


## Product portfolio TRL-5 development

- Product-wide real-data acquisition, research benchmarks, maturity gates and priorities: [`docs/PRODUCT_TRL5_PROGRAM.md`](docs/PRODUCT_TRL5_PROGRAM.md)
- Machine-readable product data/TRL backlog: [`data/product_trl5_backlog.json`](data/product_trl5_backlog.json)
- Reproducible gas-turbine real-data model: [`research/s_gas_turbine_realdata/README.md`](research/s_gas_turbine_realdata/README.md)
- Large raw datasets and trained model artifacts are stored locally in `research-data/` and excluded from Git.
- CBM/Smart Plant real-data model and UTK-ASL dataset instructions: [`research/s_cbm_utk_realdata/README.md`](research/s_cbm_utk_realdata/README.md)
- LNP/IPIND research-data model and scaffold-holdout benchmark: [`research/s_lnp_lantern_realdata/README.md`](research/s_lnp_lantern_realdata/README.md)
- iEMS/PetroEnergy real-data soft-sensor baseline: [`research/s_energy_ccpp_realdata/README.md`](research/s_energy_ccpp_realdata/README.md)
