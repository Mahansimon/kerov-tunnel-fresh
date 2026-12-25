#!/usr/bin/env bash
# ==============================================================================
#  Kerov Tunnel v6.6.1 — All-in-One Installer (11 Engines • Offline-First • Ubuntu 22+)
# ==============================================================================
set -euo pipefail
[[ "$(uname -m)" == x86_64 && "$(dpkg --print-architecture)" == amd64 ]] || { echo "Kerov requires Linux AMD64." >&2; exit 2; }

C_C='\033[1;37m'; C_M='\033[1;31m'; C_G='\033[1;37m'; C_Y='\033[1;33m'; C_R='\033[0;31m'; C_N='\033[0m'
ok()   { echo -e "${C_G}  [✔]${C_N} $*"; }
info() { echo -e "${C_C}  [•]${C_N} $*"; }
warn() { echo -e "${C_Y}  [!]${C_N} $*"; }
err()  { echo -e "${C_R}  [✗]${C_N} $*" >&2; exit 1; }

[[ "${1:-}" == --check-offline && $# == 1 ]] || [ "$(id -u)" -eq 0 ] || err "Run as root: sudo bash kerov-install.sh"

if [ -r /etc/os-release ]; then
  . /etc/os-release
  [ "${ID:-}" = "ubuntu" ] || [ "${ID_LIKE:-}" = "debian" ] || [ "${ID:-}" = "debian" ] || warn "Untested OS: ${PRETTY_NAME:-unknown}. Ubuntu 22.04+ is recommended."
fi
SRC_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
CORES_DIR="$SRC_DIR/cores"
KEROV_DIR="/opt/kerov"
KEROV_ETC="/etc/kerov"

cli_only=false
ctunnel_core_only=false
offline=false
strict_offline=false
repair_dependencies=false
check_only=false
upgrade=false
apply_network_tuning=false
icmp_core=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --cli-only) cli_only=true ;;
    --offline) offline=true; strict_offline=true ;;
    --check-offline) offline=true; check_only=true ;;
    --upgrade) upgrade=true; offline=true; strict_offline=true ;;
    --apply-network-tuning) apply_network_tuning=true ;;
    --repair-dependencies) repair_dependencies=true ;;
    --ctunnel-core-only) ctunnel_core_only=true ; offline=true ;;
    --icmp-core)
      [ "$#" -ge 2 ] || err "--icmp-core requires a path to the authorized Linux amd64 binary."
      icmp_core="$2"
      shift
      ;;
    --help|-h) echo "Usage: sudo bash kerov-install.sh [--offline | --check-offline | --cli-only | --repair-dependencies | --ctunnel-core-only] [--apply-network-tuning] [--icmp-core FILE]"; exit 0 ;;
    *) err "Usage: sudo bash kerov-install.sh [--cli-only | --offline | --check-offline | --upgrade | --repair-dependencies | --ctunnel-core-only] [--icmp-core /path/to/ICMPTunnel-linux-amd64]" ;;
  esac
  shift
done
if [ -n "$icmp_core" ] && [ ! -f "$icmp_core" ]; then
  err "ICMP core file not found: $icmp_core"
fi

if [[ "$apply_network_tuning" == true && ( "$check_only" == true || "$upgrade" == true || "$repair_dependencies" == true || "$ctunnel_core_only" == true ) ]]; then
  err "--apply-network-tuning is only for installation."
fi
if [[ "$check_only" == true && ( "$upgrade" == true || "$cli_only" == true || "$ctunnel_core_only" == true || "$repair_dependencies" == true ) ]]; then
  err "Conflicting installer modes."
fi

# Fail closed on missing/corrupt checksums before sourcing shell helpers or changing the host.
[[ -f "$SRC_DIR/SHA256SUMS" && ! -L "$SRC_DIR/SHA256SUMS" ]] ||
  err "Missing release checksum manifest. Extract a complete trusted Kerov archive."
(cd "$SRC_DIR" && sha256sum --strict --quiet -c SHA256SUMS) ||
  err "Release file verification failed. Extract a clean ZIP."
