"""Install a local Kerov release on a host authenticated by OpenSSH."""
import hashlib
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import zipfile


BOOTSTRAP = """set -euo pipefail
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cat > "$stage/kerov.zip"
printf '%s  %s\\n' "$1" "$stage/kerov.zip" | sha256sum --check --status
python3 - "$stage" <<'PYZIP'
from pathlib import Path, PurePosixPath
import stat, sys, zipfile
base = Path(sys.argv[1])
with zipfile.ZipFile(base / "kerov.zip") as bundle:
    seen = set()
    total = 0
    for member in bundle.infolist():
        path = PurePosixPath(member.filename)
        total += member.file_size
        kind = stat.S_IFMT(member.external_attr >> 16)
        if (not path.parts or path.parts[0] != "kerov-tunnel" or ".." in path.parts
                or "\\\\" in member.filename or kind not in (0, stat.S_IFREG, stat.S_IFDIR)
                or path in seen or len(seen) >= 30000 or total > 4 * (1024 ** 3)):
            raise ValueError("Invalid Kerov archive member")
        seen.add(path)
    bundle.extractall(base)
PYZIP
cd "$stage/kerov-tunnel"
sha256sum --check --strict --quiet SHA256SUMS
bash kerov-install.sh --offline
"""


def ssh_command(target):
    host, port = target
    ssh = shutil.which("ssh")
    if ssh is None:
        raise FileNotFoundError("Install openssh-client for Overal-Tun SSH pairing.")
    return [ssh, "-T", "-p", str(port), "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "ConnectTimeout=12", "-o", "ClearAllForwardings=yes", "-o", "ForwardAgent=no", f"root@{host}"]


def release_source(value):
    path = Path(value)
    if not path.is_absolute() or path.suffix != ".zip" or path.is_symlink() or not path.is_file():
        raise ValueError("Enter an absolute path to the Kerov release ZIP on Iran.")
    info = path.stat()
    if info.st_uid != 0 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise ValueError("The SSH installation ZIP must be owned by root and writable only by root.")
    if not 1024 < info.st_size <= 2 * (1024 ** 3):
        raise ValueError("The SSH installation ZIP must be under 2 GiB.")
    try:
        with zipfile.ZipFile(path) as archive:
            for name in ("kerov-install.sh", "SHA256SUMS", "kerov_overal.py", "kerov_overal_ops.py"):
                archive.getinfo(f"kerov-tunnel/{name}")
    except (zipfile.BadZipFile, KeyError) as error:
        raise ValueError("Select the complete compatible Kerov installation ZIP.") from error
    return path


def ensure_release(target, path):
    with path.open("rb") as stream:
        checksum = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
        stream.seek(0)
        remote = "bash -c " + shlex.quote(BOOTSTRAP) + " kerov " + checksum.hexdigest()
        result = subprocess.run([*ssh_command(target), remote], stdin=stream, capture_output=True,
                                text=True, timeout=600)
    if result.returncode:
        lines = (result.stdout + "\n" + result.stderr).strip().splitlines()
        raise RuntimeError("Foreign installation failed: " + "\n".join(lines[-5:])[:650])


def probe(target):
    result = subprocess.run([*ssh_command(target), "id -u"], capture_output=True, text=True, timeout=15)
    if result.returncode or result.stdout.strip() != "0":
        raise RuntimeError("SSH check failed. Verify the Foreign host key and root key authorization.")
    return "Foreign root SSH authentication succeeded."
