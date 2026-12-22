"""Portable encrypted backup and real archive restore regression tests."""
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tarfile

import pytest

import kerov as k
import kerov_backup as kb
import kerov_direct as d


PASS = "correct horse backup phrase"


def member(archive, name, content, mode=0o600):
    info = tarfile.TarInfo(name)
    info.size = len(content)
    info.mode = mode
    archive.addfile(info, io.BytesIO(content))


def test_encrypted_archive_auth_and_legacy(tmp_path):
    path = tmp_path / ("export" + kb.SUFFIX)
    with k.backup_output(path, passphrase=PASS) as archive:
        member(archive, "etc/kerov/meta/a.json", b'{"name":"a","secret":"hide this"}')
        assert not path.exists()
    assert path.stat().st_mode & 0o777 == 0o600
    assert kb.encrypted(path) and not tarfile.is_tarfile(path)
    assert b"hide this" not in path.read_bytes()
    target = tmp_path / "restored"
    target.mkdir()
    with pytest.raises(ValueError, match="Incorrect backup passphrase"), kb.open_archive(path, passphrase="wrong password 123") as archive:
        k.restore_backup_files(archive, root=target)
    assert not list(target.iterdir())
    broken = tmp_path / ("broken" + kb.SUFFIX)
    data = bytearray(path.read_bytes())
    data[-20] ^= 0x40
    broken.write_bytes(data)
    with pytest.raises(ValueError, match="damaged"), kb.open_archive(broken, passphrase=PASS):
        pytest.fail("plaintext was exposed before authenticating all ciphertext")
    with kb.open_archive(path, passphrase=PASS) as archive:
        assert k.restore_backup_files(archive, root=target) == {"a"}
    assert json.loads((target/"etc/kerov/meta/a.json").read_text())["secret"] == "hide this"
    old = tmp_path / "legacy.tar.gz"
    with k.backup_output(old) as archive:
        member(archive, "etc/kerov/meta/old.json", b'{"name":"old"}')
    with kb.open_archive(old) as archive:
        assert k.restore_backup_files(archive, root=target) == {"old"}


@pytest.fixture
def direct_source(tmp_path, monkeypatch):
    source = tmp_path / "origin"
    profiles = source / "etc/kerov-direct"
    units = source / "etc/systemd/system"
    profiles.mkdir(parents=True)
    units.mkdir(parents=True)
    monkeypatch.setattr(d, "ROOT", profiles)
    monkeypatch.setattr(d, "LOCK_FILE", tmp_path/"direct.lock")
    monkeypatch.setattr(k, "SYSTEMD_DIR", units)
    monkeypatch.setattr(d, "executable", lambda engine: "/usr/bin/tor" if engine == "tor" else f"/var/lib/kerov-direct/{engine}")
    (profiles/"profiles.json").write_text('["ptorp"]')
    for engine,country in [("opera","EU"),("tor","NL")]:
        entry = d.specs(engine,country)
        rec, conf, unit = d.paths(entry["key"])
        rec.write_text(json.dumps(entry))
        conf.write_text(d.configuration(entry))
        unit.write_text(d.unit_content(entry, Path("/etc/kerov-direct")/conf.name))
    def state(command, **_):
        unit = command[-1]
        running = "opera-eu" in unit
        if command[1] == "is-active":
            return SimpleNamespace(stdout="active" if running else "inactive")
        if command[1] == "is-enabled":
            return SimpleNamespace(stdout="enabled" if running else "disabled")
        raise AssertionError(command)
    monkeypatch.setattr(k, "run_cmd", state)
    return source