for runtime_file in "$SRC_DIR"/*.sh "$SRC_DIR"/kerov*.py "$SRC_DIR"/web/*; do
  [[ -f "$runtime_file" && ! -L "$runtime_file" ]] || err "Invalid runtime file: $runtime_file"
  runtime_path="./${runtime_file#"$SRC_DIR/"}"
  awk -v file="$runtime_path" '$2==file{found=1} END{exit !found}' "$SRC_DIR/SHA256SUMS" ||
    err "Unlisted runtime file: $runtime_path"
done
source "$SRC_DIR/udp2raw-bundle.sh"

# Reinstalling a full offline release on an existing host uses the same file rollback
# and service restart transaction as the online updater. No network is used.
if [[ "$offline" == true && "$upgrade" == false && "$check_only" == false && "$cli_only" == false &&
      "$ctunnel_core_only" == false && "$repair_dependencies" == false && -d "$SRC_DIR/offline-debs" &&
      -f "$KEROV_DIR/kerov.py" ]]; then
  [[ "$apply_network_tuning" == false && -z "$icmp_core" ]] ||
    err "Apply optional tuning or custom ICMP changes separately from a full offline upgrade."
  exec bash "$SRC_DIR/setup-kerov.sh" --local-update "$SRC_DIR"
fi

run_dependency_step() {
  local description="$1" started="$SECONDS" status=0
  shift
  info "$description"
  "$@" || status=$?
  if (( status == 0 )); then
    ok "$description completed in $((SECONDS - started))s."
  else
    warn "$description failed after $((SECONDS - started))s (exit $status)."
  fi
  return "$status"
}

# Kerov launches its own Nginx processes. Keep the distribution's default
# listener inactive when installing Nginx for the first time.
install_apt_packages() (
  local masked=false state=""
  if ! command -v nginx >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
    state=$(systemctl show --property=LoadState --value nginx.service 2>/dev/null) || true
    if [[ "$state" == not-found ]]; then
      systemctl mask --runtime nginx.service >/dev/null ||
        err "Could not reserve the default Nginx listener during installation."
      masked=true
      trap 'systemctl unmask --runtime nginx.service >/dev/null' EXIT
      trap 'exit 130' INT
      trap 'exit 143' TERM
    fi
  fi
  local status=0
  DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l apt-get "$@" || status=$?
  if [[ "$masked" == true ]] && command -v nginx >/dev/null 2>&1; then
    systemctl disable nginx.service >/dev/null ||
      err "Could not disable the newly installed default Nginx listener."
  fi
  return "$status"
)

install_feature_dependencies() {
  local refresh="$1"
  local -a missing=()
  command -v swanctl >/dev/null 2>&1 || missing+=(strongswan-swanctl)
  command -v nginx >/dev/null 2>&1 || missing+=(nginx)
  if (( ${#missing[@]} )); then
    command -v apt-get >/dev/null 2>&1 || err "APT is required to install: ${missing[*]}"
    info "Installing Kerov system dependencies: ${missing[*]}"
    if [[ "$refresh" == true ]]; then
      run_dependency_step "Refreshing APT package lists from configured repositories" \
        apt-get -o Acquire::Retries=1 -o Acquire::http::Timeout=15 -o Acquire::https::Timeout=15 update ||
        warn "APT index refresh failed. Trying the cached package lists."
    fi
    info "APT can wait up to 120 seconds for another package operation to release the dpkg lock."
    run_dependency_step "Downloading and installing: ${missing[*]}" \
      install_apt_packages -o DPkg::Lock::Timeout=120 -o Acquire::Retries=1 \
      -o Acquire::http::Timeout=15 -o Acquire::https::Timeout=15 \
      --no-remove --no-install-recommends install -y "${missing[@]}" ||
      err "Could not install ${missing[*]} automatically. Review the APT error above."
  else
    info "Dependency check: nginx and swanctl are already installed."
  fi
  command -v swanctl >/dev/null 2>&1 || err "swanctl is still missing after dependency setup."
  command -v nginx >/dev/null 2>&1 || err "nginx is still missing after dependency setup."
  ok "Nginx and strongSwan swanctl are available."
}

if [[ "$repair_dependencies" == true ]]; then
  [[ "$offline" == false && "$cli_only" == false ]] ||
    err "--repair-dependencies requires online APT access."
  install_feature_dependencies true
  exit 0
fi

# Verify local release artifacts before changing services or installed binaries.
verify_release_assets() {
  local file digest
  while read -r digest file; do
    if [[ -f "$CORES_DIR/$file" ]]; then
      printf '%s  %s\n' "$digest" "$CORES_DIR/$file" | sha256sum -c --status || err "Invalid release asset: $file"
    fi
  done <<'HASHES'
903b0ee4516ce19935454ab5371c99aa3efbbae7a59d8252afac8f3ee35fe9c6 udp2raw-linux-amd64
183c8f379d8812de971c22119f225e4aa637329851eec9511e8ea99f7e824aa9 brokennode-linux-amd64
63100d0c2e168f447c1478b08544dfb145c0c2a6bc84318ed2862c7e4131b25e DaggerConnect
6931b4cefad948af639ad97984356ce04d4e61c4d2efdd9877eea455ef6514b1 backhaul_premium
4a330bd6b3a5a1e2f2c397c13d113c4b989a941fe59e1a8c8ebd463e0b81c1ec runtime.tar.gz
f3cf77fb92088a1a74278b1da0d48a07fe6a045bcfdfca3390c9d15708087bc1 paqet-plus-SHA256SUMS
87b8ae0b27222d950fd2b9f38abf62d53b7d2d539a3d58fbc856e9ca8e5308e0 rakhsh/rakhsh-x86_64-unknown-linux-musl
HASHES
}
verify_release_assets

install_brokennode_core() {
  local source="$CORES_DIR/brokennode-linux-amd64" target=/usr/local/bin/brokennode staging
  case "$(uname -m)" in
    x86_64|amd64)
      if [ ! -f "$source" ]; then
        [ -x "$target" ] || warn "Bundled BrokenNode amd64 core not found."
        return 0
      fi
      staging="$(mktemp /usr/local/bin/.brokennode.XXXXXX)"
      if ! install -m 0755 "$source" "$staging" || ! mv -f "$staging" "$target"; then
        rm -f -- "$staging"
        err "Could not install BrokenNode."
      fi
      ok "BrokenNode core installed from the bundle (amd64)."
      ;;
    *) warn "Bundled BrokenNode core requires Linux amd64." ;;
  esac
}

install_paqet_core() {
  local arch source target=/opt/paqet-plus/paqet-plus staging
  case "$(uname -m)" in
    x86_64|amd64) arch=amd64 ;;
    *) warn "No bundled paqet-plus core for this architecture."; return 0 ;;
  esac
  source="paqet-plus-linux-$arch"
  if [ ! -f "$CORES_DIR/$source" ]; then
    [ -x "$target" ] && return 0
    err "Bundled paqet-plus core missing: cores/$source"
  fi
  (cd "$CORES_DIR" && awk -v binary="$source" '$2 == binary {print}' paqet-plus-SHA256SUMS | sha256sum -c --status) ||
    err "Bundled paqet-plus checksum mismatch: $source"
  install -d -m 0755 /opt/paqet-plus
  staging="$(mktemp /opt/paqet-plus/.paqet-plus.XXXXXX)"
  if ! install -m 0755 "$CORES_DIR/$source" "$staging" || ! mv -f "$staging" "$target"; then
    rm -f -- "$staging"
    err "Could not install paqet-plus."
  fi
  ok "paqet-plus core installed from the bundle ($arch)."
}

install_added_cores() {
  case "$(uname -m)" in
    x86_64|amd64) ;;
    *)
      [ -z "$icmp_core" ] || err "The selected ICMP core requires Linux amd64."
      warn "ICMPTunnel requires Linux amd64."
      return 0
      ;;
  esac
  local core_dir=/usr/local/lib/kerov/cores
  install -d -m 0755 "$core_dir"
  install_icmp_core "$core_dir"
}


install_icmp_core() {
  local core_dir="$1" source="$icmp_core" staging header machine
  local target="$1/ICMPTunnel"
  local release_url="https://github.com/Qteam-official/ICMPTunnel/releases/download/v1.1.0/ICMPTunnel-linux-amd64"
  local release_sha256="4cb34a6d0faf9292d1dc21b01fbeb1e1b176d2d4c728422934b7a1944d772c77"

  if [ -z "$source" ] && [ -f "$CORES_DIR/ICMPTunnel-linux-amd64" ]; then
    source="$CORES_DIR/ICMPTunnel-linux-amd64"
    printf '%s  %s\n' "$release_sha256" "$source" | sha256sum -c --status || err "Invalid offline ICMP binary."
  fi
  if [ -z "$source" ]; then
    if [ -x "$target" ]; then
      ok "ICMP Tunnel core already installed."
      return
    fi
    if [ -x /usr/local/bin/ICMPTunnel ]; then
      source=/usr/local/bin/ICMPTunnel
    elif [ "$offline" = true ]; then
      warn "ICMP Tunnel core unavailable locally. Pass --icmp-core to install it offline."
      return
    elif ! command -v curl >/dev/null 2>&1; then
      warn "ICMP Tunnel download needs curl. For offline installation, pass --icmp-core."
      return
    fi
  fi

  staging="$(mktemp "$core_dir/.ICMPTunnel.XXXXXX")"
  if [ -n "$source" ]; then
    if ! install -m 0600 -- "$source" "$staging"; then
      rm -f -- "$staging"
      err "Could not read the ICMP core: $source"
    fi
  else
    info "Downloading ICMPTunnel v1.1.0 from Q-TEAM..."
    if ! curl -q -fsSL --proto '=https' --proto-redir '=https' \
      --connect-timeout 10 --max-time 30 -o "$staging" "$release_url"; then
      rm -f -- "$staging"
      warn "Could not reach the official ICMP release. For offline installation, pass --icmp-core."
      return
    fi
    if ! printf '%s  %s\n' "$release_sha256" "$staging" | sha256sum --check --status; then
      rm -f -- "$staging"
      warn "ICMP release checksum mismatch. For offline installation, pass --icmp-core."
      return
    fi
  fi

  header="$(od -An -tx1 -N6 -- "$staging" | tr -d '[:space:]')"
  machine="$(od -An -tx1 -j18 -N2 -- "$staging" | tr -d '[:space:]')"
  if [ "$header" != 7f454c460201 ] || [ "$machine" != 3e00 ]; then
    rm -f -- "$staging"
    err "ICMP core must be a Linux amd64 ELF executable."
  fi
  if ! chmod 0755 -- "$staging" || ! mv -f -- "$staging" "$target"; then
    rm -f -- "$staging"
    err "Could not install the ICMP core."
  fi
  ok "ICMP Tunnel core installed."
}

ctunnel_archive_member() {
  local archive="$1" member="$2"
  if command -v xz >/dev/null 2>&1; then
    tar -xOJf "$archive" -- "$member"
  elif command -v python3 >/dev/null 2>&1; then
    python3 - "$archive" "$member" <<'PYCORE'
import shutil
import sys
import tarfile

with tarfile.open(sys.argv[1], "r:xz") as package:
    member = package.getmember(sys.argv[2])
    if not member.isfile() or member.size > 32 * 1024 * 1024:
        sys.exit("Invalid C-Tunnel binary in archive.")
    with package.extractfile(member) as stream:
        shutil.copyfileobj(stream, sys.stdout.buffer)
PYCORE
  else
    return 1
  fi
}

stage_ctunnel_assets() {
  local arch="$1" work_dir="$2" asset line
  local packed="$CORES_DIR/ctunnel/ctunnel-linux-$1.tar.xz"
  local release="https://github.com/CIAUB/C-Tunnel/releases/download/v2.1.0"
  local -a assets=("ctunnel-linux-$arch" "ctunnel-engine-linux-$arch" "ctunnel-kernel.sh"
    "ctunnel@.service" "ctunnel-engine@.service" "ctunnel-agent.service")
  for asset in SHA256SUMS "${assets[@]}"; do
    if [ -f "$CORES_DIR/ctunnel/$asset" ]; then
      cp -- "$CORES_DIR/ctunnel/$asset" "$work_dir/$asset"
    elif [[ "$asset" == "ctunnel-linux-$arch" || "$asset" == "ctunnel-engine-linux-$arch" ]] &&
         [ -f "$packed" ]; then
      ctunnel_archive_member "$packed" "$asset" > "$work_dir/$asset" ||
        err "Could not extract C-Tunnel $asset. Use the complete archive and install xz-utils or Python 3."
    elif [ "$offline" = true ]; then
      err "Missing bundled C-Tunnel asset: $asset. Extract the complete ZIP."
    elif ! command -v curl >/dev/null 2>&1 || ! curl -q -fsSL --proto '=https' --proto-redir '=https' \
      --connect-timeout 8 --max-time 45 -o "$work_dir/$asset" "$release/$asset"; then
      err "C-Tunnel asset unavailable: $asset. Extract the complete ZIP or rerun when GitHub is reachable."
    fi
    if [ "$asset" = SHA256SUMS ]; then
      if ! printf '%s  %s\n' a419de427a28ca4af4c59416e8af772744a6e9c98cff1d0c9119d9b1b05817b3 "$work_dir/$asset" | sha256sum -c --status; then
        err "C-Tunnel release manifest checksum mismatch."
      fi
    else
      line="$(awk -v name="$asset" '$2 == name {print $1}' "$work_dir/SHA256SUMS")"
      if ! printf '%s  %s\n' "$line" "$work_dir/$asset" | sha256sum -c --status; then
        err "C-Tunnel asset checksum mismatch: $asset"
      fi
    fi
  done
}

install_ctunnel_core() (
  local arch work_dir stage source target mode changed=false
  case "$(uname -m)" in
    x86_64|amd64) arch=amd64 ;;
    *) err "C-Tunnel has no Linux binary for $(uname -m)." ;;
  esac
  work_dir="$(mktemp -d)"
  trap 'rm -rf -- "$work_dir"' EXIT
  info "Verifying official C-Tunnel v2.1.0 assets..."
  stage_ctunnel_assets "$arch" "$work_dir"
  install -d -m 0755 /usr/local/lib/ctunnel
  install -d -m 0700 /etc/ctunnel /etc/ctunnel/tunnels
  while read -r source target mode; do
    source="${source//ARCH/$arch}"
    if cmp -s -- "$work_dir/$source" "$target" && [ "$(stat -c %a -- "$target")" = "${mode#0}" ]; then
      continue
    fi
    stage="$(mktemp "$(dirname "$target")/.kerov-ctunnel.XXXXXX")"
    if ! install -m "$mode" "$work_dir/$source" "$stage" || ! mv -f -- "$stage" "$target"; then
      rm -f -- "$stage"
      err "Could not install C-Tunnel asset: $source"
    fi
    changed=true
  done <<'EOF'
ctunnel-linux-ARCH /usr/local/bin/ctunnel 0755
ctunnel-engine-linux-ARCH /usr/local/bin/ctunnel-engine 0755
ctunnel-kernel.sh /usr/local/lib/ctunnel/ctunnel-kernel 0755
ctunnel@.service /etc/systemd/system/ctunnel@.service 0644
ctunnel-engine@.service /etc/systemd/system/ctunnel-engine@.service 0644
ctunnel-agent.service /etc/systemd/system/ctunnel-agent.service 0644
EOF
  if [ "$changed" = true ]; then
    systemctl daemon-reload || warn "Reload systemd on this host before creating C-Tunnel tunnels."
    ok "C-Tunnel v2.1.0 core installed."
  else
    ok "C-Tunnel v2.1.0 core already installed."
  fi
)

# Replace files atomically, including binaries used by running tunnels.
install_release_file() (
  local mode="$1" source="$2" target="$3" stage
  if [ -f "$target" ] && [ ! -L "$target" ] && cmp -s -- "$source" "$target" &&
      [ "$(stat -c %a -- "$target")" = "${mode#0}" ]; then
    exit 0
  fi
  stage=$(mktemp "$(dirname "$target")/.kerov-install.XXXXXX")
  trap 'rm -f -- "$stage"' EXIT
  install -m "$mode" -- "$source" "$stage" && mv -fT -- "$stage" "$target"
)

install_dagger_and_backhaul() (
  local glibc_version runtime stage lib
  case "$(uname -m)" in
    x86_64|amd64) ;;
    *) warn "Bundled DaggerConnect and Backhaul cores require Linux amd64."; return 0 ;;
  esac
  if [ -f "$CORES_DIR/DaggerConnect" ]; then
    glibc_version=$(getconf GNU_LIBC_VERSION 2>/dev/null | awk '{print $2}')
    if python3 -c 'import sys; v=tuple(map(int,sys.argv[1].split("."))); sys.exit(0 if v>=(2,34) else 1)' "${glibc_version:-2.35}"; then
      install_release_file 0755 "$CORES_DIR/DaggerConnect" /usr/local/bin/DaggerLauncher
    elif [ -f "$CORES_DIR/runtime.tar.gz" ]; then
      runtime="/usr/local/lib/DaggerConnect-offline-v4.3.1"
      mkdir -p "$runtime/lib"
      stage=$(mktemp -d)
      trap 'rm -rf -- "$stage"' EXIT
      tar -xzf "$CORES_DIR/runtime.tar.gz" -C "$stage"
      for lib in "$stage"/*; do
        install_release_file 0755 "$lib" "$runtime/lib/${lib##*/}"
      done
      install_release_file 0755 "$CORES_DIR/DaggerConnect" "$runtime/DaggerConnect"
      printf '#!/bin/sh\nexec "%s/lib/ld-linux-x86-64.so.2" --library-path "%s/lib" "%s/DaggerConnect" "$@"\n' "$runtime" "$runtime" "$runtime" > "$stage/launcher"
      install_release_file 0755 "$stage/launcher" /usr/local/bin/DaggerLauncher
    else
      install_release_file 0755 "$CORES_DIR/DaggerConnect" /usr/local/bin/DaggerLauncher
    fi
    ok "DaggerConnect core installed (offline)."
  elif [ -x /usr/local/bin/DaggerLauncher ]; then
    ok "DaggerConnect core already installed."
  else
    warn "Bundled DaggerConnect not found."
  fi

  if [ -f "$CORES_DIR/backhaul_premium" ]; then
    install_release_file 0755 "$CORES_DIR/backhaul_premium" /usr/local/bin/backhaul_premium
    install -d -m 0755 /root/backhaul-core
    ln -sfT /usr/local/bin/backhaul_premium /root/backhaul-core/backhaul_premium
    ok "Backhaul Premium core installed (offline)."
  elif [ -x /usr/local/bin/backhaul_premium ]; then
    ok "Backhaul Premium core already installed."
  else
    warn "Bundled Backhaul Premium not found."
  fi
)

