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
. /etc/os-release
host_arch=$(dpkg --print-architecture)
target_os="$VERSION_ID"
target_arch="$host_arch"
while (( $# )); do
  case "$1" in
    --target-os) (( $# >= 2 )) || err "Pass an Ubuntu version after --target-os."; target_os="$2"; shift ;;
    --target-arch) (( $# >= 2 )) || err "Pass amd64 after --target-arch."; target_arch="$2"; shift ;;
    *) err "Unknown bundle argument: $1" ;;
  esac
  shift
done
case "$target_arch" in amd64) ;; *) err "Unsupported target architecture: $target_arch" ;; esac
target_id="$ID"
ubuntu_archive=false
if [[ "$ID" == ubuntu || "$target_os" != "$VERSION_ID" ]]; then
  case "$target_os" in
    22.04) suite=jammy ;;
    24.04) suite=noble ;;
    26.04) suite=resolute ;;
    *) err "Ubuntu target must be 22.04, 24.04 or 26.04." ;;
  esac
  target_id=ubuntu
  ubuntu_archive=true
elif [[ "$target_arch" != "$host_arch" ]]; then
  err "Cross-architecture builds use an Ubuntu target. Set --target-os to an Ubuntu version."
fi

# Verify the downloaded source tree before running helpers or collecting packages.
[[ -f "$SRC_DIR/SHA256SUMS" && ! -L "$SRC_DIR/SHA256SUMS" ]] ||
  err "Missing release checksum manifest. Extract a complete trusted archive."
(cd "$SRC_DIR" && sha256sum --strict --quiet -c SHA256SUMS) ||
  err "Release file verification failed."
source "$SRC_DIR/udp2raw-bundle.sh"
source "$SRC_DIR/offline-apt.sh"

for tool in zip unzip curl dpkg-scanpackages; do
  command -v "$tool" >/dev/null || { apt-get update -qq && apt-get install -y -qq zip unzip curl dpkg-dev tar gzip; break; }
done

ARCH="$target_arch"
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
(cd "$SRC_DIR" && tar --exclude=__pycache__ -cf - kerov*.py *.sh README.md CHANGELOG.md web cores docs tests fonts .gitattributes .gitignore) | tar -xf - -C "$STAGE/kerov-tunnel"
# Official releases provide corresponding GPL/AGPL source at the same release URL.
# Self-built/local distributions keep the source archives because that offer is not
# guaranteed for an arbitrary working tree. No source ZIP is required at install time.
if [[ -n "${KEROV_RELEASE_SOURCE_TAG:-}" ]]; then
  version=$(awk -F'"' '/^KEROV_VERSION = "/ {print $2}' "$SRC_DIR/kerov.py")
  [[ "$KEROV_RELEASE_SOURCE_TAG" =~ ^v[0-9]+[.][0-9]+[.][0-9]+$ && "$KEROV_RELEASE_SOURCE_TAG" == "$version" ]] ||
    err "Source release tag must match the runtime version."
  for path in cores/ctunnel/C-Tunnel-v2.1.0-source.tar.gz cores/direct/psiphon-source-amd64.tar.gz cores/rakhsh/rakhsh-source.tar.gz cores/rakhsh/shabdiz-source.tar.gz; do
    [[ -s "$STAGE/kerov-tunnel/$path" ]] || err "Corresponding source missing: $path"
    rm -- "$STAGE/kerov-tunnel/$path"
  done
  cat > "$STAGE/kerov-tunnel/COMPONENT-SOURCES.md" <<EOF
Component Corresponding Source — optional for installation

The license notices are included in this binary archive. For C-Tunnel, Psiphon,
Rakhsh and Shabdiz, obtain the corresponding source without additional charge
from the same release:

https://github.com/Mahansimon/kerov-tunnel-fresh/releases/download/$version/Kerov-Component-Sources.zip

The source asset is not required on an offline target. Keep the release and its source asset available.
EOF
fi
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

if [[ "$ARCH" == amd64 ]]; then
  icmp="$STAGED_CORES/ICMPTunnel-linux-amd64"
  if [[ ! -f "$icmp" ]]; then
    info "Fetching the official ICMP Tunnel v1.1.0 binary..."
    curl -q -fsSL --proto '=https' --proto-redir '=https' \
      --retry 2 --connect-timeout 10 --max-time 60 -o "$icmp" \
      https://github.com/Qteam-official/ICMPTunnel/releases/download/v1.1.0/ICMPTunnel-linux-amd64 ||
      err "Could not download ICMP Tunnel. The complete amd64 bundle was not created."
  fi
  printf '%s  %s\n' 4cb34a6d0faf9292d1dc21b01fbeb1e1b176d2d4c728422934b7a1944d772c77 "$icmp" |
    sha256sum --check --status || err "ICMP Tunnel checksum mismatch. The complete amd64 bundle was not created."
  ok "ICMP Tunnel v1.1.0 included."
