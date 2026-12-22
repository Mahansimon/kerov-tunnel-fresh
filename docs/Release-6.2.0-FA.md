# راهنمای Kerov Tunnel v6.2.0

[نصب و ساخت بسته](../README.md) · [همهٔ انتشارها](https://github.com/Mahansimon/kerov-tunnel-fresh/releases)

## نصب و انتخاب بسته

روی سرور مقصد ابتدا این دو دستور را اجرا کنید:

```bash
. /etc/os-release; echo "$ID $VERSION_ID"
dpkg --print-architecture
```

فایل Offline مختص Ubuntu 22.04، 24.04 یا 26.04 و AMD64 را انتخاب کنید. تنها همان ZIP لازم است. هش بیرونی فایل را با مقدار معتبر همان انتشار مقایسه کنید. اگر از سرور متصل بسته می‌سازید، هش خروجی سازنده را یادداشت کنید.

## ساخت روی سرور متصل

```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash -s -- --offline --target-os 24.04 --target-arch amd64
```

نسخهٔ اوبونتوی مقصد را در دستور جایگزین کنید. بستهٔ ساخته‌شده را به پوشه‌ای تازه روی سرور مقصد منتقل کنید.

## نصب بسته دستی

```bash
sha256sum kerov-tunnel-full-offline.zip
```

مقدار را با خروجی سازنده مقایسه کنید. فقط اگر یکسان بود:

```bash
(
  set -euo pipefail
  dir=$(mktemp -d)
  if command -v unzip >/dev/null 2>&1; then
    unzip -q kerov-tunnel-full-offline.zip -d "$dir"
  else
    python3 -m zipfile -e kerov-tunnel-full-offline.zip "$dir"
  fi
  cd "$dir/kerov-tunnel"
  sudo bash kerov-install.sh --check-offline
  sudo bash kerov-install.sh --offline
)
```

هیچ بستهٔ آنلاین یا فایل سورس دیگری برای نصب Kerov از این ZIP لازم نیست. نصب آفلاین به معنی برقراری اتصال اینترنتی به سرویس بیرونی نیست: ثبت نام اولیه Tailscale، سرورهای مقصد و سرویس‌های خارجی همچنان به شبکهٔ متناسب با خود نیاز دارند.

## بکاپ رمزدار و Doctor

- در CLI از **Network Toolkit → Backup & Restore** استفاده کنید؛ فایل `.kerov-backup` همراه عبارت عبور روی سرور جدید قابل بررسی و بازیابی است. عبارت عبور را جداگانه و امن نگه دارید. بکاپ شامل تنظیمات تونل و Direct-MultiTunnel است، نه هویت TLS و رمزهای همان پنل؛ روی مقصد پنل را مجدداً تنظیم کنید.
- `sudo kerov --doctor` گزارش محلی و خواندنی از وابستگی‌ها، منابع و وضعیت سرویس‌ها می‌دهد؛ `sudo kerov --doctor-json` خروجی JSON می‌دهد. محدودیت‌های CPU/RAM اختیاری‌اند و Doctor خودکار سرویس را راه‌اندازی یا ریستارت نمی‌کند.
- در پنل وب، حساب مدیر می‌تواند گزارش عملیات ثبت‌شده و تشخیص Doctor را ببیند. OTP برای حساب‌های نام‌دار اختیاری است؛ تنظیم یا بازیابی آن از مدیریت حساب CLI انجام می‌شود.

## به‌روزرسانی آفلاین کم‌حجم

اگر در بخش Assets انتشار، بستهٔ `Kerov-Offline-Update-v6.1.0-to-v6.2.0-amd64.zip` موجود است و نسخهٔ نصب‌شده دقیقاً v6.1.0 با فایل‌های استاندارد است، پس از مقایسهٔ هش معتبر ZIP می‌توانید فقط همان فایل را منتقل کنید:

```bash
unzip Kerov-Offline-Update-v6.1.0-to-v6.2.0-amd64.zip
cd kerov-update
sudo python3 apply-update.py --check
sudo python3 apply-update.py
```

بستهٔ کوچک فقط برای ارتقای نسخهٔ پایهٔ سازگار است؛ نصب اولیه یا نسخه‌های ناسازگار به ZIP کامل یک‌فایلی نیاز دارند. برای ساخت دستی بسته و توضیحات بازگردانی [راهنمای نصب](Installer-6.2.md) را بخوانید.

## مدیریت نسخه

پیش از به‌روزرسانی، بکاپ رمزدار بگیرید و آن را در محل امنی جدا از سرور نگه دارید. پس از نصب با `sudo kerov` نسخه و وضعیت سرویس‌ها را بررسی کنید. به‌روزرسانی‌ها را در پنجرهٔ نگهداری انجام دهید و هر دو سمت ارتباط را هماهنگ کنید.

[راهنمای امکانات](Operator-guide.md) · [تاریخچهٔ تغییرات](../CHANGELOG.md)