install_udp2raw_binary() (
  local target=/usr/local/bin/udp2raw staging
  staging=$(mktemp "$(dirname "$target")/.udp2raw.XXXXXX")
  trap 'rm -f -- "$staging"' EXIT
  install -m 0755 "$1" "$staging" && mv -fT -- "$staging" "$target"
)

install_local_udp2raw() {
  local arch binary target=/usr/local/bin/udp2raw
  arch=$(kerov_udp2raw_arch) || return 1
  if binary=$(kerov_udp2raw_bundled "$CORES_DIR" "$arch"); then
    install_udp2raw_binary "$binary" || err "Could not install udp2raw."
    ok "udp2raw core installed from the bundle ($arch)."
  elif [ -x "$target" ] && kerov_udp2raw_matches_arch "$target" "$arch"; then
    ok "udp2raw core already installed ($arch)."
  else
    return 1
  fi
}

install_rakhsh_core() {
  case "$(uname -m)" in
    x86_64|amd64) ;;
    *) return 0 ;;
  esac
  local asset="rakhsh-x86_64-unknown-linux-musl"
  local binary="$CORES_DIR/rakhsh/$asset"
  [ -f "$binary" ] || err "Bundled Rakhsh v0.2.0 is missing. Extract the complete Kerov archive."
  printf '%s  %s\n' '87b8ae0b27222d950fd2b9f38abf62d53b7d2d539a3d58fbc856e9ca8e5308e0' "$binary" |
    sha256sum --check --status || err "Bundled Rakhsh v0.2.0 failed SHA-256 verification."
  install -d -m 0755 /usr/local/lib/kerov/cores
  install_release_file 0755 "$binary" /usr/local/lib/kerov/cores/rakhsh ||
    err "The bundled Rakhsh executable could not be installed."
  ok "Rakhsh v0.2.0 core installed (Linux amd64)."
}

