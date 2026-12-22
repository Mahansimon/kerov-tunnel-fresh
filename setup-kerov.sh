#!/usr/bin/env bash
set -euo pipefail

REPO='Mahansimon/kerov-tunnel-fresh'
BRANCH='main'
MODE="install"
mode_set=false
bundle_args=()
installer_args=()
local_project=""
choose_mode() {
  [[ "$mode_set" == false || "$MODE" == "$1" ]] || { echo "Conflicting install modes." >&2; exit 2; }
  MODE="$1"; mode_set=true
}

while (( $# )); do
  case "$1" in
    --offline|--bundle|offline|bundle) choose_mode bundle ;;
    --update) choose_mode update ;;
    --local-update)
      choose_mode local-update
      (( $# >= 2 )) && [[ "$2" != -* ]] || { echo "Missing local project directory." >&2; exit 2; }
      local_project="$2"; shift ;;
    --target-os|--target-arch)
      (( $# >= 2 )) && [[ "$2" != -* ]] || { echo "Missing value for $1." >&2; exit 2; }
      bundle_args+=("$1" "$2")
      shift ;;
    --apply-network-tuning) installer_args+=("$1") ;;
    --help|-h)
      echo "Usage: sudo bash setup-kerov.sh [--offline [--target-os 24.04 --target-arch amd64] | --update | --local-update DIRECTORY | --apply-network-tuning]"
      exit 0 ;;
    *) echo "Unknown setup argument: $1" >&2; exit 2 ;;
  esac
  shift
