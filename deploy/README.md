# راه‌اندازی iPetro روی VPS ایرانی (PostgreSQL + API + ورود با رمز)

این پوشه داشبورد iPetro را بدون وابستگی به claude.ai اجرا می‌کند: صفحه‌ی `platform/index.html` همان است که هست؛ فایل `server/shim.js` رابط `window.claude` (پایگاه داده، کاربر، فایل، دانلود) را به API همین سرور وصل می‌کند.


## استقرار روی cPanel (WSGI / Passenger)

این مسیر برای هاستی است که Docker و اجرای مستقیم ASGI ندارد اما **Setup Python App / Application Manager مبتنی بر Passenger (WSGI)**، Python 3.12 و PostgreSQL را فعال کرده است. برنامه با `passenger_wsgi.py` به Passenger معرفی می‌شود؛ `a2wsgi` درخواست‌های FastAPI را از مرز WSGI عبور می‌دهد. اتصال زنده‌ی داشبورد نیز به polling کوتاه HTTP تبدیل شده است؛ بنابراین مرورگر اتصال SSE طولانی باز نمی‌کند.

### پیش‌نیاز قطعی از شرکت هاستینگ

- فعال بودن **Setup Python App** یا **Application Manager با پشتیبانی Python/Passenger** برای دامنه `ipetro.petropala.com`.
- امکان نصب وابستگی‌ها در virtualenv برنامه با `pip`.
- PostgreSQL database/user و اجازه‌ی اتصال محلی از همان اکانت cPanel.
- امکان تنظیم متغیرهای محیطی برنامه در رابط Python App.

وجود Python در Terminal یا MultiPHP Manager به‌تنهایی به معنی فعال بودن Passenger/Python Application نیست. اگر Setup Python App/Application Manager در cPanel وجود ندارد، شرکت هاستینگ باید آن را فعال کند؛ در غیر این صورت این پلن اشتراکی امکان اجرای Backend را ندارد.

### نصب پیشنهادی

1. در cPanel یک PostgreSQL database و user بسازید و دسترسی user را به database بدهید. رمز دیتابیس را فقط در Environment Variables قرار دهید.
2. مخزن را در مسیر خصوصی خارج از `public_html`، مثلاً `/home/CPANEL_USER/ipetro`، کلون/آپلود کنید.
3. در Setup Python App یک برنامه Python 3.12 بسازید؛ Application root را روی مسیر پروژه، دامنه را `ipetro.petropala.com` و Startup file را `passenger_wsgi.py` و callable را `application` قرار دهید.
4. در virtualenv همان برنامه اجرا کنید: `pip install -r server/requirements.txt`.
5. متغیرها را تنظیم کنید: `DATABASE_URL`، `COOKIE_SECURE=1`، `SESSION_DAYS=14`، `MAX_UPLOAD_MB=20` و `PLATFORM_HTML` با مسیر مطلق فایل `platform/index.html`. هرگز رمز دیتابیس یا کلید API را داخل Git commit نکنید.
6. در cPanel برای دامنه AutoSSL را فعال کنید. مطمئن شوید دامنه به Document Root/Passenger application صحیح متصل است.
7. برنامه را از رابط Python App راه‌اندازی/Restart کنید و `https://ipetro.petropala.com/healthz` را بررسی کنید.
8. قبل از وارد کردن داده، از نسخه‌ی فعلی backup JSON بگیرید؛ سپس حساب owner را با `python -m server.manage create-user ...` از Terminal و در virtualenv برنامه بسازید.

### تفاوت‌های این مسیر

- Backend همچنان از منطق FastAPI و PostgreSQL استفاده می‌کند، اما Passenger آن را از طریق WSGI adapter اجرا می‌کند؛ WebSocket پشتیبانی نمی‌شود.
- اعلان‌های زنده‌ی رابط کاربری با polling سه‌ثانیه‌ای انجام می‌شود. در نتیجه هر مرورگر فعال تعداد محدودی درخواست سبک دوره‌ای ایجاد می‌کند.
- Passenger ممکن است چند process ایجاد کند؛ اعلان‌ها در PostgreSQL ذخیره می‌شوند و به حافظه‌ی یک process وابسته نیستند.
- برای cPanel از `docker compose`، Nginx کانتینری یا `deploy/update.sh` استفاده نکنید. به‌روزرسانی با Git/آپلود فایل و Restart برنامه از پنل انجام می‌شود.
- اجرای آزمایشی و تست بار روی پلن هاست ضروری است؛ محدودیت CPU/RAM، تعداد process و زمان اجرای درخواست‌ها تابع شرکت میزبان است.