overal_archive() {
  local asset digest
  case "$1" in
    amd64) digest=d0d2d71165c41c77787f1c9aafe0ae31d1b5fb677ad20071200067382976178d ;;
    *) return 1 ;;
  esac
  asset="$CORES_DIR/overal/frp_0.63.0_linux_$1.tar.gz"
  [ -f "$asset" ] || return 1
  printf '%s  %s\n' "$digest" "$asset" | sha256sum --strict -c --status || return 1
  printf '%s\n' "$asset"
}

install_overal_core() (
  local arch archive stage release core
  arch=$(kerov_udp2raw_arch) || err "No Overal-Tun release for this CPU."
  archive=$(overal_archive "$arch") || err "Missing or invalid bundled Overal-Tun FRP archive ($arch)."
  stage=$(mktemp -d)
  trap 'rm -rf -- "$stage"' EXIT
  release="frp_0.63.0_linux_$arch"
  install -d -m 0755 /usr/local/lib/kerov/cores
  for core in frps frpc; do
    tar -xOzf "$archive" -- "$release/$core" > "$stage/$core" ||
      err "Could not extract Overal-Tun $core."
    install_release_file 0755 "$stage/$core" "/usr/local/lib/kerov/cores/overal-$core" ||
      err "Could not install Overal-Tun $core."
  done
  ok "Overal-Tun FRP v0.63.0 installed from the bundle ($arch)."
)

