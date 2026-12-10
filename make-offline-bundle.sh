#!/usr/bin/env bash
# ==============================================================================
#  Kerov Tunnel — 100% Offline Bundle Builder (Run on Foreign Server)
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

command -v zip >/dev/null 2>&1 || { apt-get update -qq && apt-get install -y -qq zip curl jq tar gzip >/dev/null 2>&1; }

ARCH=$(kerov_udp2raw_arch) || err "Unsupported arch: $(uname -m)"
(cd "$CORES_DIR" && sha256sum -c paqet-plus-SHA256SUMS) ||
  err "Packaged paqet-plus binaries are missing or invalid."
(cd "$CORES_DIR/rakhsh" && sha256sum -c rakhsh-x86_64-unknown-linux-musl.sha256) ||
  err "The Linux amd64 Rakhsh bundle is missing or invalid."

STAGE=$(mktemp -d)
trap 'rm -rf -- "$STAGE"' EXIT
mkdir -p "$STAGE/kerov-tunnel"
(cd "$SRC_DIR" && tar --exclude=.git --exclude=__pycache__ -cf - .) | tar -xf - -C "$STAGE/kerov-tunnel"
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

OUT_DIR="${KEROV_OUT_DIR:-$(dirname "$SRC_DIR")}"
mkdir -p "$OUT_DIR"
OUT_DIR="$(cd "$OUT_DIR" && pwd -P)"
OUT_ZIP="$OUT_DIR/kerov-tunnel-full-offline.zip"
rm -f "$OUT_ZIP"
(cd "$STAGE" && zip -qr "$OUT_ZIP" kerov-tunnel)
rm -rf "$STAGE"
ok "Offline bundle created: $OUT_ZIP"

PUB_IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i=="src") print $(i+1)}' | head -1 || true)
echo ""
echo -e "${C_Y}  Transfer $OUT_ZIP to the target server.${C_N}"
if [[ -n "$PUB_IP" ]]; then
  echo -e "${C_C}  Optional file server: (cd $OUT_DIR && python3 -m http.server 8899)${C_N}"
  echo -e "${C_Y}  On the target, download: wget http://$PUB_IP:8899/kerov-tunnel-full-offline.zip${C_N}"
fi
echo -e "${C_G}  After extraction: cd kerov-tunnel && sudo bash kerov-install.sh --offline${C_N}"
