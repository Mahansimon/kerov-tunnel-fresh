"""Regression checks for the Direct-MultiTunnel management API and service ownership."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import kerov_direct as direct


@pytest.fixture
def managed(tmp_path, monkeypatch):
    units = tmp_path / "units"
    units.mkdir()
    monkeypatch.setattr(direct, "ROOT", tmp_path / "config")
    monkeypatch.setattr(direct, "LOCK_FILE", tmp_path / "lock")
    monkeypatch.setattr(direct, "TOR_DATA_PATHS", (tmp_path / "tor-data",))
    monkeypatch.setattr(direct, "APT_CACHE", tmp_path / "cache")

    monkeypatch.setattr(direct.pwd, "getpwall", lambda: [])
    monkeypatch.setattr(direct, "STATE_ROOT", tmp_path / "state")
    monkeypatch.setattr(direct, "RUNTIME", tmp_path / "runtime")
    monkeypatch.setattr(direct, "ASSETS", Path(direct.__file__).parent / "cores" / "direct")
    monkeypatch.setattr(direct.kerov, "SYSTEMD_DIR", units)
    monkeypatch.setattr(direct.kerov, "_check_added_listeners", lambda _listeners: None)
    monkeypatch.setattr(direct, "tor_available", lambda: True)
    calls = []

    def system(*args, **kwargs):
        calls.append(args)
        stdout = "\n\n".join(
            f"Id={name}\nActiveState=active" for name in args if name.endswith(".service")
        )
        return SimpleNamespace(returncode=0, stdout=stdout)

    monkeypatch.setattr(direct, "system", system)
    return calls


def test_selected_profile_manages_independent_locations(managed):
    result = direct.action({"action": "install", "mode": "ptorp", "offline": True})
    assert set(result["locations"]) == {"psiphon", "tor", "opera"}
    assert len(result["locations"]["tor"]) == 23
    assert not managed
    assert not result["entries"]
    result = direct.action({"action": "add", "engine": "psiphon", "countries": ["DE", "US"], "http": True})
    assert [(row["country"], row["status"]) for row in result["entries"]] == [("DE", "active"), ("US", "active")]
    _, de, unit = direct.paths("psiphon-de")
    config = json.loads(de.read_text())
    assert (config["EgressRegion"], config["LocalSocksProxyPort"], config["LocalHttpProxyPort"]) == ("DE", 1086, 13086)
    assert config["ListenInterface"] == ""
    assert "DynamicUser=yes" in unit.read_text()
    direct.action({"action": "add", "engine": "tor", "countries": ["NL"]})
    assert "ExitNodes {nl}" in direct.paths("tor-nl")[1].read_text()
    direct.action({"action": "add", "engine": "opera", "countries": ["EU"]})
    assert "-bind-address 127.0.0.1:1104 -socks-mode" in direct.paths("opera-eu")[2].read_text()
    direct.action({"action": "stop_all"})
    assert any(call[:3] == ("systemctl", "disable", "--now") and len(call) == 7 for call in managed)
    direct.action({"action": "remove", "engine": "psiphon", "country": "DE"})
    with pytest.raises(ValueError, match="Confirm"):
        direct.action({"action": "uninstall"})
    tor_data, = direct.TOR_DATA_PATHS
    tor_data.mkdir()
    (tor_data / "torrc").write_text("SocksPort 9050")
    direct.APT_CACHE.mkdir()
    tor_deb = direct.APT_CACHE / "tor_1_amd64.deb"
    tor_deb.touch()
    other_deb = direct.APT_CACHE / "unzip_1_amd64.deb"
    other_deb.touch()
    result = direct.action({"action": "uninstall", "confirm": "uninstall"})
    assert ("dpkg", "--dry-run", "--purge", "--", "tor-geoipdb", "tor") in managed
    assert ("dpkg", "--purge", "--", "tor-geoipdb", "tor") in managed
    assert not tor_data.exists()
    assert not tor_deb.exists()
    assert other_deb.exists()
    assert not direct.ROOT.exists()
    assert not result["entries"]
    assert not result["locations"]


def test_offline_install_leaves_profile_disabled_without_tor(managed, monkeypatch):
    monkeypatch.setattr(direct, "tor_available", lambda: False)
    with pytest.raises(ValueError, match="full Kerov offline bundle"):
        direct.action({"action": "install", "mode": "ptor", "offline": True})
    assert not managed
    assert not direct.read_profiles()


def test_foreign_unit_is_preserved(managed):
    direct.action({"action": "install", "mode": "psiphon", "offline": True})
    _, _, unit = direct.paths("psiphon-us")
    unit.write_text("[Unit]\nDescription=External service\n")
    with pytest.raises(RuntimeError, match="Partial"):
        direct.action({"action": "add", "engine": "psiphon", "countries": ["US"]})
    assert unit.read_text() == "[Unit]\nDescription=External service\n"


def test_uninstall_keeps_locations_when_package_purge_is_blocked(managed, monkeypatch):
    direct.action({"action": "install", "mode": "ptor", "offline": True})
    direct.action({"action": "add", "engine": "tor", "countries": ["NL"]})
    system = direct.system

    def blocked(*args, **kwargs):
        if args[:2] == ("dpkg", "--dry-run"):
            raise RuntimeError("dependency problems prevent removal")
        return system(*args, **kwargs)

    monkeypatch.setattr(direct, "system", blocked)
    with pytest.raises(RuntimeError, match="dependency problems"):
        direct.action({"action": "uninstall", "confirm": "uninstall"})
    assert direct.paths("tor-nl")[2].is_file()
    assert direct.read_profiles() == {"ptor"}


def test_add_existing_and_new_does_not_restart_stopped_location(managed):
    direct.action({"action": "install", "mode": "psiphon", "offline": True})
    direct.action({"action": "add", "engine": "psiphon", "countries": ["DE"]})
    direct.action({"action": "stop", "engine": "psiphon", "country": "DE"})
    managed.clear()
    direct.action({"action": "add", "engine": "psiphon", "countries": ["DE", "US"]})
    assert ("systemctl", "enable", "--now", "kerovdirect-psiphon-us.service") in managed
    assert not any(call[:3] == ("systemctl", "enable", "--now") and "kerovdirect-psiphon-de.service" in call
                   for call in managed)
    managed.clear()
    direct.action({"action": "add", "engine": "psiphon", "countries": ["DE", "US"]})
    assert not any(call[:3] == ("systemctl", "enable", "--now") for call in managed)