install_direct_assets() {
  local arch file
  arch=$(kerov_udp2raw_arch) || err "Direct-MultiTunnel supports Linux amd64."
  install -d -m 0755 "$KEROV_DIR/direct-assets"
  for file in "psiphon-$arch.xz" "opera-$arch.xz" psiphon.config ASSETS-SHA256SUMS; do
    install_release_file 0644 "$CORES_DIR/direct/$file" "$KEROV_DIR/direct-assets/$file" ||
      err "Could not stage Direct-MultiTunnel asset: $file"
  done
}

install_cli() {
  install_rakhsh_core
  install_overal_core
  install -d "$KEROV_DIR"
  install_direct_assets
  local file mode
  # The manifest above verifies every module, including future UI/doctor/backup modules.
  for file in "$SRC_DIR"/kerov*.py "$SRC_DIR/setup-kerov.sh"; do
    mode=0644
    [[ "${file##*/}" != kerov.py ]] || mode=0755
    install_release_file "$mode" "$file" "$KEROV_DIR/${file##*/}"
  done
  install -d -m 0755 "$KEROV_DIR/web"
  for file in "$SRC_DIR"/web/*; do
    install_release_file 0644 "$file" "$KEROV_DIR/web/${file##*/}"
  done
  # Licensed fonts are supplied separately by the server owner.
  for file in Peyda-Regular.woff2 Peyda-Medium.woff2 Peyda-ExtraBold.woff2 YekanBakh-Bold.woff2 TrajanPro-Bold.woff2; do
    local font="$SRC_DIR/fonts/$file"
    if [[ -f "$font" && ! -L "$font" ]]; then
      if python3 - "$font" <<'PYFONT'
