#!/usr/bin/env python3
"""Build official runtime/component source ZIPs and compatible offline app updates."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

from kerov_update import RUNTIME, VERSION

SOURCES = {
    "cores/ctunnel/C-Tunnel-v2.1.0-source.tar.gz",
    "cores/direct/psiphon-source-amd64.tar.gz",
    "cores/rakhsh/rakhsh-source.tar.gz",
    "cores/rakhsh/shabdiz-source.tar.gz",
}
SOURCE_METADATA = {
    "cores/ctunnel/LICENSE", "cores/ctunnel/NOTICE",
    "cores/direct/Psiphon-LICENSE", "cores/direct/SOURCES.md",
    "cores/rakhsh/LICENSE", "cores/rakhsh/SOURCES.md",
}
REPO = "Mahansimon/kerov-tunnel-fresh"


def git(*args):
    return subprocess.check_output(["git", *args])


def tracked(rev):
    files = git("ls-tree", "-r", "--name-only", "-z", rev).decode().split("\0")
    return sorted(item for item in files if item)


def content(rev, name):
    return git("show", f"{rev}:{name}")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def release_version(rev):
    versions = re.findall(rb'^KEROV_VERSION = "(v[0-9]+\.[0-9]+\.[0-9]+)"$', content(rev, "kerov.py"), re.M)
    if len(versions) != 1 or VERSION.fullmatch(versions[0].decode()) is None:
        raise ValueError(f"Cannot determine Kerov version at {rev}.")
    return versions[0].decode()


def source_notice(tag):
    return (
        "Component Corresponding Source — optional for installation\n"
        "The binary distribution includes the associated license notices. For C-Tunnel, "
        "Psiphon, Rakhsh and Shabdiz, download the corresponding source without additional "
        "charge from the SAME release as this binary archive:\n"
        f"https://github.com/{REPO}/releases/download/{tag}/Kerov-Component-Sources.zip\n"
        "The source ZIP is not required on an offline target. Keep the release and its source asset available.\n"
    ).encode()


def write_zip(path, prefix, files):
    sums = []
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in files:
            archive.writestr(prefix + name, data)
            sums.append(f"{sha(data)}  ./{name}\n")
        archive.writestr(prefix + "SHA256SUMS", "".join(sums).encode())


def full_assets(output, rev, tag):
    names = tracked(rev)
    if missing := (SOURCES | SOURCE_METADATA) - set(names):
        raise ValueError(f"Source offer incomplete: {sorted(missing)}")
    if release_version(rev) != tag:
        raise ValueError("Source asset tag must match the Kerov version.")
    notice = source_notice(tag)
    # Exact same source archives and notices previously included in the runtime package.
    write_zip(output / "Kerov-Component-Sources.zip", "kerov-component-sources/",
              [(name, content(rev, name)) for name in sorted(SOURCES | SOURCE_METADATA)])
    write_zip(output / "Kerov-Online-amd64.zip", "kerov-tunnel/",
              [(name, content(rev, name)) for name in names
               if name not in SOURCES | {"SHA256SUMS"} and not name.startswith(".github/")]
              + [("COMPONENT-SOURCES.md", notice)])


def package_dependencies(rev):
    script = content(rev, "make-offline-bundle.sh").decode()
    match = re.search(r"^\s*packages=\(([^)]*)\)", script, re.M | re.S)
    if not match:
        raise ValueError("Cannot verify base offline dependencies.")
    return set(match[1].split())


def delta_asset(output, base, rev):
    base_version, target_version = release_version(base), release_version(rev)
    if tuple(map(int, target_version[1:].split("."))) <= tuple(map(int, base_version[1:].split("."))):
        print("No incremental update: target version not newer than base.")
        return
    old_names, new_names = tracked(base), tracked(rev)
    old_cores = {name: sha(content(base, name)) for name in old_names if name.startswith("cores/") and name not in SOURCES and not name.endswith("/SOURCES.md")}
    new_cores = {name: sha(content(rev, name)) for name in new_names if name.startswith("cores/") and name not in SOURCES and not name.endswith("/SOURCES.md")}
    if old_cores != new_cores or package_dependencies(base) != package_dependencies(rev):
        print("No incremental update: runtime cores or dependencies changed. Use the complete offline ZIP.")
        return
    # The installer manages these exact application module and web paths.
    old = {name: sha(content(base, name)) for name in old_names if RUNTIME.fullmatch(name)}
    new = {name: sha(content(rev, name)) for name in new_names if RUNTIME.fullmatch(name)}
    updates = [(name, content(rev, name)) for name in new if old.get(name) != new[name]]
    metadata = json.dumps(dict(schema=1, base=base_version, target=target_version, old=old, new=new),
                          sort_keys=True, indent=2).encode()
    bootstrap = content(rev, "kerov_update.py")
    path = output / f"Kerov-Offline-Update-{base_version}-to-{target_version}-amd64.zip"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in (("apply-update.py", bootstrap), ("manifest.json", metadata)):
            archive.writestr(f"kerov-update/{name}", data)
        archive.writestr("kerov-update/SHA256SUMS",
                         f"{sha(bootstrap)}  apply-update.py\n{sha(metadata)}  manifest.json\n")
        for name, data in updates:
            archive.writestr(f"kerov-update/payload/{name}", data)
    print(f"Built {path.name}: {path.stat().st_size:,} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--base", help="Previous trusted release tag for a small app-only update.")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    tag = release_version(args.revision)
    full_assets(args.output, args.revision, tag)
    if args.base:
        delta_asset(args.output, args.base, args.revision)


if __name__ == "__main__":
    main()
