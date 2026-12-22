# Shared by the offline release builder. A smaller source-free runtime can only
# be redistributed using an existing verified same-release source offer, or
# when the official release workflow simultaneously publishes that source.
kerov_source_archives=(
  cores/ctunnel/C-Tunnel-v2.1.0-source.tar.gz
  cores/direct/psiphon-source-amd64.tar.gz
  cores/rakhsh/rakhsh-source.tar.gz
  cores/rakhsh/shabdiz-source.tar.gz
)

kerov_validate_source_offer() {
  local project="$1" path notice_hash
  KEROV_SOURCE_VERSION=$(awk -F'"' '/^KEROV_VERSION = "/ {print $2}' "$project/kerov.py")
  [[ "$KEROV_SOURCE_VERSION" =~ ^v[0-9]+[.][0-9]+[.][0-9]+$ ]] ||
    { echo "Invalid runtime version for component source offer." >&2; return 1; }
  KEROV_SOURCE_COUNT=0
  KEROV_COPY_SOURCE_NOTICE=false
  for path in "${kerov_source_archives[@]}"; do
    if [[ -e "$project/$path" || -L "$project/$path" ]]; then
      [[ -s "$project/$path" && -f "$project/$path" && ! -L "$project/$path" ]] ||
        { echo "Invalid corresponding source: $path" >&2; return 1; }
      (( KEROV_SOURCE_COUNT += 1 ))
    fi
  done
  [[ "$KEROV_SOURCE_COUNT" -eq 0 || "$KEROV_SOURCE_COUNT" -eq ${#kerov_source_archives[@]} ]] ||
    { echo "Corresponding component source archives are incomplete." >&2; return 1; }

  if [[ -e "$project/COMPONENT-SOURCES.md" || -L "$project/COMPONENT-SOURCES.md" ]]; then
    [[ -s "$project/COMPONENT-SOURCES.md" && -f "$project/COMPONENT-SOURCES.md" && ! -L "$project/COMPONENT-SOURCES.md" ]] ||
      { echo "Invalid existing component source notice." >&2; return 1; }
    # The complete manifest is checked by the builder before invoking this
    # helper. Independently validate the notice's unique checksum entry.
    notice_hash=$(awk '$2=="./COMPONENT-SOURCES.md"{if(found++)exit 1; line=$0} END{if(found==1)print line;else exit 1}' "$project/SHA256SUMS") ||
      { echo "Component source notice is not in the release manifest." >&2; return 1; }
    (cd "$project" && printf '%s\n' "$notice_hash" | sha256sum --strict --status -c -) ||
      { echo "Component source notice checksum mismatch." >&2; return 1; }
    grep -Fxq "https://github.com/Mahansimon/kerov-tunnel-fresh/releases/download/$KEROV_SOURCE_VERSION/Kerov-Component-Sources.zip" "$project/COMPONENT-SOURCES.md" ||
      { echo "Component source notice does not reference this exact release." >&2; return 1; }
    KEROV_COPY_SOURCE_NOTICE=true
  fi
  [[ "$KEROV_SOURCE_COUNT" -ne 0 || "$KEROV_COPY_SOURCE_NOTICE" == true ]] ||
    { echo "Missing corresponding sources and verified same-release source offer." >&2; return 1; }
  if [[ -n "${KEROV_RELEASE_SOURCE_TAG:-}" ]]; then
    [[ "$KEROV_RELEASE_SOURCE_TAG" == "$KEROV_SOURCE_VERSION" ]] ||
      { echo "Source release tag must match the runtime version." >&2; return 1; }
  fi
}

kerov_stage_source_offer() {
  local stage="$1" path
  [[ -n "${KEROV_RELEASE_SOURCE_TAG:-}" ]] || return 0
  # The release workflow publishes the matching optional source ZIP alongside
  # all binary ZIPs. If this is already a runtime-only source tree, the source
  # notice was validated and copied by the builder.
  if [[ "$KEROV_SOURCE_COUNT" -gt 0 ]]; then
    for path in "${kerov_source_archives[@]}"; do
      [[ -s "$stage/$path" ]] || return 1
      rm -- "$stage/$path"
    done
  fi
  cat > "$stage/COMPONENT-SOURCES.md" <<EOF
Component Corresponding Source — optional for installation

The license notices are included in this binary archive. For C-Tunnel, Psiphon,
Rakhsh and Shabdiz, obtain the corresponding source without additional charge
from the same release:

https://github.com/Mahansimon/kerov-tunnel-fresh/releases/download/$KEROV_SOURCE_VERSION/Kerov-Component-Sources.zip

The source asset is not required on an offline target. Keep the release and its source asset available.
EOF
}