import os,sys,struct
with open(sys.argv[1],"rb") as f:
    size=os.fstat(f.fileno()).st_size
    header=f.read(48)
    if not (48<size<=16777216 and header[:4]==b"wOF2" and struct.unpack(">I",header[8:12])[0]==size):
        raise SystemExit(1)
PYFONT
      then
        install_release_file 0644 "$font" "$KEROV_DIR/web/$file"
      else
        warn "Invalid WOFF2 file skipped: $file"
      fi
    fi
  done
  ln -sfT "$KEROV_DIR/kerov.py" /usr/local/bin/kerov
  if [ "$upgrade" = false ]; then
    for file in kerov-web.service kerov-watchdog.service kerov-balance-probe.service; do
      if systemctl is-active --quiet "$file"; then
        systemctl restart "$file" || warn "Could not restart $file."
      fi
    done
  fi
  if [ "$upgrade" = false ]; then
    ok "Kerov Tunnel v6.6.1 installed! Launch anytime with: sudo kerov"
  fi
}

# Whole-host kernel settings are opt-in, identically for online and offline installation.
# Do not reload unrelated sysctl configuration.
maybe_apply_network_tuning() {
  if [[ "$apply_network_tuning" == false ]]; then
    info "Global kernel/network tuning left unchanged. To opt in use --apply-network-tuning."
    return
  fi
  modprobe tcp_bbr 2>/dev/null || warn "BBR module unavailable."
  cat > /etc/sysctl.d/99-kerov.conf <<'EOF'
net.ipv4.ip_forward = 1
net.core.default_qdisc = fq
net.ipv4.tcp_congestion_control = bbr
net.core.rmem_max = 67108864
net.core.wmem_max = 67108864
net.core.rmem_default = 33554432
net.core.wmem_default = 33554432
net.ipv4.tcp_rmem = 4096 87380 33554432
net.ipv4.tcp_wmem = 4096 65536 33554432
net.core.netdev_max_backlog = 16384
net.ipv4.tcp_mtu_probing = 1
EOF
  if ! sysctl -p /etc/sysctl.d/99-kerov.conf; then
    warn "Some optional tuning settings could not be applied. Review /etc/sysctl.d/99-kerov.conf."
  fi
}

if [ "$ctunnel_core_only" = true ]; then
  command -v systemctl >/dev/null 2>&1 || err "Required command not found: systemctl"
  install_ctunnel_core
  exit 0
fi