fi

[[ "${KEROV_INCLUDE_DEBS:-1}" == 1 ]] || err "Full offline builds require DEB packages."
if [[ "${KEROV_INCLUDE_DEBS:-1}" == 1 ]]; then
  info "Collecting dependencies for $target_id $target_os / $ARCH..."
  (
    mkdir -p "$STAGE/kerov-tunnel/offline-debs" "$STAGE/apt-archives/partial"
    cd "$STAGE/kerov-tunnel/offline-debs"
    printf '%s\n' "$target_id-$target_os-$ARCH" > platform
    packages=(python3 python3-rich python3-psutil python3-yaml python3-cryptography iproute2 openssl ca-certificates iputils-ping iptables libpcap-dev strongswan strongswan-swanctl wireguard-tools socat tar gzip curl wget jq unzip procps kmod systemd xz-utils strongswan-pki nginx certbot openssh-client tor tor-geoipdb)
    echo "${packages[*]}" > packages.txt
    touch "$STAGE/empty-status"
    options=(-o "Dir::State::status=$STAGE/empty-status" -o "Dir::Cache::archives=$STAGE/apt-archives"
      -o "APT::Architecture=$ARCH" -o "APT::Architectures=$ARCH" -o "APT::Sandbox::User=$(id -un)"
      -o Acquire::Languages=none -o APT::Update::Error-Mode=any -o Acquire::Retries=2
      -o Acquire::https::Timeout=30 -o Acquire::http::Timeout=30)
    if [[ "$ubuntu_archive" == true ]]; then
      keyring="${KEROV_UBUNTU_KEYRING:-/usr/share/keyrings/ubuntu-archive-keyring.gpg}"
      [[ -r "$keyring" && "$keyring" == /* && "$keyring" != *[[:space:]]* ]] ||
        err "Ubuntu archive keyring missing. Install ubuntu-keyring on the build host."
      mirror=https://archive.ubuntu.com/ubuntu
      mkdir -p "$STAGE"/{apt-sources,apt-lists/partial}
      printf 'deb [arch=%s signed-by=%s] %s %s main universe\n' "$ARCH" "$keyring" "$mirror" "$suite" > "$STAGE/ubuntu.list"
      printf 'deb [arch=%s signed-by=%s] %s %s-updates main universe\n' "$ARCH" "$keyring" "$mirror" "$suite" >> "$STAGE/ubuntu.list"
      printf 'deb [arch=%s signed-by=%s] %s %s-security main universe\n' "$ARCH" "$keyring" "$mirror" "$suite" >> "$STAGE/ubuntu.list"
      options+=(-o "Dir::Etc::sourcelist=$STAGE/ubuntu.list" -o "Dir::Etc::sourceparts=$STAGE/apt-sources"
        -o "Dir::State::lists=$STAGE/apt-lists" -o Acquire::IndexTargets::deb::DEP-11::DefaultEnabled=false)
    fi
    apt-get "${options[@]}" update -qq || err "Could not refresh package indexes for $target_id $target_os / $ARCH."
    if ! apt-get "${options[@]}" --download-only --no-remove --no-install-recommends -y install "${packages[@]}"; then
      info "Retrying with refreshed indexes for $target_id $target_os / $ARCH..."
      apt-get "${options[@]}" -o Acquire::https::No-Cache=true -o Acquire::http::No-Cache=true update -qq &&
        apt-get "${options[@]}" --download-only --no-remove --no-install-recommends -y install "${packages[@]}" ||
        err "Could not download the offline dependency set for $target_id $target_os / $ARCH."
    fi
    cp -- "$STAGE"/apt-archives/*.deb .
    dpkg-scanpackages --multiversion . /dev/null > Packages 2>"$STAGE/package-index.log" ||
      { cat "$STAGE/package-index.log" >&2; err "Could not generate the offline package index."; }
    [[ -s Packages ]] || err "No package index."
    kerov_offline_apt "$PWD" build "$ARCH" "${packages[@]}" ||
      err "Downloaded packages cannot be installed using the local repository alone."
    sha256sum platform packages.txt Packages ./*.deb > SHA256SUMS
  )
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
(cd "$STAGE" && zip -9qr "$out_stage/release.zip" kerov-tunnel)
unzip -tq "$out_stage/release.zip"
mv -fT "$out_stage/release.zip" "$OUT_ZIP"
ok "Offline bundle created for $target_id $target_os / $ARCH: $OUT_ZIP"

echo "Transfer the archive over SSH and compare this SHA256 on the target:"
sha256sum "$OUT_ZIP"
echo -e "${C_G}  After extraction: cd kerov-tunnel && sudo bash kerov-install.sh --offline${C_N}"
