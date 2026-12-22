"""Transactional, network-independent Kerov application update.

This updater is distributed beside its payload in a version-specific ZIP.
Checksums detect corrupted files; use a trusted release and compare its outer
SHA-256 before extraction if available.
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import tempfile

VERSION = re.compile(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
RUNTIME = re.compile(r"(?:kerov(?:_[A-Za-z0-9_]+)?\.py|setup-kerov\.sh|web/[A-Za-z0-9_.-]+)\Z")
SERVICES = ("kerov-web.service", "kerov-watchdog.service", "kerov-balance-probe.service")
MAX_FILE = 32 * 1024 * 1024
MAX_TOTAL = 96 * 1024 * 1024


def digest(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_FILE:
        raise ValueError(f"Missing, invalid or oversized file: {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def version_at(path):
    digest(path)  # disallow symlinks and oversized files
    values = re.findall(r'^KEROV_VERSION = "(v[0-9]+\.[0-9]+\.[0-9]+)"$', path.read_text(), re.M)
    if len(values) != 1 or VERSION.fullmatch(values[0]) is None:
        raise ValueError("Cannot determine installed Kerov version.")
    return values[0]


def check_path(root, relative):
    if not RUNTIME.fullmatch(relative) or relative.rsplit("/", 1)[-1] in (".", ".."):
        raise ValueError(f"Unsafe runtime path: {relative}")
    path = root / relative
    if root.is_symlink() or path.is_symlink() or path.parent.is_symlink():
        raise ValueError(f"Symlink not supported in update path: {relative}")
    return path


def load_manifest(package):
    control = package / "SHA256SUMS"
    if control.is_symlink() or not control.is_file() or control.stat().st_size > 8192:
        raise ValueError("Missing or invalid update checksum file.")
    expected = {"apply-update.py", "manifest.json"}
    seen = set()
    for line in control.read_text(encoding="utf-8").splitlines():
        try:
            checksum, name = line.split("  ", 1)
        except ValueError as exc:
            raise ValueError("Invalid update checksum file.") from exc
        if name not in expected or name in seen or DIGEST.fullmatch(checksum) is None:
            raise ValueError("Invalid update checksum entry.")
        if digest(package / name) != checksum:
            raise ValueError(f"Update checksum mismatch for {name}.")
        seen.add(name)
    if seen != expected:
        raise ValueError("Incomplete update checksum file.")
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or set(manifest) != {"schema", "base", "target", "old", "new"} or manifest["schema"] != 1:
        raise ValueError("Unsupported update manifest.")
    base, target = manifest["base"], manifest["target"]
    for value in (base, target):
        if not isinstance(value, str) or not VERSION.fullmatch(value):
            raise ValueError("Invalid update version.")
    if tuple(map(int, target[1:].split("."))) <= tuple(map(int, base[1:].split("."))):
        raise ValueError("Update target must be newer than its base.")
    for files in (manifest["old"], manifest["new"]):
        if not isinstance(files, dict) or "kerov.py" not in files or "setup-kerov.sh" not in files or len(files) > 500:
            raise ValueError("Invalid runtime file list.")
        for name, checksum in files.items():
            if not isinstance(name, str) or not isinstance(checksum, str) or not DIGEST.fullmatch(checksum):
                raise ValueError("Invalid runtime checksum.")
            check_path(package / "payload", name)
    return manifest


def preflight(package, installation):
    manifest = load_manifest(package)
    old, new = manifest["old"], manifest["new"]
    if version_at(installation / "kerov.py") != manifest["base"]:
        raise ValueError(f"This update requires installed {manifest['base']}; use the full offline ZIP instead.")
    changes = {name for name in set(old) | set(new) if old.get(name) != new.get(name)}
    for name in sorted(set(old) | set(new)):
        destination = check_path(installation, name)
        if name in old:
            if digest(destination) != old[name]:
                raise ValueError(f"Installed file differs from {manifest['base']}: {name}. Use full offline ZIP.")
        elif destination.exists() or destination.is_symlink():
            raise ValueError(f"New release path already exists: {name}. Use full offline ZIP.")
    payload = package / "payload"
    total = 0
    expected = sorted(name for name in changes if name in new)
    observed = sorted(path.relative_to(payload).as_posix() for path in payload.rglob("*") if path.is_file() or path.is_symlink())
    if observed != expected:
        raise ValueError("Update payload files do not match the manifest.")
    staged = {}
    for name in expected:
        path = check_path(payload, name)
        if digest(path) != new[name]:
            raise ValueError(f"Payload checksum mismatch: {name}")
        data = path.read_bytes()
        total += len(data)
        if len(data) > MAX_FILE or total > MAX_TOTAL or hashlib.sha256(data).hexdigest() != new[name]:
            raise ValueError("Update payload changed or exceeds size limits.")
        if name.endswith(".py"):
            compile(data, name, "exec")
        staged[name] = data
    if "kerov.py" not in staged:
        raise ValueError("Missing versioned Kerov CLI update.")
    updated_versions = re.findall(rb'^KEROV_VERSION = "(v[0-9]+\.[0-9]+\.[0-9]+)"$', staged["kerov.py"], re.M)
    if updated_versions != [manifest["target"].encode()]:
        raise ValueError("Payload version differs from target.")
    return manifest, changes, staged


def atomic_write(path, data, mode):
    path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    fd, filename = tempfile.mkstemp(prefix=".kerov-update-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fchmod(stream.fileno(), mode)
            os.fsync(stream.fileno())
        os.replace(filename, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(filename)


def systemctl(*args, check=True):
    return subprocess.run(["systemctl", *args], check=check, timeout=30,
                          stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def apply(package, installation, service=systemctl, backup_parent=None):
    manifest, changes, staged = preflight(package, installation)
    backup = Path(tempfile.mkdtemp(prefix="kerov-rollback-", dir=backup_parent))
    modes = {}
    active = []
    touched = []
    keep_backup = False
    try:
        for unit in SERVICES:
            if service("is-active", "--quiet", unit, check=False).returncode == 0:
                active.append(unit)
        for name in changes:
            path = check_path(installation, name)
            if path.exists():
                modes[name] = stat.S_IMODE(path.stat().st_mode)
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, saved)
                if digest(saved) != manifest["old"][name]:
                    raise ValueError(f"Installed file changed during backup: {name}")
        try:
            for unit in active:
                service("stop", unit)
            for name in sorted(changes):
                touched.append(name)
                path = check_path(installation, name)
                if name in staged:
                    atomic_write(path, staged[name], 0o755 if name == "kerov.py" else 0o644)
                else:
                    path.unlink()
            for name, checksum in manifest["new"].items():
                if digest(check_path(installation, name)) != checksum:
                    raise RuntimeError(f"Installed checksum mismatch: {name}")
            for unit in active:
                service("start", unit)
                service("is-active", "--quiet", unit)
        except BaseException:
            failed = []
            for unit in active:
                with contextlib.suppress(Exception):
                    service("stop", unit)
            for name in reversed(touched):
                try:
                    path = check_path(installation, name)
                    if name in modes:
                        atomic_write(path, (backup / name).read_bytes(), modes[name])
                    else:
                        path.unlink(missing_ok=True)
                except Exception as exc:
                    failed.append(f"{name}: {exc}")
            for unit in active:
                try:
                    service("start", unit)
                    service("is-active", "--quiet", unit)
                except Exception as exc:
                    failed.append(f"{unit}: {exc}")
            if failed:
                keep_backup = True
                with contextlib.suppress(OSError):
                    (backup / "RESTORE-FAILED.txt").write_text("\n".join(failed))
                raise RuntimeError(f"Update rollback incomplete. Private backup retained at {backup}.")
            raise
    finally:
        if not keep_backup:
            shutil.rmtree(backup)
    return manifest["target"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the update and installed base files without modifying the server.")
    args = parser.parse_args()
    package = Path(__file__).resolve().parent
    installation = Path("/opt/kerov")
    # Shared with setup-kerov.sh. Full and incremental updates cannot overlap.
    if os.getuid() != 0:
        parser.exit(1, "Run this update with sudo.\n")
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        with open("/run/lock/kerov-update.lock", "a", encoding="utf-8") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            manifest, changes, _ = preflight(package, installation)
            if args.check:
                print(f"Verified {manifest['base']} → {manifest['target']}; {len(changes)} changed runtime files.")
                return
            target = apply(package, installation)
            print(f"Kerov upgraded to {target}. Existing tunnel services and configurations preserved.")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        parser.exit(1, f"Update stopped: {exc}\n")


if __name__ == "__main__":
    main()
