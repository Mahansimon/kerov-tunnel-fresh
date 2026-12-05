# Shared by the regular installer and the offline bundle builder.
kerov_udp2raw_arch() {
  case "$(uname -m)" in
    x86_64|amd64) printf '%s\n' amd64 ;;
    aarch64|arm64) printf '%s\n' arm64 ;;
    *) return 1 ;;
  esac
}

kerov_udp2raw_matches_arch() {
  local header machine
  header=$(od -An -tx1 -N6 -- "$1" | tr -d '[:space:]') || return 1
  machine=$(od -An -tx1 -j18 -N2 -- "$1" | tr -d '[:space:]') || return 1
  [[ "$header" == 7f454c460201 ]] || return 1
  case "$2" in
    amd64) [[ "$machine" == 3e00 ]] ;;
    arm64) [[ "$machine" == b700 ]] ;;
    *) return 1 ;;
  esac
}

kerov_udp2raw_bundled() {
  local directory="$1" arch="$2" file="udp2raw-linux-$2"
  if [[ -f "$directory/$file" ]]; then
    [[ -f "$directory/udp2raw-SHA256SUMS" ]] || return 1
    (
      cd "$directory" || exit 1
      awk -v file="$file" '$2 == file { print }' udp2raw-SHA256SUMS | sha256sum --strict --status -c -
    ) || return 1
  elif [[ -f "$directory/udp2raw" ]]; then
    file=udp2raw
  else
    return 1
  fi
  kerov_udp2raw_matches_arch "$directory/$file" "$arch" || return 1
  printf '%s\n' "$directory/$file"
}

kerov_udp2raw_download() (
  local arch="$1" destination="$2" digest tmp member
  case "$arch" in
    amd64) digest=78ae0506693d628083bcb0c34d1d6cf22ccc5c2dfb4a569c73aaefe6538378e8 ;;
    arm64) digest=404398c46831e273a306759706da68bde6687fc878a6233a879871812f04e714 ;;
    *) return 1 ;;
  esac

  tmp=$(mktemp -d) || return 1
  trap 'rm -rf -- "$tmp"' EXIT
  curl -fsSL --retry 2 --connect-timeout 15 --max-time 90 -o "$tmp/release.tar.gz" \
    "https://github.com/wangyu-/udp2raw/releases/download/20261129.0/udp2raw_${arch}.tar.gz" || return 1
  printf '%s  %s\n' "$digest" "$tmp/release.tar.gz" | sha256sum --strict -c --status || return 1
  tar -tzf "$tmp/release.tar.gz" > "$tmp/members" || return 1
  member=$(awk -v wanted="udp2raw_${arch}" '$0 == wanted || $0 == "./" wanted { print }' "$tmp/members")
  [[ "$member" == "udp2raw_${arch}" || "$member" == "./udp2raw_${arch}" ]] || return 1
  tar -xOzf "$tmp/release.tar.gz" -- "$member" > "$tmp/udp2raw" || return 1
  kerov_udp2raw_matches_arch "$tmp/udp2raw" "$arch" || return 1
  install -m 0755 "$tmp/udp2raw" "$destination"
)