## ساختار
```
nginx (TLS، پورت 80/443)  ->  app (FastAPI، فقط داخل شبکه)  ->  db (PostgreSQL 16، فقط داخل شبکه)
```
فقط nginx به بیرون باز است. PostgreSQL و API هیچ پورتی روی اینترنت ندارند.

## حداقل سرور
۴ vCPU، ۱۶ گیگ RAM، ۲۰۰ گیگ SSD، Ubuntu 22.04/24.04. برای این بخش (iPetro به‌تنهایی) ۲ vCPU و ۴ گیگ هم کافی است.

## ۱) آماده‌سازی سرور
```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 rsync
sudo ufw allow 22/tcp && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp && sudo ufw enable
```
اگر از داخل ایران به مخزن‌های Docker دسترسی نبود، از آینه‌ی (mirror) ارائه‌دهنده‌ی سرور استفاده کنید یا ایمیج‌ها را از یک ماشین دیگر با `docker save | docker load` منتقل کنید.

## ۲) انتقال کد
گیت‌هاب از ایران ممکن است باز نشود؛ از رایانه‌ای که دسترسی دارد منتقل کنید:
```bash
rsync -a --exclude .git ./ user@SERVER:/opt/ipetro/
```

## ۳) تنظیمات
```bash
cd /opt/ipetro/deploy
cp .env.example .env
nano .env        # DOMAIN و POSTGRES_PASSWORD (طولانی و تصادفی) را پر کنید
mkdir certs      # fullchain.pem و privkey.pem گواهی دامنه را اینجا بگذارید
```
دامنه (A record) باید به IP سرور اشاره کند. گواهی را می‌توانید با certbot (`certbot certonly --standalone -d دامنه`) بگیرید یا گواهی تجاری بگذارید.

## ۴) اجرا
```bash
docker compose up -d --build
docker compose ps            # db و app و nginx باید Up باشند
curl -k https://localhost/healthz
```

## ۵) ساخت مالک و اعضا
```bash
docker compose exec app python -m server.manage create-user --email owner@شرکت.ir --name "نام مالک" --role owner --id owner
docker compose exec app python -m server.manage create-user --email ali@شرکت.ir --name "علی" --role member --id <شناسه‌ی عضو>
docker compose exec app python -m server.manage list-users
```
- نقش‌ها: `owner` (مالک: همه‌چیز، از جمله گزارش‌ها و پاسخ‌های ذهن‌نگار)، `admin` (برابر «ویرایشگر» قبلی)، `member`.
- رمز حداقل ۱۰ کاراکتر است. فراموشی رمز: `set-password --email ...`.
- **شناسه‌ی کاربر (`--id`) باید با شناسه‌ی عضو در داده برابر باشد.** پس از انتقال داده با `list-members` شناسه‌ها را ببینید و برای هر عضو همان را بدهید.

## ۶) انتقال داده‌ی فعلی
۱. در داشبورد فعلی (claude.ai) از «ERP ← پشتیبان‌گیری» فایل JSON کامل را دانلود کنید (`ppt-backup-....json`).
۲. فایل را روی سرور بگذارید و وارد کنید:
```bash
docker compose cp ppt-backup-2026-10-31.json app:/tmp/b.json
docker compose exec app python -m server.manage import-backup /tmp/b.json
docker compose exec app python -m server.manage list-members
```
۳. برای داده‌ی بازار (مناقصه‌ها، رویدادها، سرمایه‌گذاران …) که ایجنت می‌سازد: روی رایانه‌ای که مخزن و `pip install -r requirements.txt` دارد این را بزنید: `python -c "from agent import platform_sync as p; print(p.export(include_seed=True))"` (پوشه‌ی `data/platform_export` ساخته می‌شود). آن پوشه را روی سرور بگذارید و `import-export data/platform_export/manifest.json` را داخل کانتینر اجرا کنید.
۴. فایل‌های بارگذاری‌شده‌ی قبلی (امضا، اثر انگشت، سربرگ، مدارک) در پشتیبان JSON نیستند؛ باید یک بار دوباره بارگذاری شوند.

## ۷) پشتیبان‌گیری
```bash
sudo crontab -e
15 2 * * *  REMOTE=user@سرور-دوم:/backups /opt/ipetro/deploy/backup.sh
```
پشتیبان روی همان سرور فقط در برابر خطای نرم‌افزاری کمک می‌کند؛ حتماً `REMOTE` را روی یک ماشین دیگر بگذارید. بازیابی: `gunzip -c فایل.sql.gz | docker compose exec -T db psql -U ipetro ipetro`.