if [[ "$offline" == true ]]; then
  arch=$(kerov_udp2raw_arch) || err "Unsupported CPU."
  info "Offline checks for $ID $VERSION_ID / $arch"
  for file in kerov.py kerov_{health,web,web_form,web_worker,rakhsh,overal,overal_shield,overal_ops,overal_gateway,overal_ssh,overal_smart,direct,balance,balance_auto,balance_gre,tailscale}.py setup-kerov.sh web/app.js; do
    [[ -s "$SRC_DIR/$file" ]] || err "Missing release file: $file"
  done
  if [[ "$arch" == amd64 ]]; then
    for file in rakhsh/rakhsh-x86_64-unknown-linux-musl DaggerConnect backhaul_premium brokennode-linux-amd64; do
      [[ -s "$CORES_DIR/$file" ]] || err "Incomplete amd64 bundle: $file"
    done
    if [[ -f "$CORES_DIR/ICMPTunnel-linux-amd64" && -z "$icmp_core" ]]; then
      printf '%s  %s\n' 4cb34a6d0faf9292d1dc21b01fbeb1e1b176d2d4c728422934b7a1944d772c77 "$CORES_DIR/ICMPTunnel-linux-amd64" | sha256sum -c --status || err "Invalid optional ICMP asset."
    fi
    [[ -n "$icmp_core" || -s "$CORES_DIR/ICMPTunnel-linux-amd64" || -x /usr/local/bin/ICMPTunnel || -x /usr/local/lib/kerov/cores/ICMPTunnel ]] || warn "Optional ICMP binary not included."
  fi
  (cd "$CORES_DIR" && sha256sum --check --status paqet-plus-SHA256SUMS) || err "Paqet release verification failed."
  if [[ -d "$SRC_DIR/offline-debs" ]] && ! command -v xz >/dev/null 2>&1 &&
     ! python3 -B -c 'import lzma' >/dev/null 2>&1; then
    archive="./cores/ctunnel/ctunnel-linux-$arch.tar.xz"
    [[ -s "$SRC_DIR/$archive" && -s "$SRC_DIR/SHA256SUMS" ]] &&
      awk -v path="$archive" '$2 == path { found = 1 } END { exit !found }' "$SRC_DIR/SHA256SUMS" ||
      err "Missing checksum or bundled C-Tunnel archive for $arch."
    info "C-Tunnel archive checksum verified. Its members are checked after installing offline dependencies."
  else
    (
      stage=$(mktemp -d)
      trap 'rm -rf -- "$stage"' EXIT
      stage_ctunnel_assets "$arch" "$stage"
    ) || err "C-Tunnel verification failed."
  fi
  [[ -s "$CORES_DIR/paqet-plus-linux-$arch" ]] || err "Missing paqet-plus-linux-$arch"
  overal_archive "$arch" >/dev/null || err "Missing or invalid bundled Overal-Tun FRP archive ($arch)."
  (
    cd "$CORES_DIR/direct"
    sha256sum --strict --status -c ASSETS-SHA256SUMS
  ) || err "Missing or invalid Direct-MultiTunnel binaries."
  if [[ -d "$SRC_DIR/offline-debs" ]]; then
    kerov_udp2raw_bundled "$CORES_DIR" "$arch" >/dev/null || err "Complete offline bundle lacks verified udp2raw."
    [[ -s "$CORES_DIR/ICMPTunnel-linux-amd64" ]] || err "Complete offline bundle lacks the ICMP core."
  else
    kerov_udp2raw_bundled "$CORES_DIR" "$arch" >/dev/null || warn "No compatible udp2raw in bundle."
    warn "Base ZIP only. System packages must already be installed."
  fi
