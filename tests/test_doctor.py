"""Doctor health is local and resource limits are explicitly opt-in."""
import io
import json
from pathlib import Path
import subprocess
from unittest.mock import patch, Mock

from rich.console import Console
import pytest

import kerov
import kerov_direct
import kerov_doctor as d


@pytest.fixture
def doctor(tmp_path, monkeypatch):
    etc = tmp_path / "kerov"
    meta = etc / "meta"
    units = tmp_path / "systemd"
    direct = tmp_path / "direct"
    for path in (meta, units, direct):
        path.mkdir(parents=True)
    monkeypatch.setattr(kerov, "KEROV_ETC", etc)
    monkeypatch.setattr(kerov, "META_DIR", meta)
    monkeypatch.setattr(kerov, "SYSTEMD_DIR", units)
    monkeypatch.setattr(kerov_direct, "ROOT", direct)
    return etc,meta,units,direct


def add_tunnel(doctor, name="demo"):
    etc,meta,units,_ = doctor
    unit = f"kerov-bh-{name}.service"
    config = etc/f"{name}.toml"
    config.write_text("auth = 'TOP-SECRET'")
    data = {"name":name, "engine":"backhaul", "service":unit.removesuffix(".service"),
            "config":str(config), "sync_link":"DO-NOT-OUTPUT", "endpoint":"10.0.0.1"}
    (meta/(name+".json")).write_text(json.dumps(data))
    (units/unit).write_text("[Unit]\nDescription=Kerov Tunnel - Backhaul\n[Service]\nEnvironment=SECRET=NO-LOG\n")
    return unit


def test_report_secret_redaction_and_boundaries(doctor,monkeypatch):
    etc,meta,units,direct = doctor
    unit = add_tunnel(doctor)
    # A metadata record pointing at an unrelated unit not eligible for systemctl.
    (meta/"bad.json").write_text(json.dumps({"name":"bad","engine":"backhaul","service":"ssh.service", "config":"/secret.txt"}))
    (units/"ssh.service").write_text("Description=Kerov Tunnel - Not ours")
    (units/"kerovdirect-opera-eu.service").write_text("[Unit]\nDescription=Kerov Direct-MultiTunnel opera EU")
    (direct/"opera-eu.json").write_text(json.dumps({"key":"opera-eu","secret":"DIRECT-SECRET"}))
    (etc/"backups").mkdir()
    (etc/"backups"/"migration.kerov-backup").write_bytes(b"encrypted")
    (etc/"backups"/"older.tar.gz").write_bytes(b"legacy")

    monkeypatch.setattr(d,"_platform",lambda:{"architecture":"amd64","os":"ubuntu","version":"24.04","supported":True})
    monkeypatch.setattr(d,"_resources",lambda:{"cpu_percent":90.1,"memory_percent":40.0,"memory_total_mib":1024,
                         "memory_available_mib":600,"disk_percent":20,"disk_total_gib":10,"disk_free_gib":8})
    monkeypatch.setattr(d,"_dependencies",lambda:[{"name":"ip","present":False,"optional":False}])
    monkeypatch.setattr(d,"_cores",lambda:[{"name":"tailscale","present":False,"optional":True}])
    def call(args, **kw):
        assert args[1]=="show"
        assert kw["timeout"]==d.SHOW_TIMEOUT
        assert set(args[args.index("--")+1:])=={unit,"kerovdirect-opera-eu.service"}
        return Mock(returncode=0,stdout=f"Id={unit}\nActiveState=failed\nResult=oom-kill\nExecMainStatus=9\n"
             "MemoryCurrent=10485760\nCPUUsageNSec=12340000000\nNRestarts=2\nEnvironment=LOG-SECRET\n\n"
             "Id=kerovdirect-opera-eu.service\nActiveState=active\nResult=success\n"
             "MemoryCurrent=18446744073709551615\nCPUUsageNSec=[not set]\n")
    monkeypatch.setattr(d.subprocess,"run",call)
    # Never inspect actual root backups while testing.
    real_entries=d._entries
    monkeypatch.setattr(d,"_entries",lambda p,pat:([],False) if p==Path("/root") else real_entries(p,pat))
    before = {p: p.read_bytes() for p in etc.rglob("*") if p.is_file()}
    data = d.report()
    assert data["backups"]=={"encrypted_count":1,"legacy_count":1}
    rows={item["name"]:item for item in data["services"]}
    assert rows[unit]["reason"]=="Process killed due to memory pressure"
    assert rows[unit]["memory_mib"]==10
    assert rows[unit]["cpu_seconds"]==12.34
    assert rows[unit]["restarts"]==2
    assert rows["kerovdirect-opera-eu.service"]["memory_mib"] is None
    assert rows["kerovdirect-opera-eu.service"]["cpu_seconds"] is None
    output=json.dumps(data)
    for secret in ("TOP-SECRET","DO-NOT-OUTPUT","10.0.0.1","DIRECT-SECRET","LOG-SECRET","NO-LOG","/secret.txt",str(etc)):
        assert secret not in output
    assert any("invalid" in item.lower() for item in data["warnings"])
    assert any("CPU" in item for item in data["warnings"])
    assert before=={p:p.read_bytes() for p in etc.rglob("*") if p.is_file()}
    buf=io.StringIO()
    with patch.object(kerov,"console",Console(file=buf,width=88,force_terminal=False)):
        d.print_report(data)
    assert "RESOURCE HEALTH" in buf.getvalue()
    assert "Read-only" in buf.getvalue()