def test_direct_full_encrypted_restore_to_fresh_server(tmp_path, monkeypatch, direct_source):
    path = tmp_path / ("kerov"+kb.SUFFIX)
    with k.backup_output(path,passphrase=PASS) as archive:
        member(archive,"etc/kerov/watchdog.json",b"{}")
        k.backup_direct_configs(archive)
    with kb.open_archive(path,passphrase=PASS) as archive:
        names = archive.getnames()
        assert "etc/kerov-direct/profiles.json" in names
        assert "etc/systemd/system/kerovdirect-tor-nl.service" in names
        assert "kerov-backup/direct-state.json" in names
    new = tmp_path / "new"
    new.mkdir()
    calls, prepared = [], []
    monkeypatch.setattr(k,"run_cmd",lambda command,**_:calls.append(command))
    monkeypatch.setattr(d,"prepare_backup_restore_engines",lambda profiles:prepared.extend(profiles))
    with kb.open_archive(path,passphrase=PASS) as archive:
        summary = k.restore_backup_files(archive,root=new,inspect_only=True,reload_units=True)
        assert summary["units"] == 2
    assert not calls and not prepared and not list(new.iterdir())
    with kb.open_archive(path,passphrase=PASS) as archive:
        assert k.restore_backup_files(archive,root=new,reload_units=True,review=lambda _:False) is None
    assert not calls and not prepared and not list(new.iterdir())
    with kb.open_archive(path,passphrase=PASS) as archive:
        k.restore_backup_files(archive,root=new,reload_units=True,review=lambda _:True)
    assert prepared == ["ptorp"]
    assert json.loads((new/"etc/kerov-direct/profiles.json").read_text()) == ["ptorp"]
    assert (new/"etc/kerov-direct/tor-nl.conf").stat().st_mode & 0o777 == 0o644
    assert (new/"etc/kerov-direct").stat().st_mode & 0o777 == 0o755
    assert ["systemctl","restart","kerovdirect-opera-eu.service"] in calls
    assert ["systemctl","enable","kerovdirect-opera-eu.service"] in calls
    assert ["systemctl","stop","kerovdirect-tor-nl.service"] in calls
    assert ["systemctl","disable","kerovdirect-tor-nl.service"] in calls
    assert ["systemctl","restart","kerovdirect-tor-nl.service"] not in calls


def test_direct_restore_rollback_on_service_error(tmp_path, monkeypatch, direct_source):
    path = tmp_path/"backup.tar.gz"
    with k.backup_output(path) as archive:
        member(archive,"etc/kerov/one",b"updated")
        k.backup_direct_configs(archive)
    new = tmp_path/"destination"
    (new/"etc/kerov").mkdir(parents=True)
    initial = new/"etc/kerov/one"
    initial.write_bytes(b"old")
    calls = []
    def fail(command, **_):
        calls.append(command)
        if command == ["systemctl","restart","kerovdirect-opera-eu.service"]:
            raise OSError("service startup failed")
        return SimpleNamespace(stdout="")
    monkeypatch.setattr(k,"run_cmd",fail)
    monkeypatch.setattr(d,"prepare_backup_restore_engines",lambda _:None)
    with pytest.raises(OSError,match="service startup failed"),kb.open_archive(path) as archive:
        k.restore_backup_files(archive,root=new,reload_units=True,review=lambda _:True)
    assert initial.read_bytes() == b"old"
    assert not (new/"etc/kerov-direct").exists()
    assert not (new/"etc/systemd/system/kerovdirect-opera-eu.service").exists()
    assert ["systemctl","disable","--now","kerovdirect-opera-eu.service"] in calls


def test_direct_archive_traversal_and_foreign_units_rejected(tmp_path):
    for name in ("etc/kerov-direct/../passwd","etc/systemd/system/kerovdirect-unknown.service",
                 "/etc/kerov-direct/profiles.json","etc/kerov-direct/psiphon-zz.json"):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream,mode="w:gz") as archive:
            member(archive,"etc/kerov/one",b"ok")
            member(archive,name,b"bad")
        stream.seek(0)
        with tarfile.open(fileobj=stream,mode="r:gz") as archive, pytest.raises(ValueError,match="Unexpected path"):
            k.restore_backup_files(archive,root=tmp_path)
        assert not list(tmp_path.iterdir())


def test_web_signed_backup_includes_direct_and_restores_state(tmp_path, monkeypatch, direct_source):
    import kerov_web_worker as worker
    etc = direct_source/"etc/kerov"
    state = etc/"web"
    state.mkdir(parents=True)
    (etc/"watchdog.json").write_text("{}")
    monkeypatch.setattr(k,"KEROV_ETC",etc)
    monkeypatch.setattr(worker,"STATE",state)
    monkeypatch.setattr(worker,"emit",lambda *a,**kw:None)
    monkeypatch.setattr(k,"list_tunnels",lambda:[])
    worker.backup()
    file = state/"backups"/worker.backup_files()[0]
    with tarfile.open(file) as archive:
        assert "etc/kerov-direct/opera-eu.json" in archive.getnames()
        assert "kerov-backup/direct-state.json" in archive.getnames()
    new = tmp_path/"web-target"
    new.mkdir()
    original = k.restore_backup_files
    monkeypatch.setattr(k,"restore_backup_files",lambda archive,**opts:original(archive,root=new,**opts))
    monkeypatch.setattr(worker,"question",lambda *a,**kw:kw["default"])
    monkeypatch.setattr(worker.Confirm,"ask",lambda *a,**kw:True)
    monkeypatch.setattr(d,"prepare_backup_restore_engines",lambda _:None)
    calls = []
    monkeypatch.setattr(k,"run_cmd",lambda command,**_:calls.append(command))
    worker.restore()
    assert ["systemctl","stop","kerovdirect-tor-nl.service"] in calls
    assert ["systemctl","restart","kerovdirect-opera-eu.service"] in calls