done
if [[ "$MODE" != bundle && ${#bundle_args[@]} -gt 0 ]]; then
  echo "Use --offline with --target-os or --target-arch." >&2
  exit 2
fi
if [[ "$MODE" != install && ${#installer_args[@]} -gt 0 ]]; then
  echo "Network tuning is opt-in during installation only. Extract the full ZIP to tune an offline host." >&2
  exit 2
fi

verify_project() {
  local project="$1"
  [[ -f "$project/SHA256SUMS" && ! -L "$project/SHA256SUMS" ]] || {
    echo "Missing release checksum manifest. Extract a complete trusted Kerov archive." >&2; return 1;
  }
  (cd "$project" && sha256sum --check --strict --quiet SHA256SUMS) || return 1
  # The manifest must cover every executable top-level installer and Python module.
  local path
  for path in "$project"/*.sh "$project"/kerov*.py; do
    [[ -f "$path" && ! -L "$path" ]] || return 1
    awk -v file="./${path##*/}" '$2==file{found=1} END{exit !found}' "$project/SHA256SUMS" || {
      echo "Unlisted runtime file: ${path##*/}" >&2; return 1;
    }
  done
}

update_project() (
  local project="$1" local_only="$2" commit_file=/opt/kerov/.github-archive-sha256
  local archive_hash item unit
  verify_project "$project"
  archive_hash=$(sha256sum "$project/SHA256SUMS")
  archive_hash=${archive_hash%% *}
  bash -n "$project/kerov-install.sh"
  bash -n "$project/setup-kerov.sh"
  bash -n "$project/udp2raw-bundle.sh"
  PYTHONPYCACHEPREFIX="$workdir/pycache" python3 -m py_compile "$project"/kerov*.py
  test -s "$project/kerov_health.py"

  python3 - "$project/kerov.py" /opt/kerov/kerov.py <<'PYVER'
from pathlib import Path
import re,sys
def version(path):
    match=re.search(r'^KEROV_VERSION = "v([0-9]+\.[0-9]+\.[0-9]+)"', Path(path).read_text(),re.M)
    if not match:
        sys.exit("Could not read release version. Update stopped.")
    return tuple(map(int,match.group(1).split(".")))
new,old=map(version,sys.argv[1:])
print("Installed v%s → Candidate v%s" % tuple(".".join(map(str,v)) for v in (old,new)))
if new<old:
    sys.exit("Older release refused. Use the matching local recovery package if you intend to roll back.")
PYVER
  if [[ -f "$commit_file" && "$(cat "$commit_file")" == "$archive_hash" ]]; then
    if [[ "$local_only" == false ]] && { ! command -v nginx >/dev/null 2>&1 || ! command -v swanctl >/dev/null 2>&1; }; then
      bash "$project/kerov-install.sh" --repair-dependencies
    fi
    echo "Kerov is already up to date."
    return
  fi
  if [[ -t 0 ]]; then
    read -r -p "Apply this release and restart active management services? [y/N] " confirm
    [[ "$confirm" =~ ^[Yy]$ ]] || { echo "Cancelled before installation."; return 0; }
  fi
  local -a paths=(
    opt/kerov/{setup-kerov.sh,web,direct-assets,.github-archive-sha256}
    usr/local/bin/{kerov,brokennode,DaggerLauncher,backhaul_premium,udp2raw,ctunnel,ctunnel-engine}
    usr/local/lib/{DaggerConnect-offline-v4.3.1,ctunnel/ctunnel-kernel,kerov/cores/ICMPTunnel,kerov/cores/rakhsh,kerov/cores/overal-frps,kerov/cores/overal-frpc}
    opt/paqet-plus/paqet-plus root/backhaul-core/backhaul_premium
    etc/systemd/system/{ctunnel@.service,ctunnel-engine@.service,ctunnel-agent.service}
  )
  # Include new modules so rollback also removes files added by a release.
  for item in "$project"/kerov*.py; do
    paths+=("opt/kerov/${item##*/}")
  done
  local -a active_services=()
  for unit in kerov-web.service kerov-watchdog.service kerov-balance-probe.service; do
    if systemctl is-active --quiet "$unit"; then
      active_services+=("$unit")
    fi
  done

  mkdir "$workdir/previous"
  for item in "${paths[@]}"; do
    if [[ -e "/$item" || -L "/$item" ]]; then
      (cd / && cp -a --parents -- "$item" "$workdir/previous")
    fi
  done

  rollback() {
    local status=$? failed=0 item unit
    trap - EXIT
    echo "Update failed. Restoring previous Kerov files..." >&2
    for item in "${paths[@]}"; do
      if [[ -e "$workdir/previous/$item" || -L "$workdir/previous/$item" ]]; then
        if [[ -d "$workdir/previous/$item" && ! -L "$workdir/previous/$item" ]]; then
          rm -rf -- "/$item" || failed=1
        fi
        cp -a --remove-destination -- "$workdir/previous/$item" "/$item" || failed=1
      else
        rm -rf -- "/$item" || failed=1
      fi
    done
    systemctl daemon-reload || failed=1
    for unit in "${active_services[@]}"; do
      systemctl restart "$unit" || failed=1
    done
    if ((failed)); then
      touch "$workdir/keep-backup"
      echo "Restore was incomplete. Backup files are at $workdir/previous." >&2
    else
      rm -rf -- "$workdir"
      echo "Previous Kerov files restored." >&2
    fi
    exit "$status"
  }

  trap rollback EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  if [[ "$local_only" == false ]]; then
    bash "$project/kerov-install.sh" --repair-dependencies
  fi
  # Only management processes are restarted. Existing tunnel services and configurations stay enabled.
  for unit in "${active_services[@]}"; do systemctl stop "$unit"; done
  bash "$project/kerov-install.sh" --upgrade --offline
  for unit in "${active_services[@]}"; do
    systemctl restart "$unit"
    systemctl is-active --quiet "$unit"
  done

  local marker
  marker=$(mktemp /opt/kerov/.github-archive.XXXXXX)
  printf '%s\n' "$archive_hash" > "$marker"
  mv -fT -- "$marker" "$commit_file"
  trap 'rm -rf -- "$workdir"' EXIT
  echo "Kerov update complete."
)

main() {
  if [[ "$MODE" != bundle ]]; then
    [[ "$(uname -m)" == x86_64 && "$(dpkg --print-architecture)" == amd64 ]] || { echo "Kerov requires Linux AMD64." >&2; exit 2; }
  fi
  if [[ "$MODE" == update || "$MODE" == local-update ]]; then
    if [[ "$(id -u)" != 0 || ! -f /opt/kerov/kerov.py ]]; then
      echo "Run the update as root on a server with Kerov installed." >&2
      exit 1
    fi
    exec 9>/run/lock/kerov-update.lock
    flock -n 9 || { echo "A Kerov update is already running." >&2; exit 1; }
    echo "Checking Kerov update..."
  fi
  workdir="$(mktemp -d)"
  trap 'if [[ ! -e "$workdir/keep-backup" ]]; then rm -rf -- "$workdir"; fi' EXIT
  out_dir="$(pwd -P)"
  if [[ "$MODE" == local-update ]]; then
    [[ -d "$local_project" ]] || { echo "Local update directory not found." >&2; exit 1; }
    local_project="$(cd "$local_project" && pwd -P)"
    update_project "$local_project" true
    return
  fi

  echo "Downloading Kerov from $REPO ($BRANCH)..."
  curl -q --fail --show-error --location --progress-bar --proto '=https' --proto-redir '=https' --retry 2 --connect-timeout 15 --max-time 180 \
    "https://github.com/$REPO/archive/refs/heads/$BRANCH.tar.gz" \
    -o "$workdir/kerov.tar.gz"

  echo "Extracting the Kerov archive..."
  mkdir "$workdir/project"
  tar -xzf "$workdir/kerov.tar.gz" -C "$workdir/project" --strip-components=1

  if [[ ! -f "$workdir/project/kerov-install.sh" ||
        ! -f "$workdir/project/kerov.py" ||
        ! -d "$workdir/project/cores" ]]; then
    printf 'The GitHub archive is missing Kerov project files.\n' >&2
    exit 1
  fi

  verify_project "$workdir/project"
  if [[ "$MODE" == "bundle" ]]; then
    KEROV_OUT_DIR="$out_dir" bash "$workdir/project/make-offline-bundle.sh" "${bundle_args[@]}"
  elif [[ "$MODE" == update ]]; then
    update_project "$workdir/project" false
  else
    if ( : </dev/tty ) 2>/dev/null; then
      bash "$workdir/project/kerov-install.sh" "${installer_args[@]}" </dev/tty
    else
      bash "$workdir/project/kerov-install.sh" "${installer_args[@]}"
    fi
  fi
}

main
