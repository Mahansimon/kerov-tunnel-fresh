"""Local multi-location SOCKS proxies managed by Kerov."""
from contextlib import contextmanager
import fcntl
import grp
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import pwd
import shutil
import subprocess

import kerov
from kerov_balance import write_atomic


REGIONS = tuple("AT BE CA CH CZ DE DK ES FI FR GB IE IN IT JP NL NO PL RO RS SE SG US".split())
MODES = {
    "psiphon": ("psiphon",),
    "ptor": ("psiphon", "tor"),
    "ptorp": ("psiphon", "tor", "opera"),
}
LABELS = {
    "psiphon":"Psiphon Multi-Country (all.sh)",
    "ptor":"Psiphon + Tor (PTor.sh)",
    "ptorp":"Psiphon + Tor + Opera (PTorP.sh)",
}
LOCATIONS = {"psiphon": REGIONS, "tor": REGIONS, "opera": ("EU", "AS", "AM")}
PORT_BASE = {"psiphon":1081, "tor":12081, "opera":1104}
ASSETS = Path("/opt/kerov/direct-assets")
ROOT = Path("/etc/kerov-direct")
LOCK_FILE = Path("/run/kerov-direct.lock")
STATE_ROOT = Path("/var/lib")
RUNTIME = STATE_ROOT / "kerov-direct"
MARKER = "Description=Kerov Direct-MultiTunnel "
TOR_PACKAGES = ("tor-geoipdb", "tor")
TOR_DATA_PATHS = (
    Path("/etc/tor"), Path("/var/lib/tor"), Path("/var/lib/tor-instances"),
    Path("/var/log/tor"), Path("/var/cache/tor"), Path("/run/tor"), Path("/run/tor-instances"),
)
APT_CACHE = Path("/var/cache/apt/archives")


def system(*args, check=True, timeout=30):
    result = kerov.run_cmd(list(args), timeout=timeout)
    if check and result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip() or f"{args[0]} exited with code {result.returncode}")
    return result


def key_for(engine, country):
    if not isinstance(engine, str) or engine not in LOCATIONS or country not in LOCATIONS[engine]:
        raise ValueError("Select a supported engine and location.")
    return f"{engine}-{country.lower()}"


def specs(engine, country, http=False):
    key = key_for(engine, country)
    if type(http) is not bool or (http and engine != "psiphon"):
        raise ValueError("Optional HTTP forwarding is available for Psiphon.")
    index = LOCATIONS[engine].index(country)
    return dict(key=key, engine=engine, country=country, socks=PORT_BASE[engine]+index,
                http=(13081+index if http else None))


def paths(key):
    return ROOT / f"{key}.json", ROOT / f"{key}.conf", kerov.SYSTEMD_DIR / f"kerovdirect-{key}.service"


def read_profiles():
    file = ROOT / "profiles.json"
    if not file.exists():
        return set()
    document = json.loads(file.read_text())
    if not isinstance(document, list) or any(x not in MODES for x in document):
        raise RuntimeError("Direct-MultiTunnel installation metadata is invalid.")
    return set(document)


def enabled_engines():
    return {engine for mode in read_profiles() for engine in MODES[mode]}


def runtime_entries():
    entries = []
    for engine, countries in LOCATIONS.items():
        for country in countries:
            record, _, _ = paths(key_for(engine,country))
            if record.is_file():
                entry = json.loads(record.read_text())
                entries.append(specs(engine,country,entry["http"] is not None))
    return entries


@contextmanager
def locked():
    with LOCK_FILE.open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        ROOT.mkdir(mode=0o755, exist_ok=True)
        yield


def executable(engine):
    if engine == "tor":
        return shutil.which("tor") or "/usr/bin/tor"
    return str(RUNTIME / engine)