## ۸) به‌روزرسانی
کد جدید را دوباره `rsync` کنید و `docker compose up -d --build` بزنید. داده در حجم `pgdata` می‌ماند.

## کنترل دسترسی (سمت سرور)
| مسیر | چه کسی می‌خواند / می‌نویسد |
|---|---|
| `reports/*`، `mindtest/*` | فقط خود فرد؛ خواندن را مالک هم دارد؛ هیچ‌کس برای دیگری نمی‌نویسد |
| `attendance/*` | خود فرد و مدیران |
| `members`، `tasks` | مدیران همه؛ عضو فقط رکورد خودش / تسک‌های مربوط به خودش |
| `finance`، `clients` (از جمله حساب‌های سامانه‌ی ثبت) | فقط مدیران |
| `scholarships`، `settings/scholar` | فقط مالک |
| `settings/*` | خواندن همه؛ نوشتن مدیران |
| بقیه (بازار، پیگیری، نامه‌ها …) | هر کاربر واردشده |
این جدول در `server/rules.py` است و با `tests/test_server.py` تست می‌شود. نامه‌ها (`letters`) برای همه‌ی کاربران واردشده خوانا است؛ اگر باید به دفتر محدود شود، قانون آن را به `rules.py` اضافه کنید.

## محدودیت‌ها
- **نمره‌دهی خودکار گزارش‌ها با Claude کار نمی‌کند**؛ `api.anthropic.com` از ایران در دسترس نیست و این قابلیت در این نسخه خاموش است.
- فونت Vazirmatn از Google Fonts و نقشه‌ی دفتر (Leaflet/OpenStreetMap) از CDN بیرونی می‌آیند؛ اگر فیلتر باشند، صفحه با فونت جایگزین باز می‌شود و نقشه‌ی انتخاب دفتر کار نمی‌کند (مختصات را دستی وارد کنید). برای رفع کامل، فایل‌ها را روی خود سرور میزبانی کنید.
- API با **یک worker** اجرا می‌شود (به‌روزرسانی زنده درون‌پردازشی است). برای چند سرور باید LISTEN/NOTIFY اضافه شود.
- ورود فقط با ایمیل و رمز است؛ احراز دومرحله‌ای ندارد.

## به‌روزرسانی سامانه (بدون claude.ai)
صفحه‌ی داشبورد در `platform/index.html` (صفحه‌ی مخزن) و `platform/ipetro-live.html` (خط claude.ai، نسخه‌ی ۲۳۴) است؛ با `PLATFORM_HTML` در `.env` یکی را انتخاب کنید و با هر `git push` به GitHub تغییر می‌کند. روی سرور:
```bash
bash /opt/ipetro/deploy/update.sh          # git pull + docker compose up -d --build + بررسی سلامت
```
اگر سرور به GitHub دسترسی ندارد: از رایانه‌ی دارای دسترسی `rsync -a --exclude .git ./ user@SERVER:/opt/ipetro/` بزنید و فقط دو خط آخر `update.sh` را اجرا کنید.
دیتابیس (volume `pgdata`) با به‌روزرسانی دست نمی‌خورد؛ قبل از کار بزرگ `deploy/backup.sh` را اجرا کنید.

### وقتی نسخه‌ی جدید داشبورد در claude.ai ساخته می‌شود
```powershell
python tools/sync_platform.py مسیر\فایل-دانلودشده-از-artifact.html   # بسته‌ی claude.ai را حذف و platform/index.html را می‌سازد
git add platform/ipetro-live.html; git commit -m "dashboard: sync vNNN"; git push
```
سپس روی سرور `update.sh`. CI همین فایل را از نظر خطای نحوی بررسی می‌کند.

### نمره‌دهی خودکار Claude (اختیاری)
در `.env` مقدار `ANTHROPIC_API_KEY` را بگذارید و `update.sh` را اجرا کنید؛ بررسی تسک و نمره‌ی گزارش‌ها روشن می‌شود. هر کاربر در دقیقه حداکثر ۲۰ درخواست دارد. اگر `api.anthropic.com` از سرور باز نمی‌شود، `ANTHROPIC_BASE_URL` را روی یک رله‌ی خودتان بگذارید (هزینه‌ی API جدا از اشتراک claude.ai حساب می‌شود). بدون کلید، ویژگی خاموش می‌ماند.
