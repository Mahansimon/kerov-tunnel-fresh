#!/usr/bin/env bash
# ==============================================================================
#  Kerov Tunnel — Offline Bundle Builder (Run on Foreign Server)
#  Verifies bundled paqet-plus and includes the verified udp2raw core and builds kerov-tunnel-full-offline.zip
# ==============================================================================
set -euo pipefail

C_C='\033[1;37m'; C_G='\033[1;37m'; C_Y='\033[1;33m'; C_R='\033[0;31m'; C_N='\033[0m'
ok()   { echo -e "${C_G}  [✔]${C_N} $*"; }
info() { echo -e "${C_C}  [•]${C_N} $*"; }
err()  { echo -e "${C_R}  [✗]${C_N} $*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || err "Run as root: sudo bash make-offline-bundle.sh"

SRC_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
CORES_DIR="$SRC_DIR/cores"
source "$SRC_DIR/udp2raw-bundle.sh"

for tool in zip unzip curl dpkg-scanpackages; do
  command -v "$tool" >/dev/null || { apt-get update -qq && apt-get install -y -qq zip unzip curl dpkg-dev tar gzip; break; }
done

ARCH=$(kerov_udp2raw_arch) || err "Unsupported arch: $(uname -m)"
(cd "$CORES_DIR" && sha256sum -c paqet-plus-SHA256SUMS) ||
  err "Packaged paqet-plus binaries are missing or invalid."
(cd "$CORES_DIR/rakhsh" && sha256sum -c rakhsh-x86_64-unknown-linux-musl.sha256) ||
  err "The Linux amd64 Rakhsh bundle is missing or invalid."

(cd "$CORES_DIR/overal" && sha256sum --check --strict SHA256SUMS) ||
  err "The Overal-Tun FRP bundle is missing or invalid."

(cd "$CORES_DIR/direct" && sha256sum --check --strict ASSETS-SHA256SUMS) ||
  err "The Direct-MultiTunnel bundle is missing or invalid."

STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT
mkdir -p "$STAGE/kerov-tunnel"
(cd "$SRC_DIR" && tar --exclude=__pycache__ -cf - kerov*.py *.sh README.md web cores docs tests) | tar -xf - -C "$STAGE/kerov-tunnel"
STAGED_CORES="$STAGE/kerov-tunnel/cores"
if udp_binary=$(kerov_udp2raw_bundled "$CORES_DIR" "$ARCH"); then
  if [[ "$udp_binary" == "$CORES_DIR/udp2raw" ]]; then
    install -m 0755 "$udp_binary" "$STAGED_CORES/udp2raw-linux-$ARCH"
  fi
  ok "Reusing bundled udp2raw ($ARCH)."
else
  info "Fetching udp2raw 20261129.0 ($ARCH)..."
  kerov_udp2raw_download "$ARCH" "$STAGED_CORES/udp2raw-linux-$ARCH" ||
    err "Could not download or verify udp2raw for $ARCH."
fi

(
  cd "$STAGED_CORES"
  manifest=$(mktemp)
  if [[ -f udp2raw-SHA256SUMS ]]; then
    awk -v current="udp2raw-linux-$ARCH" '$2 != current { print }' udp2raw-SHA256SUMS > "$manifest"
  fi
  sha256sum "udp2raw-linux-$ARCH" >> "$manifest"
  install -m 0644 "$manifest" udp2raw-SHA256SUMS
  rm -f -- "$manifest"
)

if [[ "${KEROV_INCLUDE_DEBS:-1}" == 1 ]]; then
  info "Preparing dependency packages for the same OS release and architecture..."
  (
    . /etc/os-release
    mkdir -p "$STAGE/kerov-tunnel/offline-debs"
    cd "$STAGE/kerov-tunnel/offline-debs"
    printf '%s\n' "$ID-$VERSION_ID-$(dpkg --print-architecture)" > platform
    packages=(python3 python3-rich python3-psutil python3-yaml python3-cryptography iproute2 openssl ca-certificates iputils-ping iptables libpcap-dev strongswan strongswan-swanctl wireguard-tools socat tar gzip curl wget jq unzip procps kmod strongswan-pki nginx certbot openssh-client tor tor-geoipdb)
    echo "${packages[*]}" > packages.txt
    apt-get update -qq
    mkdir -p partial
    touch "$STAGE/empty-status"
    apt-get --download-only --no-install-recommends -y -o Dir::State::status="$STAGE/empty-status" -o Dir::Cache::archives="$PWD" install "${packages[@]}"
    rm -rf partial lock
    dpkg-scanpackages --multiversion . /dev/null > Packages
    [[ -s Packages ]] || err "No package index."
    apt-get --no-download --simulate --no-install-recommends -o Dir::State::status="$STAGE/empty-status" -o Dir::Cache::archives="$PWD" install "${packages[@]}" >/dev/null
    sha256sum platform packages.txt Packages ./*.deb > SHA256SUMS
  )
fi
if [[ "$ARCH" == amd64 && ! -f "$STAGED_CORES/ICMPTunnel-linux-amd64" ]]; then
  icmp="$STAGED_CORES/ICMPTunnel-linux-amd64"
  if ! curl -fsSL --retry 2 --connect-timeout 10 --max-time 60 -o "$icmp" https://github.com/Qteam-official/ICMPTunnel/releases/download/v1.1.0/ICMPTunnel-linux-amd64 ||
     ! printf '%s  %s\n' 4cb34a6d0faf9292d1dc21b01fbeb1e1b176d2d4c728422934b7a1944d772c77 "$icmp" | sha256sum -c --status; then
    rm -f "$icmp"
    echo "Optional ICMP core unavailable. Supply it separately with --icmp-core." >&2
  fi
fi

OUT_DIR="${KEROV_OUT_DIR:-$(dirname "$SRC_DIR")}"
mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd -P)"
OUT_ZIP="$OUT_DIR/kerov-tunnel-full-offline.zip"
(
  cd "$STAGE/kerov-tunnel"
  find . -type f ! -path './SHA256SUMS' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
  sha256sum --check --quiet --strict SHA256SUMS
)
out_stage=$(mktemp -d "$OUT_DIR/.kerov-bundle.XXXXXXXX")
trap 'rm -rf -- "$STAGE" "$out_stage"' EXIT
(cd "$STAGE" && zip -qr "$out_stage/release.zip" kerov-tunnel)
unzip -tq "$out_stage/release.zip"
mv -fT "$out_stage/release.zip" "$OUT_ZIP"
ok "Offline bundle created: $OUT_ZIP"

echo "Transfer the archive over SSH and compare this SHA256 on the target:"
sha256sum "$OUT_ZIP"
echo -e "${C_G}  After extraction: cd kerov-tunnel && sudo bash kerov-install.sh --offline${C_N}"