def copy_assets(engine):
    manifest = {
        name.removeprefix("./"): digest
        for digest, name in (line.split() for line in (ASSETS / "ASSETS-SHA256SUMS").read_text().splitlines())
    }
    arch = kerov.platform.machine().lower()
    arch = {"x86_64":"amd64", "amd64":"amd64", "aarch64":"arm64", "arm64":"arm64"}.get(arch)
    if arch is None:
        raise ValueError("Direct-MultiTunnel binaries are bundled for Linux amd64 and arm64.")
    archive = f"{engine}-{arch}.xz"
    payload = (ASSETS / archive).read_bytes()
    if manifest.get(archive) != hashlib.sha256(payload).hexdigest():
        raise RuntimeError(f"Invalid bundled {engine} checksum. Reinstall Kerov from the release.")
    if engine == "psiphon":
        template = (ASSETS / "psiphon.config").read_bytes()
        if manifest.get("psiphon.config") != hashlib.sha256(template).hexdigest():
            raise RuntimeError("Invalid bundled Psiphon configuration checksum.")
        write_atomic(RUNTIME / "psiphon.config", template, 0o644)
    with lzma.LZMAFile(io.BytesIO(payload)) as stream:
        binary = stream.read(32*1024*1024 + 1)
    expected = 62 if arch == "amd64" else 183
    if (len(binary) > 32*1024*1024 or binary[:6] != b"\x7fELF\x02\x01"
            or int.from_bytes(binary[18:20],"little") != expected):
        raise RuntimeError(f"Invalid {engine} Linux executable.")
    write_atomic(Path(executable(engine)), binary, 0o755)


def tor_available():
    return bool(shutil.which("tor") and all(
        (Path("/usr/share/tor") / name).is_file() for name in ("geoip", "geoip6")
    ))


def install(mode, *, offline=False):
    if not isinstance(mode, str) or mode not in MODES or type(offline) is not bool:
        raise ValueError("Select a supported multi-location installation.")
    with locked():
        modes = read_profiles()
        already = enabled_engines()
        missing = [engine for engine in MODES[mode] if engine not in already or
                   (engine == "tor" and not tor_available()) or
                   (engine != "tor" and not Path(executable(engine)).is_file())]
        if "tor" in missing and not tor_available():
            if offline:
                raise ValueError("Tor and tor-geoipdb are missing. Use a matching full Kerov offline bundle.")
            system("apt-get","-o","Acquire::Retries=1","-o","Acquire::http::Timeout=15","update",
                   timeout=90)
            result = subprocess.run(["apt-get","--no-remove","--no-install-recommends","-y","install","tor","tor-geoipdb"],
                                    env={**os.environ,"DEBIAN_FRONTEND":"noninteractive","NEEDRESTART_MODE":"l"},
                                    capture_output=True,text=True,timeout=150)
            if result.returncode or not tor_available():
                raise RuntimeError((result.stderr or result.stdout).strip()[-4000:] or "Tor or its GeoIP data could not be installed.")
        RUNTIME.mkdir(mode=0o755, exist_ok=True)
        for engine in missing:
            if engine != "tor":
                copy_assets(engine)
        write_atomic(ROOT / "profiles.json", json.dumps(sorted(modes | {mode})).encode(), 0o644)


def prepare_backup_restore_engines(profiles):
    """Recreate missing Direct runtime binaries from the installed offline assets, never download."""
    engines = {engine for mode in profiles for engine in MODES[mode]}
    if "tor" in engines and not tor_available():
        raise ValueError("Tor and tor-geoipdb are missing. Install the matching full Kerov offline bundle before restoring.")
    if engines:
        RUNTIME.mkdir(mode=0o755, exist_ok=True)
    for engine in sorted(engines - {"tor"}):
        if not Path(executable(engine)).is_file() or engine == "psiphon" and not (RUNTIME / "psiphon.config").is_file():
            copy_assets(engine)