def test_reject_unsafe_direct_unit_symlink(tmp_path, monkeypatch, direct_source):
    _,_,unit = d.paths("tor-nl")
    unit.unlink()
    unit.symlink_to("/etc/passwd")
    path = tmp_path/"export.tar.gz"
    with pytest.raises(ValueError,match="Incomplete Direct"),k.backup_output(path) as archive:
        k.backup_direct_configs(archive)
    assert not path.exists()


def test_portable_contents_exclude_host_panel_credentials(tmp_path, monkeypatch, direct_source):
    etc = direct_source/"etc/kerov"
    state = etc/"web"
    state.mkdir(parents=True)
    (etc/"watchdog.json").write_text("{}")
    (state/"login.json").write_text("password hash")
    (state/"private-key.pem").write_text("private TLS key")
    (state/"access.json").write_text("OTP state")
    (state/"audit.jsonl").write_text("audit")
    (k.SYSTEMD_DIR/"kerov-web.service").write_text("old panel address")
    monkeypatch.setattr(k,"KEROV_ETC",etc)
    monkeypatch.setattr(k,"list_tunnels",lambda:[])
    path = tmp_path/("portable"+kb.SUFFIX)
    with k.backup_output(path,passphrase=PASS) as archive:
        k.backup_portable_contents(archive)
    with kb.open_archive(path,passphrase=PASS) as archive:
        names = archive.getnames()
        assert "etc/kerov/watchdog.json" in names
        assert "etc/systemd/system/kerovdirect-opera-eu.service" in names
        assert not any(n.startswith("etc/kerov/web") or n.endswith("kerov-web.service") for n in names)


def test_doctor_budget_in_portable_direct_backup(tmp_path, monkeypatch, direct_source):
    _,_,unit = d.paths("tor-nl")
    folder = unit.with_name(unit.name+".d")
    folder.mkdir()
    conf = folder/"90-kerov-doctor-resources.conf"
    good = b"# Kerov Doctor resource budget (managed)\n[Service]\nCPUAccounting=yes\nMemoryAccounting=yes\nCPUQuota=50%\nMemoryMax=128M\n"
    conf.write_bytes(good)
    path = tmp_path/"backup.tar.gz"
    with k.backup_output(path) as archive:
        k.backup_direct_configs(archive)
    fresh = tmp_path/"fresh"
    fresh.mkdir()
    with kb.open_archive(path) as archive:
        k.restore_backup_files(archive,root=fresh)
    actual = fresh/"etc/systemd/system"/folder.name/conf.name
    assert actual.read_bytes() == good
    assert actual.stat().st_mode & 0o777 == 0o644
    assert actual.parent.stat().st_mode & 0o777 == 0o755
    conf.write_bytes(good+b"ExecStart=/bin/false\n")
    with pytest.raises(ValueError,match="Invalid Kerov Doctor"), k.backup_output(tmp_path/"bad.tar.gz") as archive:
        k.backup_direct_configs(archive)
    assert not (tmp_path/"bad.tar.gz").exists()


def test_doctor_budget_without_service_rejected(tmp_path):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream,mode="w:gz") as archive:
        member(archive,"etc/kerov/one",b"ok")
        member(archive,"etc/systemd/system/kerov-bn-test.service.d/90-kerov-doctor-resources.conf",
               b"# Kerov Doctor resource budget (managed)\n[Service]\nCPUAccounting=yes\nMemoryAccounting=yes\nCPUQuota=50%\n")
    stream.seek(0)
    with tarfile.open(fileobj=stream,mode="r:gz") as archive, pytest.raises(ValueError,match="matching archived service"):
        k.restore_backup_files(archive,root=tmp_path)
    assert not list(tmp_path.iterdir())