fi
if [ "$cli_only" = true ] || [ "$offline" = true ]; then
  if [[ "$offline" == true && "$cli_only" == false && -d "$SRC_DIR/offline-debs" ]]; then
    (
      cd "$SRC_DIR/offline-debs"
      target_arch=$(dpkg --print-architecture)
      host_platform="$ID-$VERSION_ID-$target_arch"
      bundle_platform=$(cat platform) || err "Offline package platform file is missing."
      [[ "$bundle_platform" == "$host_platform" ]] ||
        err "Offline package platform mismatch. Bundle: $bundle_platform. Server: $host_platform. Rebuild for this server's Ubuntu version and architecture."
      sha256sum --strict -c --status SHA256SUMS || err "Damaged offline dependency bundle."
      [[ "$(find . -maxdepth 1 -name '*.deb' | wc -l)" == "$(grep -c '\.deb$' SHA256SUMS)" ]] || err "Unexpected offline package."
      read -ra packages < packages.txt
      (( ${#packages[@]} > 0 )) || err "Empty package list."
      for package in "${packages[@]}"; do
        [[ "$package" =~ ^[a-z0-9][a-z0-9.+-]*$ ]] || err "Invalid package name."
      done
      source "$SRC_DIR/offline-apt.sh"
      apt_mode=install
      [[ "$check_only" == false ]] || apt_mode=check
      kerov_offline_apt "$PWD" "$apt_mode" "$target_arch" "${packages[@]}" ||
        err "Offline dependency $apt_mode failed for $host_platform. See the APT error above."
    )
  fi
  if [[ "$check_only" == true && -d "$SRC_DIR/offline-debs" ]]; then
    ok "Offline archives, platform and local APT dependency resolution checked. No changes made."
    exit 0
  fi
  for dependency in python3 ip systemctl; do
    command -v "$dependency" >/dev/null 2>&1 || err "Required command not found: $dependency"
  done
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$KEROV_DIR" python3 -c 'import rich, yaml, psutil' 2>/dev/null ||
    err "Missing Python dependencies. Build the offline ZIP on a matching online server with make-offline-bundle.sh or install python3-rich python3-yaml python3-psutil."
  python3 -B -c 'import cryptography' 2>/dev/null || warn "Install python3-cryptography to enable encrypted CLI links and password recovery."
  for tool in openssl ss wg wg-quick iptables ipsec swanctl socat nginx; do
    command -v "$tool" >/dev/null || warn "Missing dependency: $tool. Related features may be unavailable."
  done
  if [[ "$check_only" == true ]]; then
    ok "Required CLI dependencies checked. Review optional feature warnings. No changes made."
    exit 0
  fi
  install -d -m 0700 "$KEROV_ETC" "$KEROV_ETC"/{brokennode,backhaul,paqet,dagger,gretap,udp,tls,meta,rakhsh,overal}
  mkdir -p /etc/brokennode /etc/DaggerConnect /opt/paqet-plus /root/backhaul-core
  install_ctunnel_core
  install_brokennode_core
  install_dagger_and_backhaul
  install_paqet_core
  install_local_udp2raw || warn "For Kerov-UDP, install udp2raw or include it in cores/udp2raw before running --offline."
  install_added_cores
  install_cli
  maybe_apply_network_tuning
  exit 0
fi
command -v apt-get >/dev/null 2>&1 || err "apt-get not found. Ubuntu/Debian is required."

case "$(uname -m)" in
  x86_64|amd64) ARCH="amd64" ;;
  *) err "Unsupported architecture: $(uname -m)" ;;
esac

echo -e "${C_M}"
cat <<'EOF'
  ╦╔═╔═╗╦═╗╔═╗╦  ╦  ╔╦╗╦ ╦╔╗╔╔╗╔╔═╗╦
  ╠╩╗║╣ ╠╦╝║ ║╚╗╔╝   ║ ║ ║║║║║║║║╣ ║
  ╩ ╩╚═╝╩╚═╚═╝ ╚╝    ╩ ╚═╝╝╚╝╝╚╝╚═╝╩═╝
      All-in-One Installer v6.6.1
EOF
echo -e "${C_N}"

info "Installing system dependencies..."
export DEBIAN_FRONTEND=noninteractive

run_dependency_step "Refreshing APT package lists from configured repositories" apt-get update ||
  err "APT could not refresh package lists. Review the repository errors above."

# Same runtime dependencies as the complete offline package; do not install
# iptables-persistent or save the server's firewall policy as a side effect.
base_packages=(python3 python3-rich python3-psutil python3-yaml python3-cryptography iproute2 openssl ca-certificates iputils-ping iptables libpcap-dev strongswan strongswan-swanctl wireguard-tools socat tar gzip curl wget jq unzip procps kmod systemd xz-utils strongswan-pki nginx certbot openssh-client tor tor-geoipdb)
info "APT can wait up to 300 seconds for another package operation to release the dpkg lock."
info "Requested packages: ${base_packages[*]}"
run_dependency_step "Downloading and installing system packages" \
  install_apt_packages -o DPkg::Lock::Timeout=300 --no-remove --no-install-recommends install -y "${base_packages[@]}" ||
  err "APT could not install required dependencies. Review the package errors above."
install_feature_dependencies false
info "Checking Python dependencies: rich, yaml, psutil, cryptography."
python3 -c 'import rich, yaml, psutil, cryptography' >/dev/null 2>&1 ||
  err "Required Python dependencies are unavailable after APT."
ok "Python dependencies are available."

mkdir -p "$KEROV_DIR" "$KEROV_ETC"/{brokennode,backhaul,paqet,dagger,gretap,udp,tls,meta} /etc/brokennode /etc/DaggerConnect /opt/paqet-plus /root/backhaul-core
ok "System packages & directories ready."

# 5) udp2raw (offline-first, then verified GitHub release)
if ! install_local_udp2raw; then
  info "Downloading udp2raw (FakeTCP engine) for $ARCH..."
  udp_download_dir=$(mktemp -d)
  if kerov_udp2raw_download "$ARCH" "$udp_download_dir/udp2raw" &&
     install_udp2raw_binary "$udp_download_dir/udp2raw"; then
    ok "udp2raw core installed ($ARCH)."
  else
    warn "Could not install udp2raw. Kerov-UDP requires the udp2raw core."
  fi
  rm -rf -- "$udp_download_dir"
fi

# 7) Install additional engines and the Kerov CLI
install_brokennode_core
install_dagger_and_backhaul
install_paqet_core
install_added_cores
install_ctunnel_core
install_cli
maybe_apply_network_tuning
echo ""
if [ -t 0 ]; then exec /usr/local/bin/kerov; fi
