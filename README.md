# Kerov Tunnel v6.3.0

### نصب آنلاین | Online install

```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash
```

### ساخت بستهٔ آفلاین روی سرور متصل | Build offline ZIP

```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash -s -- --offline
```

خروجی `kerov-tunnel-full-offline.zip` برای همان نسخهٔ اوبونتو ساخته می‌شود. [ساخت برای نسخهٔ دیگر](docs/Release-6.3.0-FA.md)

[![Build](https://github.com/Mahansimon/kerov-tunnel-fresh/actions/workflows/kerov-amd64.yml/badge.svg?branch=main)](https://github.com/Mahansimon/kerov-tunnel-fresh/actions/workflows/kerov-amd64.yml)
[![Release](https://img.shields.io/github/v/release/Mahansimon/kerov-tunnel-fresh?label=release)](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest)

## دانلود مستقیم | Ubuntu AMD64

| Ubuntu AMD64 | Download |
| --- | --- |
| 22.04 | [Offline 22.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-22.04-amd64.zip) |
| 24.04 | [Offline 24.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-24.04-amd64.zip) |
| 26.04 | [Offline 26.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-26.04-amd64.zip) |
| Online | [Online AMD64](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Online-amd64.zip) |
| Checksums | [SHA256SUMS](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/SHA256SUMS) |

## نصب آفلاین | Offline install

فقط **یک ZIP آفلاین** متناسب با نسخهٔ اوبونتوی مقصد را به سرور انتقال دهید. بسته تمام فایل‌های نصب و وابستگی‌های محلی لازم را در خود دارد. پیش از نصب، مقدار `sha256sum` فایل را با هش همان انتشار (یا هش چاپ‌شده توسط سازندهٔ بسته) مقایسه کنید؛ انتقال یک فایل جداگانهٔ SHA256SUMS لازم نیست.

```bash
(
  set -euo pipefail
  . /etc/os-release
  test "$ID" = ubuntu
  test "$(dpkg --print-architecture)" = amd64
  zip="Kerov-Offline-Ubuntu-$VERSION_ID-amd64.zip"
  dir=$(mktemp -d)
  if command -v unzip >/dev/null 2>&1; then
    unzip -q "$zip" -d "$dir"
  else
    python3 -m zipfile -e "$zip" "$dir"
  fi
  cd "$dir/kerov-tunnel"
  sudo bash kerov-install.sh --check-offline
  sudo bash kerov-install.sh --offline
)
```

[نصب فایل ساخته‌شده با دستور بالا](docs/Release-6.3.0-FA.md#نصب-بسته-دستی)

## اجرا | Launch

```bash
sudo kerov
```

[راهنمای فارسی و آپدیت](docs/Release-6.3.0-FA.md) · [English guide](docs/Operator-guide.md) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/Mahansimon/kerov-tunnel-fresh/releases)
