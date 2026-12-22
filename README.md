# Kerov Tunnel v6.1.0

### نصب آنلاین | Online install

```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash
```

### ساخت بستهٔ آفلاین روی سرور متصل | Build offline ZIP

```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash -s -- --offline
```

خروجی `kerov-tunnel-full-offline.zip` برای همان نسخهٔ اوبونتو ساخته می‌شود. [ساخت برای نسخهٔ دیگر](docs/Release-6.1.0-FA.md)

[![Build](https://github.com/Mahansimon/kerov-tunnel-fresh/actions/workflows/kerov-amd64.yml/badge.svg?branch=main)](https://github.com/Mahansimon/kerov-tunnel-fresh/actions/workflows/kerov-amd64.yml)
[![Release](https://img.shields.io/github/v/release/Mahansimon/kerov-tunnel-fresh?label=release)](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest)
[![Online ZIP](https://img.shields.io/badge/Online_ZIP-~73_MB-167D68)](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Online-amd64.zip)

## دانلود مستقیم | Ubuntu AMD64

| Ubuntu AMD64 | Download | حجم تقریبی / Approx. MB |
| --- | --- | ---: |
| 22.04 | [Offline 22.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-22.04-amd64.zip) | 157 |
| 24.04 | [Offline 24.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-24.04-amd64.zip) | 132 |
| 26.04 | [Offline 26.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-26.04-amd64.zip) | 134 |
| Online | [Online AMD64](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Online-amd64.zip) | 73 |
| All ZIPs | [SHA256SUMS](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/SHA256SUMS) | — |

## نصب آفلاین | Offline install

فایل **Offline** متناسب با اوبونتوی مقصد و **SHA256SUMS** را در یک پوشه بگذارید. برای استخراج به `unzip` نیاز دارید.

```bash
(
  set -euo pipefail
  . /etc/os-release
  test "$ID" = ubuntu
  test "$(dpkg --print-architecture)" = amd64
  zip="Kerov-Offline-Ubuntu-$VERSION_ID-amd64.zip"
  awk -v file="$zip" '$2 == "./" file || $2 == file' SHA256SUMS | sha256sum --strict -c -
  dir=$(mktemp -d)
  unzip -q "$zip" -d "$dir"
  cd "$dir/kerov-tunnel"
  sudo bash kerov-install.sh --check-offline
  sudo bash kerov-install.sh --offline
)
```

[نصب فایل ساخته‌شده با دستور بالا](docs/Release-6.1.0-FA.md#نصب-بسته-دستی)

## اجرا | Launch

```bash
sudo kerov
```

[راهنمای فارسی و آپدیت](docs/Release-6.1.0-FA.md) · [English guide](docs/Operator-guide.md) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/Mahansimon/kerov-tunnel-fresh/releases)
