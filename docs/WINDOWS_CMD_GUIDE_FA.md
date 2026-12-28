# راهنمای اجرای i-Petro در ویندوز با CMD

این دستورها روی رایانه میزبان اجرا می‌شوند، نه رایانه تک‌تک اعضا. نام کاربری در این نسخه همان **ایمیل ثبت‌شده** است. هر عضو رمز اختصاصی دارد؛ استفاده از حساب ChatGPT یا GitHub برای ورود لازم نیست.

## ۱. آماده‌سازی نسخه موجود
در CMD معمولی:
```bat
cd /d E:\project\i-petro
git status --short --branch
git pull --ff-only origin main
py -3.11 -m pip install -r server\requirements.txt
```
اگر تغییرات محلی یا خطای Git وجود دارد، قبل از pull آن‌ها را بررسی کنید؛ از reset اجباری استفاده نکنید. این راهنما برای کانتینر عملیاتی موجود به نام `ipetro-pg-newhost` با نگاشت خصوصی `127.0.0.1:5433` است. در صورت نبودن کانتینر، باید پایگاه داده اصلی از پشتیبان معتبر بازیابی شود؛ اسکریپت عمداً دیتابیس خالی نمی‌سازد.

## ۲. اجرای محلی
```bat
tools\ipetro.cmd start
```
پنجره را باز نگه دارید. در CMD دوم:
```bat
curl.exe --noproxy "*" http://127.0.0.1:8088/healthz
start "" "http://127.0.0.1:8088/login"
```
پاسخ سلامت باید `{"ok":true}` باشد. اگر سرویس قبلاً اجرا شده، آن را بررسی کنید؛ اسکریپت فرآیند قبلی را متوقف نمی‌کند. برای توقف سرور در پنجره خودش Ctrl+C بزنید؛ داده‌ها در کانتینر باقی می‌مانند.

## ۳. دسترسی شبکه داخلی شرکت
```bat
ipconfig
tools\ipetro.cmd start 10.103.29.102
```
IP نمونه از تنظیم قبلی میزبان است. اگر تغییر کرده، IP خصوصی واقعی کارت شبکه را جایگزین کنید. مالک و اعضا می‌توانند همان آدرس LAN را باز کنند. برای استفاده LAN به جای اجرای محلی، ابتدا سرویس محلی قبلی را در پنجره خودش متوقف کنید. روی CMD دوم:
```bat
curl.exe --noproxy "*" http://10.103.29.102:8088/healthz
start "" "http://10.103.29.102:8088/login"
```
در صورت مسدود بودن از دستگاه دوم، فقط در CMD با Run as administrator و پس از تأیید خصوصی بودن شبکه، این قانون را اجرا کنید. در صورت تغییر IP، آدرس را اصلاح کنید:
```bat
netsh advfirewall firewall add rule name="i-Petro LAN 8088" dir=in action=allow protocol=TCP localport=8088 localip=10.103.29.102 remoteip=localsubnet profile=private
```
فایروال را خاموش نکنید. این حالت HTTP است و فقط برای شبکه خصوصی مورد اعتماد مناسب است؛ برای ورود عمومی از HTTPS استفاده کنید.

## ۴. مالک و اعضا
در CMD جداگانه، روی میزبان:
```bat
cd /d E:\project\i-petro
tools\ipetro.cmd manage list-users
tools\ipetro.cmd manage list-members
```
مالک موجود را دوباره ایجاد نکنید. روش ترجیحی: مالک وارد داشبورد می‌شود، از مدیریت کاربران «دعوت کاربر با ایمیل» را انتخاب می‌کند؛ عضو لینک یک‌بارمصرف ۷۲ ساعته را باز می‌کند، نام و رمز حداقل ۱۰ کاراکتری را خودش تعیین می‌کند و سپس با ایمیل و رمز وارد می‌شود. در صورت ارسال‌نشدن SMTP، لینک معتبر را فقط خصوصی به گیرنده برسانید. قبل از دعوت عمومی، HTTPS عمومی را عملیاتی کنید.

روش جایگزین فقط توسط مدیر مجاز میزبان برای عضو جدید:
```bat
tools\ipetro.cmd manage create-user --email member@example.com --name "New Member" --role member
```
برای عضو دارای پروفایل قبلی، شناسه واقعی او از list-members را با `--id EXISTING_MEMBER_ID` اضافه کنید. رمز در توضیحات یا خط فرمان نوشته نمی‌شود؛ برنامه دو بار آن را به صورت پنهان می‌پرسد. ایمیل نمونه را عوض کنید. تغییر رمز برای حساب موجود فقط در صورت درخواست مجاز:
```bat
tools\ipetro.cmd manage set-password --email member@example.com
```
این کار نشست‌های قبلی همان کاربر را لغو می‌کند. پسورد مدیر یا اعضا را در چت، GitHub یا فایل CMD ذخیره نکنید.

## ۵. دسترسی از اینترنت‌های متفاوت
GitHub Pages فقط درگاه ورود است، نه میزبان FastAPI یا PostgreSQL. برای ورود از خارج شرکت، یک سرور دائمی HTTPS یا تونل امن مدیریت‌شده به بک‌اند مورد تأیید لازم است. برای راه‌اندازی مستقل، به `deploy/README.md` مراجعه کنید. پایگاه داده عملیاتی و حساب‌های موجود باید با انتقال امن و پشتیبان معتبر حفظ شوند. در حالت HTTPS عمومی تنظیمات الزامی:
- OPEN_ACCESS=0
- COOKIE_SECURE=1
- PUBLIC_BASE_URL=https://ipetro.petropala.com (پس از تأیید DNS، TLS و دسترسی واقعی)

آدرس عمومی را از یک شبکه مستقل آزمایش کنید. پس از تأیید:
```bat
curl.exe --fail https://ipetro.petropala.com/healthz
start "" "https://ipetro.petropala.com/login"
```
این دو دستور روی رایانه اعضا هم قابل اجراست؛ نیازی به نصب Docker، Python یا Git روی سیستم اعضا نیست. تا زمانی که سرور HTTPS عمومی عملیاتی نشده، لینک عمومی قابل استفاده نیست. برای GitHub Pages، Settings > Pages > Source: GitHub Actions و سپس اجرای workflow مربوط به public portal لازم است.

## ۶. خطای اتصال
```bat
docker ps --filter name=ipetro-pg-newhost
docker exec ipetro-pg-newhost pg_isready
netstat -ano | findstr :8088
ipconfig
```
از حذف container، volume، غیرفعال‌کردن فایروال یا اجرای OPEN_ACCESS=1 خودداری کنید. روی میزبان، Docker Desktop و پنجره CMD باید فعال باشند. برای سرویس دائمی عمومی به زیرساخت جداگانه نیاز است.
