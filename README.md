<div align="center">

# Kerov Tunnel

**Tunnel manager · Linux AMD64 · CLI & Web Panel**

[Latest release · v6.6.2](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest) · [راهنمای فارسی](docs/Release-6.6.2-FA.md) · [English guide](docs/Operator-guide.md)

</div>

## نصب آنلاین | Online install

```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash
```

## ساخت آفلاین | Build offline ZIP

```bash
curl -fsSL https://raw.githubusercontent.com/Mahansimon/kerov-tunnel-fresh/main/setup-kerov.sh | sudo bash -s -- --offline
```

خروجی: `kerov-tunnel-full-offline.zip` · [ساخت برای اوبونتوی دیگر](docs/Release-6.6.2-FA.md#ساخت-روی-سرور-متصل)

## دانلود و نصب آفلاین | Offline

Ubuntu AMD64: [22.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-22.04-amd64.zip) · [24.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-24.04-amd64.zip) · [26.04](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Offline-Ubuntu-26.04-amd64.zip)

[Online ZIP](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/Kerov-Online-amd64.zip) · [SHA256SUMS](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest/download/SHA256SUMS) · [All release files](https://github.com/Mahansimon/kerov-tunnel-fresh/releases/latest)

یک ZIP مناسب نسخهٔ اوبونتو را پس از بررسی SHA-256 منتقل کنید. از داخل پوشه‌ای که ZIP در آن است اجرا کنید:

```bash
(
  set -euo pipefail
  . /etc/os-release
  test "$ID" = ubuntu && test "$(dpkg --print-architecture)" = amd64 || exit 1
  zip="Kerov-Offline-Ubuntu-$VERSION_ID-amd64.zip"; dir=$(mktemp -d)
  if command -v unzip >/dev/null; then unzip -q "$zip" -d "$dir"; else python3 -m zipfile -e "$zip" "$dir"; fi
  cd "$dir/kerov-tunnel"
  sudo bash kerov-install.sh --check-offline
  sudo bash kerov-install.sh --offline
)
```

[نصب ZIP ساخته‌شده](docs/Release-6.6.2-FA.md#نصب-بسته-دستی) · [Offline updates](docs/Installer-6.6.2.md)

## اجرا | Launch

```bash
sudo kerov
```

Direct / reverse tunnels · Load balancing · Smart Benchmark · Live monitoring · Web panel · Doctor · Encrypted backups · Online/offline updates

[راهنمای فارسی](docs/Release-6.6.2-FA.md) · [English guide](docs/Operator-guide.md) · [Changelog](CHANGELOG.md)