def test_timeout_or_unrecognized_status_is_safe(doctor, monkeypatch):
    unit=add_tunnel(doctor)
    def timeout(*args, **kw):
        raise subprocess.TimeoutExpired("systemctl",5)
    monkeypatch.setattr(d.subprocess,"run",timeout)
    configs, warnings=d._discover(*doctor)
    assert unit in configs
    row=d._services(configs)[0]
    assert row["status"]=="unknown"
    assert row["reason"]=="Service status unavailable"
    assert row["memory_mib"] is None


def test_budget_validation():
    for cpu, memory in ((True,None),(0,None),(-1,None),(10**10,None),(None,63),(None,True),(None,10**18)):
        with pytest.raises(ValueError):
            d._budget_payload(cpu,memory)
    assert d._budget_payload(None,None) is None
    assert b"CPUQuota=50%" in d._budget_payload(50,64)


def test_budget_opt_in_ownership_rollback_and_no_restart(doctor,monkeypatch):
    # Test real file changes ONLY in a private fixture directory, replacing
    # root/systemd boundaries while keeping validation and rollback logic.
    etc,meta,units,direct=doctor
    unit=add_tunnel(doctor)
    monkeypatch.setattr(d.os,"geteuid",lambda:0)
    def owned(path,directory=False):
        assert not path.is_symlink()
        assert path.is_dir() if directory else path.is_file()
    monkeypatch.setattr(d,"_root_owned",owned)
    calls=[]
    def command(args,**kw):
        calls.append(args)
        assert args==["systemctl","daemon-reload"]
        return Mock(returncode=0)
    monkeypatch.setattr(d.subprocess,"run",command)
    with pytest.raises(ValueError):
        d.set_budget(unit,cpu=50)
    assert not calls
    with pytest.raises(ValueError):
        d.set_budget("ssh.service",cpu=50,confirmed=True)
    assert not calls
    assert d.set_budget(unit,cpu=50,memory_mib=64,confirmed=True)
    target=units/(unit+".d")/d.RESOURCE_NAME
    original=target.read_bytes()
    assert b"CPUQuota=50%" in original and b"MemoryMax=64M" in original
    assert calls==[["systemctl","daemon-reload"]]
    assert not d.set_budget(unit,cpu=50,memory_mib=64,confirmed=True)
    def reload_failure(args,**kw):
        calls.append(args)
        return Mock(returncode=1)
    monkeypatch.setattr(d.subprocess,"run",reload_failure)
    with pytest.raises(RuntimeError):
        d.set_budget(unit,cpu=70,confirmed=True)
    assert target.read_bytes()==original
    assert all(c==["systemctl","daemon-reload"] for c in calls)
    monkeypatch.setattr(d.subprocess,"run",command)
    assert d.set_budget(unit,confirmed=True)
    assert not target.exists()
    assert not d.set_budget(unit,confirmed=True)
    target.write_bytes(b"other admin's drop-in")
    with pytest.raises(ValueError):
        d.set_budget(unit,cpu=40,confirmed=True)
    assert target.read_bytes()==b"other admin's drop-in"


def test_toolkit_doctor_entry(monkeypatch):
    monkeypatch.setattr(kerov,"render_header",lambda:None)
    monkeypatch.setattr(kerov,"_print_cli_options",lambda *a:None)
    with patch.object(kerov.Prompt,"ask",side_effect=["6","0"]),patch.object(d,"cli_menu") as menu:
        kerov.network_toolkit_menu()
    menu.assert_called_once_with()


def test_doctor_menu_health_is_read_only(monkeypatch):
    monkeypatch.setattr(kerov,"render_header",lambda:None)
    monkeypatch.setattr(kerov,"_print_cli_options",lambda *args:None)
    monkeypatch.setattr(kerov,"pause",lambda:None)
    with patch.object(kerov.Prompt,"ask",side_effect=["1","0"]),patch.object(d,"report",return_value={}) as report,patch.object(d,"print_report") as display,patch.object(d,"set_budget") as budget:
        d.cli_menu()
    report.assert_called_once_with()
    display.assert_called_once_with({})
    budget.assert_not_called()


def test_config_health_json_is_bounded(doctor):
    etc,_,_,_=doctor
    good=etc/"good.json"
    good.write_text('{"password":"SECRET"}')
    assert d._config_health(str(good),etc)=="present"
    good.write_text("{bad")
    assert d._config_health(str(good),etc)=="invalid"
    good.unlink()
    assert d._config_health(str(good),etc)=="missing"
    assert d._config_health("/etc/passwd",etc)=="unverified"
    assert d._config_health("bad\x00path",etc)=="unverified"


def test_doctor_arg_runs_readonly(doctor,monkeypatch,capsys):
    monkeypatch.setattr(kerov.os,"geteuid",lambda:0)
    monkeypatch.setattr(kerov.sys,"argv",["kerov","--doctor-json"])
    with patch.object(d,"report",return_value={"warnings":[]}) as report,patch.object(d,"set_budget") as budget:
        kerov.main()
    report.assert_called_once_with()
    budget.assert_not_called()
    assert json.loads(capsys.readouterr().out)=={"warnings":[]}