def configuration(entry):
    engine, country, socks, http = [entry[x] for x in ("engine","country","socks","http")]
    work = f"/var/lib/kerovdirect-{entry['key']}"
    if engine == "psiphon":
        template = json.loads((RUNTIME / "psiphon.config").read_text())
        template.update(EgressRegion=country, ListenInterface="", LocalSocksProxyPort=socks,
                        DisableLocalHTTPProxy=http is None, LocalHttpProxyPort=http or 0,
                        DataRootDirectory=work)
        return json.dumps(template,indent=2)+"\n"
    if engine == "tor":
        return (f"ClientOnly 1\nDataDirectory {work}\nSocksPort 127.0.0.1:{socks}\n"
                f"ExitNodes {{{country.lower()}}}\nGeoIPFile /usr/share/tor/geoip\n"
                "GeoIPv6File /usr/share/tor/geoip6\nLog notice stdout\n")
    return ""


def unit_content(entry, config):
    engine, country, key = (entry[x] for x in ("engine","country","key"))
    binary = executable(engine)
    if engine == "psiphon":
        args = f"-config {config}"
    elif engine == "tor":
        args = f"-f {config}"
    else:
        args = f"-country {country} -bind-address 127.0.0.1:{entry['socks']} -socks-mode"
    return f"""[Unit]
{MARKER}{engine} {country}
After=network-online.target
Wants=network-online.target
[Service]
Type=exec
ExecStart={binary} {args}
DynamicUser=yes
StateDirectory=kerovdirect-{key}
StateDirectoryMode=0700
WorkingDirectory=/var/lib/kerovdirect-{key}
NoNewPrivileges=yes
PrivateTmp=yes
ProtectHome=yes
ProtectSystem=strict
Restart=on-failure
RestartSec=3s
[Install]
WantedBy=multi-user.target
"""


def owned(unit):
    return unit.is_file() and not unit.is_symlink() and MARKER in unit.read_text().split("[Service]",1)[0]


def remove_entry(key, *, required=True):
    record, config, unit = paths(key)
    directory = STATE_ROOT / f"kerovdirect-{key}"
    private = STATE_ROOT / "private" / f"kerovdirect-{key}"
    if unit.exists() or unit.is_symlink():
        if not owned(unit):
            raise RuntimeError(f"Unit {unit.name} belongs to another service.")
        system("systemctl","disable","--now",unit.name)
        unit.unlink()
    elif required and not record.exists():
        raise ValueError("This location has not been added.")
    for path in (directory,private):
        if path.is_symlink():
            path.unlink()
        elif path.is_dir():
            shutil.rmtree(path)
    config.unlink(missing_ok=True)
    record.unlink(missing_ok=True)


def add(engine, countries, *, http=False):
    if not isinstance(countries,list) or not countries or len(countries) > len(REGIONS):
        raise ValueError("Select at least one supported location.")
    entries = {entry["key"]:entry for entry in (specs(engine,country,http) for country in countries)}
    with locked():
        if engine not in enabled_engines():
            raise ValueError("Install the selected multi-location profile first.")
        pending = []
        for entry in entries.values():
            record, config, unit = paths(entry["key"])
            if record.exists() and owned(unit):
                saved = json.loads(record.read_text())
                if saved.get("http") != entry["http"]:
                    raise ValueError("Remove the existing location before changing its HTTP setting.")
                continue
            if any(p.exists() or p.is_symlink() for p in (record,config,unit)):
                raise RuntimeError(f"Partial installation for {entry['key']}. Remove it before retrying.")
            pending.append(entry)
        listeners = [("tcp",value) for row in pending for value in (row["socks"],row["http"]) if value]
        kerov._check_added_listeners(listeners)
        created = []
        try:
            for entry in pending:
                key = entry["key"]
                record, config, unit = paths(key)
                contents = configuration(entry)
                write_atomic(unit,unit_content(entry,config).encode(),0o644)
                created.append(key)
                write_atomic(config,contents.encode(),0o644)
                write_atomic(record,json.dumps(entry).encode(),0o644)
            if pending:
                system("systemctl", "daemon-reload")
                system("systemctl", "enable", "--now",
                       *(paths(row["key"])[2].name for row in pending), timeout=90)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            try:
                for key in reversed(created):
                    remove_entry(key,required=False)
                if created:
                    system("systemctl","daemon-reload")
            except (OSError, RuntimeError, subprocess.SubprocessError) as cleanup:
                raise RuntimeError(f"{error}. Could not fully roll back: {cleanup}") from error
            raise


