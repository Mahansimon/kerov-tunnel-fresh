#!/usr/bin/env bash
# Shared helpers for the builder and the offline installer.

kerov_offline_apt() (
  local repo="$1" mode="$2" arch="$3" temp
  shift 3
  temp=$(mktemp -d)
  trap 'rm -rf -- "$temp"' EXIT
  mkdir -p "$temp"/{sources,lists/partial,archives/partial}
  ln -s "$repo" "$temp/repo"
  printf 'deb [trusted=yes] file:%s/repo ./\n' "$temp" > "$temp/sources.list"
  printf '#clear APT::Update::Post-Invoke;\n#clear APT::Update::Post-Invoke-Success;\n' > "$temp/local.conf"
  local -a options=(-c "$temp/local.conf" -o "Dir::Etc::sourcelist=$temp/sources.list"
    -o "Dir::Etc::sourceparts=$temp/sources" -o "Dir::State::lists=$temp/lists"
    -o "Dir::Cache::archives=$temp/archives" -o "APT::Architecture=$arch"
    -o "APT::Architectures=$arch" -o "APT::Sandbox::User=$(id -un)"
    -o Acquire::Languages=none -o APT::Update::Error-Mode=any
    -o Acquire::http::Proxy=http://127.0.0.1:9 -o Acquire::https::Proxy=http://127.0.0.1:9)
  if [[ "$mode" == build ]]; then
    touch "$temp/status"
    options+=(-o "Dir::State::status=$temp/status")
  fi
  printf '[Offline APT] Reading the package index from the local bundle.\n'
  apt-get "${options[@]}" update || exit 1
  printf '[Offline APT] Checking that all dependencies can be resolved locally.\n'
  apt-get "${options[@]}" --simulate --no-remove --no-install-recommends install "$@" >/dev/null || exit 1
  if [[ "$mode" == install ]]; then
    printf '[Offline APT] Installing from the local bundle: %s\n' "$*"
    printf '[Offline APT] APT can wait up to 120 seconds for the dpkg lock.\n'
    install_apt_packages "${options[@]}" -o DPkg::Lock::Timeout=120 --no-remove --no-install-recommends install -y "$@"
  elif [[ "$mode" == build ]]; then
    apt-get "${options[@]}" --download-only --no-remove --no-install-recommends install -y "$@" >/dev/null
  fi
)
