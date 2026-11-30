# به‌روزرسانی داشبورد با ایجنت‌های دیگر

این راه فقط برای **نسخه‌ی خودمیزبان** (همین سرور) است. داشبورد روی claude.ai پایگاه داده‌ی جدایی دارد که این API به آن دسترسی نمی‌دهد.

## ۱) ساخت توکن (فقط مالک، روی سرور، در پوشه‌ی deploy)

```bash
docker compose exec app python -m server.manage create-agent-token --name free-agent \
  --read products,market --write tasks,tracking --days 30
```

توکن یک بار نمایش داده می‌شود. هر مسیرِ `--write` خواندنی هم هست.

- هرگز قابل واگذاری نیست: `finance`، `clients`، `scholarships`، `members`، `reports`، `mindtest`، `activity`، `attendance`، `taskclaims` و تنظیمات دسترسی.
- از `settings` فقط تک‌سند واگذار می‌شود، مثل `settings/investors_ir`.
- ایجنت نمی‌تواند حذف کند، تسک را «تأیید مدیر» کند یا مسئول تسک را عوض کند.

## ۲) درخواست‌ها

همه با سرآیند `Authorization: Bearer $IPETRO_TOKEN`:

```bash
curl -H "Authorization: Bearer $IPETRO_TOKEN" "https://$DOMAIN/api/agent/me"
curl -H "Authorization: Bearer $IPETRO_TOKEN" "https://$DOMAIN/api/agent/col?path=tasks"
curl -X PATCH -H "Authorization: Bearer $IPETRO_TOKEN" -H "Content-Type: application/json" \
  -d '{"status": "doing", "updated": "2026-12-01T09:00:00Z"}' "https://$DOMAIN/api/agent/doc?path=tasks/TASK_ID"
```

`PATCH` فقط فیلدهای فرستاده‌شده را عوض می‌کند. مقدار قبلی آن‌ها در گزارش رویداد می‌ماند.

## ۳) نگه‌داری توکن

توکن را در متغیر محیطی `IPETRO_TOKEN` بگذارید و داخل متن گفتگو ننویسید. سرویس‌های رایگان ممکن است متن‌ها را نگه دارند، پس فقط مسیرهایی را بدهید که داده‌ی شخصی یا محرمانه ندارند.

## ۴) کنترل و قطع دسترسی

```bash
docker compose exec app python -m server.manage audit --limit 50
docker compose exec app python -m server.manage revoke-agent-token --name free-agent
docker compose exec app python -m server.manage logout-all      # پس از نفوذ: همه‌ی ورودها و توکن‌ها باطل می‌شوند
```