def change(action, engine, country):
    key = key_for(engine,country)
    with locked():
        record, _, unit = paths(key)
        if action == "remove":
            remove_entry(key)
            system("systemctl","daemon-reload")
            return None
        if not record.is_file() or not owned(unit):
            raise ValueError("This location has not been added.")
        if action == "start":
            system("systemctl","enable","--now",unit.name)
        elif action == "stop":
            system("systemctl","disable","--now",unit.name)
        elif action == "logs":
            return system("journalctl","-u",unit.name,"-n","50","--no-pager","-o","cat").stdout[-28000:]
        else:
            raise ValueError("Unknown location action.")
    return None


def change_all(start):
    with locked():
        units = [paths(entry["key"])[2] for entry in runtime_entries()]
        if not all(owned(unit) for unit in units):
            raise RuntimeError("An installed location has a missing or mismatched systemd unit.")
        if units:
            system("systemctl", "enable" if start else "disable", "--now",
                   *(unit.name for unit in units), timeout=90)


def purge_tor():
    accounts = pwd.getpwall()
    tor_accounts = [
        account for account in accounts
        if (account.pw_name == "debian-tor" and account.pw_dir == "/var/lib/tor")
        or (account.pw_name.startswith("_tor-")
            and account.pw_dir == "/var/lib/tor-instances/" + account.pw_name.removeprefix("_tor-"))
    ]
    services = system("systemctl", "list-units", "--plain", "--no-legend", "--no-pager",
                      "--state=active,activating,reloading,deactivating,failed",
                      "tor.service", "tor@*.service")
    names = [line.split()[0] for line in services.stdout.splitlines() if line.strip()]
    units = [name for name in names if name == "tor.service" or
             (name.startswith("tor@") and name.endswith(".service"))]
    if units:
        system("systemctl", "stop", "--", *units, timeout=90)
    system("dpkg", "--purge", "--", *TOR_PACKAGES, timeout=90)
    for path in TOR_DATA_PATHS:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)
    for package in TOR_PACKAGES:
        for archive in APT_CACHE.glob(f"{package}_*.deb"):
            archive.unlink()
    for account in tor_accounts:
        system("userdel", account.pw_name)
        try:
            group = grp.getgrnam(account.pw_name)
        except KeyError:
            continue
        if (group.gr_gid == account.pw_gid and not group.gr_mem
                and all(other.pw_gid != group.gr_gid for other in pwd.getpwall())):
            system("groupdel", group.gr_name)


def uninstall():
    with locked():
        # Preflight both packages together so dpkg catches reverse dependencies
        # before any installed proxy or system package is removed.
        system("dpkg", "--dry-run", "--purge", "--", *TOR_PACKAGES)
        for engine, countries in LOCATIONS.items():
            for country in countries:
                key = key_for(engine,country)
                record, config, unit = paths(key)
                if any(path.exists() or path.is_symlink() for path in (record, config, unit)):
                    remove_entry(key,required=False)
        purge_tor()
        system("systemctl","daemon-reload")
        (ROOT/"profiles.json").unlink(missing_ok=True)
        for name in ("psiphon","opera","psiphon.config"):
            (RUNTIME/name).unlink(missing_ok=True)
        if RUNTIME.is_dir() and not any(RUNTIME.iterdir()):
            RUNTIME.rmdir()
        (ROOT / ".lock").unlink(missing_ok=True)
        if not any(ROOT.iterdir()):
            ROOT.rmdir()


def status():
    installed = read_profiles()
    entries = runtime_entries()
    units = {paths(entry["key"])[2].name:entry for entry in entries}
    if units:
        result = system("systemctl","show","--property=Id,ActiveState,SubState","--",*units,check=False)
        for block in result.stdout.strip().split("\n\n"):
            properties = dict(line.split("=",1) for line in block.splitlines() if "=" in line)
            if properties.get("Id") in units:
                units[properties["Id"]]["status"] = properties.get("ActiveState","unknown")
    return dict(modes=[dict(id=id,label=LABELS[id],installed=id in installed) for id in MODES],
                locations={engine:list(LOCATIONS[engine]) for engine in sorted(enabled_engines())},
                entries=entries)


