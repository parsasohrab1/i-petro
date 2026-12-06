# معماری راهکار PetroMind 360

## 1. الگوی معماری
معماری لایه‌ای و ماژولار با جداسازی سطح هلدینگ از سایت عملیاتی:
1. منابع داده و اتصال امن
2. لایه دریافت و قرارداد داده
3. کیفیت، حکمرانی و تاریخچه داده
4. خدمات AI و تحلیل
5. دوقلوی دیجیتال و موتور سناریو
6. بهینه‌سازی و پشتیبانی تصمیم
7. داشبوردها و API
8. امنیت، ممیزی و عملیات پلتفرم به‌صورت قابلیت‌های سراسری

## 2. جریان منطقی
DCS/PLC/SCADA/Historian/LIMS/CMMS/ERP/Market Data
→ Secure Gateway / Batch Import / API
→ Data Contracts + Unit & Timestamp Normalization
→ DVR + Historian + Data Lineage
→ Feature Store / Analytics / AI Models
→ Digital Twin + Scenario Engine
→ Optimization / Advisory Recommendations
→ Site Dashboard + Holding Dashboard
→ Human Review + Audit

## 3. استقرار
- در سایت: edge connector، buffer محلی، کنترل دسترسی و cache؛
- در DMZ: broker/API gateway و سرویس تبادل کنترل‌شده؛
- در مرکز داده/ابر خصوصی: data platform، مدل‌ها، داشبورد هلدینگ؛
- جداسازی منطقی و شبکه‌ای مطابق معماری امنیتی مصوب کارفرما.
اتصال مستقیم cloud به PLC یا بازکردن مسیر inbound عمومی به OT ممنوع است.

## 4. فناوری مرجع پیشنهادی
- Backend/API: Python FastAPI
- Frontend: React یا وب RTL فعلی برای MVP
- Time-series: TimescaleDB یا InfluxDB پس از ارزیابی کارفرما
- Relational: PostgreSQL
- Streaming: MQTT/Kafka با توجه به نرخ داده
- AI: scikit-learn / PyTorch؛ استقرار Edge با ONNX در صورت نیاز
- Observability: Prometheus/Grafana و log aggregation
- Identity: OIDC/SSO و RBAC
انتخاب نهایی باید با استانداردهای IT/OT و زیرساخت مشتری تطبیق داده شود.

## 5. مرزهای ایمنی و کنترل
نسخه MVP فقط داده مصنوعی و محاسبات نمایشی دارد. نسخه پایلوت ابتدا read-only خواهد بود. هر پیشنهاد باید شامل منبع داده، زمان، نسخه مدل، قیود، سطح اطمینان و امکان رد/پذیرش توسط متخصص باشد. تغییر کنترل فرایند فقط پس از ارزیابی مستقل ایمنی، MOC، تست شبیه‌ساز، تأیید مهندس مسئول و مجوز رسمی قابل بررسی است.

## 6. حکمرانی داده و مدل
- فرهنگ‌نامه تگ و مالکیت داده
- واحد و timezone استاندارد
- داده خام تغییرناپذیر و نسخه مشتق‌شده
- ثبت کیفیت، missingness، stale data و calibration
- lineage از منبع تا KPI
- نسخه‌بندی مدل، dataset و پارامتر
- پایش drift و بازاعتبارسنجی
- کنترل دسترسی مبتنی بر نقش و سایت

## 7. معماری ماژولار
هر زیرسامانه از سرویس‌های مشترک Identity، Data Catalog، Audit، Notification و API Gateway استفاده می‌کند. ماژول‌ها باید مستقل قابل فعال‌سازی باشند تا هر مجتمع بر اساس اولویت و بلوغ داده، پایلوت محدود داشته باشد.
