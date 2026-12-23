# پایش روزانه و اعلان وظایف i-Petro

## کنترل تازگی داده و سلامت اتوماسیون (افزوده‌شده ۲۳ دسامبر ۲۰۲۶)
- هر اجرا فایل عمومی و تجمیعی `data/automation_status.json` را تولید می‌کند؛ این فایل فقط شمارش‌ها و وضعیت تازگی را نگه می‌دارد و عنوان مقاله، ایمیل، یادداشت خصوصی یا شناسه تسک را منتشر نمی‌کند.
- گزارش خام مقالات (`data/articles_daily_report.json`) در مخزن عمومی عمداً Commit نمی‌شود. پس از اجرای موفق tracker، اسکریپت `scripts/write_articles_public_status.py` فقط شمارش‌های تجمیعی و زمان اجرای tracker را در `data/articles_public_status.json` می‌نویسد و workflow آن را Commit می‌کند.
- اگر فیلد `updated` گزارش مقالات بیش از ۳۶ ساعت قدیمی یا ناموجود باشد، وضعیت کلی `warning` و هشدار تازگی در گزارش روزانه ثبت می‌شود.
- فرصت‌ها و رویدادهایی که deadline/end آن‌ها قبل از تاریخ اجرای روزانه است، حتی اگر status قدیمی آن‌ها هنوز `new` یا `open` باشد، فعال شمرده نمی‌شوند.
- snapshot فقط سلامت و شمارش داده‌های موجود در فایل‌های مخزن را نشان می‌دهد؛ به‌روزرسانی واقعی وب‌سایت‌های بیرونی، Gmail یا پورتال‌ها باید از لاگ اجرای connector/automation جداگانه تأیید شود.

## پوشش روزانه
- **Articles:** رکوردهای مقاله، ارسال/بازارسال، اصلاحات و worklist.
- **Scholarships:** فرصت‌ها، تسک‌های درخواست و مهلت‌های نزدیک.
- **Iran AI Projects:** مناقصات و فرصت‌های فعال داخلی.
- **Overseas AI Projects:** فرصت‌های بین‌المللی و مراحل پیگیری.
- **AI Events:** رویدادها، مسابقات اختراعات، مسابقات و هکاتون‌های AI.
- **AI Investors & Accelerators:** سرمایه‌گذاران و شتاب‌دهنده‌ها.
- **Web Design & SEO:** سرنخ‌ها و پیگیری فروش.
- **Project Tracking / Tasks:** وظایف باز، مسئول، سررسید و تأخیر.

## زمان‌بندی
Workflow در .github/workflows/daily-task-notifications.yml هر روز ساعت 06:17 UTC اجرا می‌شود؛ بعد از اسکن مناقصه و tracker مقالات. اجرای دستی نیز از Actions → daily-task-notifications → Run workflow ممکن است.

## سیاست مسئولیت و اعلان
- شناسه‌های عضو شناخته‌شده به GitHub login نگاشت می‌شوند: پارسا → parsasohrab1 و نرگس → Parsel-Official.
- هر وظیفه با مسئول مشخص به همان مسئول نسبت داده می‌شود.
- وظیفه بدون مسئول یا با نگاشت نامطمئن به مالک مخزن (parsasohrab1) ارجاع داده می‌شود.
- گزارش روزانه با mention در Issue مرکزی منتشر می‌شود تا اعلان GitHub به مسئول برسد.
- یک watermark روزانه از اعلان تکراری در اجرای دوباره همان روز جلوگیری می‌کند.
- متن اعلان در مخزن عمومی فقط آمار و شناسه وظایف را دارد؛ عنوان مقاله، ایمیل، شماره تماس و یادداشت خصوصی منتشر نمی‌شود.

## حدود اختیار
این پایشگر وظایف را رصد و اعلان می‌کند؛ هیچ مقاله‌ای را submit نمی‌کند، هیچ درخواست بورسیه‌ای را ارسال نمی‌کند، هیچ پرداختی انجام نمی‌دهد و هیچ قرارداد/تعهدی را تأیید نمی‌کند. این اقدامات نیازمند تأیید انسانی هستند.

## فایل‌ها
- scripts/daily_task_monitor.py
- scripts/write_articles_public_status.py
- .github/workflows/daily-task-notifications.yml
- data/articles_public_status.json
- data/automation_status.json
- data/task_monitor_state.json
- Issue مرکزی: https://github.com/parsasohrab1/i-petro/issues/147

## پیش‌نیاز
در GitHub Actions باید GITHUB_TOKEN با مجوز issues: write در دسترس باشد. تنظیمات Actions → General → Workflow permissions باید اجازه‌ی نوشتن برای workflow را بدهد.