def action(data):
    operation = data.get("action")
    if operation == "install":
        install(data["mode"],offline=data.get("offline",False))
    elif operation == "add":
        add(data["engine"],data["countries"],http=data.get("http",False))
    elif operation in ("start_all", "stop_all"):
        change_all(operation == "start_all")
    elif operation == "uninstall":
        if data.get("confirm") != "uninstall":
            raise ValueError("Confirm removal of Direct-MultiTunnel.")
        uninstall()
    elif operation in ("start","stop","remove","logs"):
        output = change(operation,data["engine"],data["country"])
        if operation == "logs":
            return {"logs":output}
    else:
        raise ValueError("Unknown Direct-MultiTunnel action.")
    return status()


def cli_menu():
    while True:
        kerov._print_cli_options("DIRECT-MULTITUNNEL", (
            ("1","Install profile","Psiphon, Psiphon + Tor, or Psiphon + Tor + Opera"),
            ("2","Add locations","Choose countries or start all locations for one engine"),
            ("3","Manage locations","Status, endpoints, logs, start, stop and remove"),
            ("4","Uninstall","Remove Direct-MultiTunnel and purge system Tor and its data"),
            ("5","Start all added locations","Start every configured proxy"),
            ("6","Stop all added locations","Stop every configured proxy"),
            ("0","Back",""),
        ))
        choice = kerov.Prompt.ask("Select",choices=["0","1","2","3","4","5","6"],default="0")
        if choice == "0":
            return
        try:
            if choice == "1":
                for mode,label in LABELS.items():
                    kerov.console.print(kerov.Text(f"{mode} — {label}"))
                mode = kerov.Prompt.ask("Profile",choices=list(MODES),default="psiphon")
                offline = kerov.Confirm.ask("Install without downloading dependencies?",default=False)
                install(mode,offline=offline)
            elif choice == "2":
                engines = sorted(enabled_engines())
                if not engines:
                    raise ValueError("Install a profile first.")
                engine = kerov.Prompt.ask("Engine",choices=engines)
                kerov.console.print("Available locations: "+", ".join(LOCATIONS[engine]))
                selected = kerov.Prompt.ask("Countries (comma-separated, all or blank to cancel)",default="").strip()
                if selected:
                    http = engine == "psiphon" and kerov.Confirm.ask("Add an HTTP proxy for each location?",default=False)
                    locations = list(LOCATIONS[engine]) if selected.lower()=="all" else [s.strip().upper() for s in selected.split(",")]
                    add(engine,locations,http=http)
            elif choice == "3":
                entries = status()["entries"]
                for n,row in enumerate(entries,1):
                    ports = f"socks5://127.0.0.1:{row['socks']}"
                    if row["http"]:
                        ports += f" · http://127.0.0.1:{row['http']}"
                    kerov.console.print(kerov.Text(f"{n}. {row['engine']} / {row['country']} · {row.get('status','unknown')} · {ports}"))
                if not entries:
                    kerov.console.print("No locations installed.")
                else:
                    index = kerov.IntPrompt.ask("Location number (0 returns)",default=0,choices=[str(x) for x in range(len(entries)+1)])
                    if index:
                        row = entries[index-1]
                        operation = kerov.Prompt.ask("Action",choices=["start","stop","logs","remove","back"],default="back")
                        if operation != "back" and (operation != "remove" or kerov.Confirm.ask("Remove this location?",default=False)):
                            result = change(operation,row["engine"],row["country"])
                            if result:
                                kerov.console.print(kerov.Text(result))
            elif choice in ("5", "6"):
                change_all(choice == "5")
            elif kerov.Prompt.ask("Type uninstall to remove Direct-MultiTunnel and purge system Tor",default="") == "uninstall":
                uninstall()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            kerov.console.print(kerov.Text(kerov.operation_error(error),style=kerov.BAD_C))
        kerov.pause()
