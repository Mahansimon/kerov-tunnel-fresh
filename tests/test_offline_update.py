"""Offline update transaction and fail-closed installer argument tests."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import pytest

import kerov_update

ROOT = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def update(tmp_path):
    installation = tmp_path / "installed"
    package = tmp_path / "update"
    installation.mkdir()
    package.mkdir()
    old = {"kerov.py": b'KEROV_VERSION = "v6.1.0"\n',
           "setup-kerov.sh": b"#!/bin/bash\n",
           "web/app.js": b"const mode = 'old';\n",
           "web/remove.js": b"const retired = true;\n"}
    new = {"kerov.py": b'KEROV_VERSION = "v6.2.0"\n',
           "setup-kerov.sh": old["setup-kerov.sh"],
           "web/app.js": b"const mode = 'new';\n",
           "kerov_doctor.py": b"def check(): return True\n"}
    for name, data in old.items():
        path = installation / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o755 if name == "kerov.py" else 0o644)
    for name, data in new.items():
        if old.get(name) != data:
            path = package / "payload" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    manifest = dict(schema=1, base="v6.1.0", target="v6.2.0",
                    old={name: sha(data) for name, data in old.items()},
                    new={name: sha(data) for name, data in new.items()})
    bootstrap = package / "apply-update.py"
    shutil.copyfile(ROOT / "kerov_update.py", bootstrap)
    meta = package / "manifest.json"
    meta.write_text(json.dumps(manifest), encoding="utf-8")
    (package / "SHA256SUMS").write_text(
        f"{sha(bootstrap.read_bytes())}  apply-update.py\n"
        f"{sha(meta.read_bytes())}  manifest.json\n", encoding="utf-8")
    return package, installation, old, new


class Systemd:
    def __init__(self, fail=False):
        self.active = {"kerov-web.service"}
        self.calls = []
        self.fail = fail

    def __call__(self, *args, check=True):
        self.calls.append(args)
        command, unit = args[0], args[-1]
        if command == "is-active":
            status = int(unit not in self.active)
        elif command == "stop":
            self.active.discard(unit)
            status = 0
        elif command == "start" and self.fail:
            self.fail = False
            raise RuntimeError("simulated start failure")
        elif command == "start":
            self.active.add(unit)
            status = 0
        else:
            raise AssertionError(args)
        if check and status:
            raise RuntimeError("inactive")
        return subprocess.CompletedProcess(args, status)


def test_update_apply_and_preserve_inactive_service(update, tmp_path):
    package, installation, _, new = update
    service = Systemd()
    assert kerov_update.apply(package, installation, service, backup_parent=tmp_path) == "v6.2.0"
    assert not (installation / "web/remove.js").exists()
    for name, data in new.items():
        assert (installation / name).read_bytes() == data
    assert service.active == {"kerov-web.service"}
    assert ("start", "kerov-watchdog.service") not in service.calls
    assert not list(tmp_path.glob("kerov-rollback-*"))


def test_update_rolls_back_after_service_failure(update, tmp_path):
    package, installation, old, _ = update
    service = Systemd(fail=True)
    with pytest.raises(RuntimeError, match="simulated start failure"):
        kerov_update.apply(package, installation, service, backup_parent=tmp_path)
    for name, data in old.items():
        assert (installation / name).read_bytes() == data
    assert not (installation / "kerov_doctor.py").exists()
    assert (installation / "kerov.py").stat().st_mode & 0o777 == 0o755
    assert service.active == {"kerov-web.service"}


def test_update_rejects_modified_base_even_if_unchanged_in_update(update):
    package, installation, _, _ = update
    (installation / "setup-kerov.sh").write_bytes(b"modified")
    with pytest.raises(ValueError, match="Installed file differs"):
        kerov_update.preflight(package, installation)


def test_update_rejects_payload_corruption_before_modification(update):
    package, installation, old, _ = update
    (package / "payload/web/app.js").write_bytes(b"tampered")
    service = Systemd()
    with pytest.raises(ValueError, match="Payload checksum mismatch"):
        kerov_update.apply(package, installation, service)
    assert service.calls == []
    assert (installation / "kerov.py").read_bytes() == old["kerov.py"]


def test_update_rejects_symlink_before_modification(update, tmp_path):
    package, installation, _, _ = update
    target = tmp_path / "outside"
    target.write_bytes(b"untouched")
    (installation / "kerov_doctor.py").symlink_to(target)
    with pytest.raises(ValueError, match="Symlink"):
        kerov_update.preflight(package, installation)
    assert target.read_bytes() == b"untouched"


def test_setup_unknown_flag_rejected_before_download():
    completed = subprocess.run(["bash", str(ROOT / "setup-kerov.sh"), "--offlien"],
                               capture_output=True, text=True, timeout=5)
    assert completed.returncode == 2
    assert "Unknown setup argument" in completed.stderr
    assert "Downloading" not in completed.stdout


@pytest.mark.parametrize("flags", [("--offline", "--update"), ("--target-os", "--offline"), ("--target-arch", "amd64")])
def test_setup_conflicting_or_missing_options_are_rejected(flags):
    completed = subprocess.run(["bash", str(ROOT / "setup-kerov.sh"), *flags],
                               capture_output=True, text=True, timeout=5)
    assert completed.returncode == 2
    assert "Downloading" not in completed.stdout


def test_runtime_only_source_offer_validated_and_preserved(tmp_path):
    project = tmp_path / "source"
    project.mkdir()
    (project / "kerov.py").write_text('KEROV_VERSION = "v6.2.0"\n')
    notice = project / "COMPONENT-SOURCES.md"
    notice.write_text("https://github.com/Mahansimon/kerov-tunnel-fresh/releases/download/v6.2.0/Kerov-Component-Sources.zip\n")
    (project / "SHA256SUMS").write_text(f"{sha(notice.read_bytes())}  ./COMPONENT-SOURCES.md\n")
    helper = ROOT / "offline-source-offer.sh"
    def validate():
        return subprocess.run(
            ["bash", "-ec", 'source "$1"; kerov_validate_source_offer "$2"; echo "$KEROV_COPY_SOURCE_NOTICE"', "bash", str(helper), str(project)],
            capture_output=True, text=True, timeout=5)
    completed = validate()
    assert completed.returncode == 0
    assert completed.stdout.strip() == "true"
    notice.write_text(notice.read_text().replace("v6.2.0", "v6.1.0"))
    assert validate().returncode != 0  # changed bytes cannot bypass checks
    (project / "SHA256SUMS").write_text(f"{sha(notice.read_bytes())}  ./COMPONENT-SOURCES.md\n")
    assert validate().returncode != 0  # valid checksum but wrong version
