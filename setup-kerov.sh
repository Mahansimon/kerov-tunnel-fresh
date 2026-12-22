#!/usr/bin/env bash
set -euo pipefail

REPO='Mahansimon/kerov-tunnel-fresh'
BRANCH='main'
MODE="install"
bundle_args=()

while (( $# )); do
  case "$1" in
    --offline|--bundle|offline|bundle) MODE="bundle" ;;
    --update) MODE="update" ;;
    --target-os|--target-arch)
      (( $# >= 2 )) || { echo "Missing value for $1." >&2; exit 2; }
      bundle_args+=("$1" "$2")
      shift
      ;;
  esac
  shift
done
if [[ "$MODE" != bundle && ${#bundle_args[@]} -gt 0 ]]; then
  echo "Use --offline with --target-os or --target-arch." >&2
  exit 2
fi

update_project() (
  local project="$workdir/project" commit_file=/opt/kerov/.github-archive-sha256
  local archive_hash item unit
  archive_hash=$(sha256sum "$workdir/kerov.tar.gz")
  archive_hash=${archive_hash%% *}
  bash -n "$project/kerov-install.sh"
  bash -n "$project/setup-kerov.sh"
  bash -n "$project/udp2raw-bundle.sh"
  python3 -m py_compile "$project"/kerov*.py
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
  if [[ -f "$project/SHA256SUMS" ]]; then
    echo "Verifying update file checksums..."
    (cd "$project" && sha256sum --check --strict --quiet SHA256SUMS)
  fi
  if [[ -f "$commit_file" && "$(cat "$commit_file")" == "$archive_hash" ]]; then
    if ! command -v nginx >/dev/null 2>&1 || ! command -v swanctl >/dev/null 2>&1; then
      bash "$project/kerov-install.sh" --repair-dependencies
    fi
    echo "Kerov is already up to date."
    return
  fi
  if [[ -t 0 ]]; then
    read -r -p "Apply this release and restart active management services? [y/N] " confirm
    [[ "$confirm" =~ ^[Yy]$ ]] || { echo "Cancelled before installation."; return 0; }
  fi
  bash "$project/kerov-install.sh" --repair-dependencies
  local -a paths=(
    opt/kerov/{kerov.py,kerov_health.py,kerov_web.py,kerov_web_worker.py,kerov_web_form.py,kerov_balance.py,kerov_balance_auto.py,kerov_balance_gre.py,kerov_tailscale.py,kerov_rakhsh.py,kerov_overal.py,kerov_overal_shield.py,kerov_overal_ops.py,kerov_overal_gateway.py,kerov_overal_ssh.py,kerov_overal_smart.py,kerov_direct.py,setup-kerov.sh,web,direct-assets}
    usr/local/bin/{kerov,brokennode,DaggerLauncher,backhaul_premium,udp2raw,ctunnel,ctunnel-engine}
    usr/local/lib/{DaggerConnect-offline-v4.3.1,ctunnel/ctunnel-kernel,kerov/cores/ICMPTunnel,kerov/cores/rakhsh,kerov/cores/overal-frps,kerov/cores/overal-frpc}
    opt/paqet-plus/paqet-plus root/backhaul-core/backhaul_premium
    etc/systemd/system/{ctunnel@.service,ctunnel-engine@.service,ctunnel-agent.service}
  )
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
  if [[ "$MODE" == update ]]; then
    if [[ "$(id -u)" != 0 || ! -f /opt/kerov/kerov.py ]]; then
      echo "Run the update as root on a server with Kerov installed." >&2
      exit 1
    fi
    exec 9>/run/lock/kerov-update.lock
    flock -n 9 || { echo "A Kerov update is already running." >&2; exit 1; }
    echo "Checking $REPO ($BRANCH)..."
  fi
  workdir="$(mktemp -d)"
  trap 'if [[ ! -e "$workdir/keep-backup" ]]; then rm -rf -- "$workdir"; fi' EXIT
  out_dir="$(pwd -P)"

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

  if [[ "$MODE" == "bundle" ]]; then
    KEROV_OUT_DIR="$out_dir" bash "$workdir/project/make-offline-bundle.sh" "${bundle_args[@]}"
  elif [[ "$MODE" == update ]]; then
    update_project
  else
    bash "$workdir/project/kerov-install.sh" </dev/tty
  fi
}

main
