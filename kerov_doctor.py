"""Local, secret-redacted health checks and opt-in resource budgets.

Doctor does not start, enable, repair or contact any service. It reports
systemd properties rather than journal lines, which can contain secrets.
"""
import contextlib
import fcntl
import importlib.util
import itertools
import math
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess

import psutil
from rich.table import Table
from rich.text import Text

# Keep discovery and subprocess output bounded on crowded/low-memory VPSes.
MAX_ENTRIES = 256
MAX_FILE = 256 * 1024
SHOW_TIMEOUT = 5
NAME = re.compile(r"[A-Za-z0-9_-]{1,32}")
UNIT = re.compile(r"(?:kerov(?:direct)?-[A-Za-z0-9_-]{1,80}|ctunnel(?:-engine)?@[A-Za-z0-9_-]{1,32})\.service")
NORMAL_UNIT = re.compile(r"kerov-(?:bn|bh|dc|pq|l2|ct|udp|icmp|rakhsh|overal|tailscale|leech|qs)-[A-Za-z0-9_-]{1,32}\.service")
DIRECT_UNIT = re.compile(r"kerovdirect-(?:psiphon|tor|opera)-[a-z]{2}\.service")
ENGINE_PREFIXES = {"brokennode":"bn", "backhaul":"bh", "dagger":"dc", "paqet":"pq",
                   "gretap-ipsec":"l2", "ctunnel":"ct", "kerov-udp":"udp",
                   "icmp":"icmp", "rakhsh":"rakhsh", "overal":"overal", "tailscale":"tailscale",
                   "leech":"leech", "qs":"qs"}
MANAGEMENT = ("kerov-web.service", "kerov-watchdog.service", "kerov-balance.service", "kerov-balance-probe.service")
CORE_OPTIONAL = {"tailscale", "icmp", "psiphon", "tor", "opera"}
RESOURCE_NAME = "90-kerov-doctor-resources.conf"
RESOURCE_HEADER = "# Kerov Doctor resource budget (managed)\n"
STATUS = {"active", "inactive", "failed", "activating", "deactivating", "reloading", "maintenance", "refreshing"}
RESULTS = {"success", "resources", "protocol", "timeout", "exit-code", "signal", "core-dump",
           "watchdog", "start-limit-hit", "oom-kill", "condition", "exec-condition", "assert", "dependency", "skipped"}
PROPERTIES = ("Id", "ActiveState", "LoadState", "Result", "ExecMainCode", "ExecMainStatus",
              "MemoryCurrent", "CPUUsageNSec", "NRestarts")


def _entries(path, pattern):
    """Scan only a bounded number of directory entries, never recursively."""
    try:
        # glob may traverse all nonmatching names; bound raw directory scan instead.
        with os.scandir(path) as scan:
            paths = [Path(entry.path) for entry in itertools.islice(scan, MAX_ENTRIES + 1)]
    except OSError:
        return [], False
    return sorted(p for p in paths[:MAX_ENTRIES] if p.match(pattern)), len(paths) > MAX_ENTRIES


def _read(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_FILE:
            raise ValueError("Invalid local configuration file")
        data = stream.read(MAX_FILE + 1)
    if len(data) > MAX_FILE:
        raise ValueError("Oversized local configuration file")
    return data


def _doc(path):
    value = json.loads(_read(path))
    if not isinstance(value, dict):
        raise ValueError("Invalid local metadata")
    return value


def _is_bounded_regular(path):
    try:
        return not path.is_symlink() and path.is_file()
    except OSError:
        return False


def _available(path):
    try:
        return Path(path).is_file() and os.access(path, os.X_OK)
    except OSError:
        return False


def _platform():
    try:
        info = platform.freedesktop_os_release()
    except (OSError, ValueError):
        info = {}
    arch = platform.machine().lower()
    arch = arch if re.fullmatch(r"[a-z0-9_]{1,24}", arch) else "unknown"
    os_id = info.get("ID", "unknown")
    os_id = os_id if re.fullmatch(r"[a-zA-Z0-9_-]{1,24}", os_id) else "unknown"
    version = info.get("VERSION_ID", "")
    version = version if re.fullmatch(r"[0-9][0-9.]{0,15}", version) else "unknown"
    supported = os_id == "ubuntu" and version in ("22.04", "24.04", "26.04") and arch in ("x86_64", "amd64")
    return {"architecture":arch, "os":os_id, "version":version, "supported":supported}


def _resources():
    values = dict.fromkeys(("cpu_percent", "memory_percent", "memory_total_mib", "memory_available_mib",
                            "disk_percent", "disk_total_gib", "disk_free_gib"))
    try:
        values["cpu_percent"] = round(psutil.cpu_percent(interval=.1), 1)
    except (OSError, ValueError, psutil.Error):
        pass
    try:
        memory = psutil.virtual_memory()
        values.update(memory_percent=round(memory.percent, 1), memory_total_mib=round(memory.total/2**20, 1),
                      memory_available_mib=round(memory.available/2**20, 1))
    except (OSError, ValueError, psutil.Error):
        pass
    try:
        disk = psutil.disk_usage("/")
        values.update(disk_percent=round(disk.percent, 1), disk_total_gib=round(disk.total/2**30, 2),
                      disk_free_gib=round(disk.free/2**30, 2))
    except (OSError, ValueError, psutil.Error):
        pass
    return {key:value if value is not None and math.isfinite(value) else None for key,value in values.items()}


def _dependencies():
    mandatory = ("python3", "ip", "systemctl", "ss", "openssl", "wg", "wg-quick", "iptables", "ipsec", "swanctl",
                 "socat", "nginx", "tar", "gzip", "unzip", "xz")
    optional = ("curl", "wget", "jq", "tor", "certbot", "ssh", "tailscale")
    data = [{"name":name, "present":bool(shutil.which(name)), "optional":name in optional}
            for name in (*mandatory,*optional)]
    for name in ("rich", "yaml", "psutil", "cryptography"):
        try:
            present = importlib.util.find_spec(name) is not None
        except (ValueError, ImportError):
            present = False
        data.append({"name":f"python:{name}", "present":present, "optional":False})
    return data


def _cores():
    import kerov
    import kerov_direct
    data = [{"name":name, "present":_available(kerov.core_executable(name)), "optional":name in CORE_OPTIONAL}
            for name in kerov.BINS]
    for name in ("tailscale", "psiphon", "tor", "opera"):
        # Direct assets may be available in the bundle without being deployed.
        path = shutil.which(name) if name in ("tailscale","tor") else kerov_direct.executable(name)
        data.append({"name":name, "present":bool(path and _available(path)), "optional":True})
    return data


def _known_unit(data, filename):
    # Never use an arbitrary metadata-provided service in systemctl.
    name = data.get("name")
    engine = data.get("engine")
    if not isinstance(name, str) or not NAME.fullmatch(name) or name != filename.stem:
        return None
    if not isinstance(engine, str):
        return None
    service = data.get("service")
    if not isinstance(service, str):
        return None
    service = service.removesuffix(".service") + ".service"
    if engine == "ctunnel" and data.get("native_name"):
        import kerov
        native = data.get("native_name")
        if data.get("role") not in ("iran", "foreign", "kharej", "server", "client"):
            return None
        # Older records may store a generated native name but an old template
        # service; only accept exact instances of the local native-name formula.
        valid_names = {kerov._ctunnel_native_name(name, side) for side in ("iran","kharej")}
        if native not in valid_names or service not in (f"ctunnel@{native}.service", f"ctunnel-engine@{native}.service"):
            return None
        return service
    prefix = ENGINE_PREFIXES.get(engine)
    return service if prefix and service == f"kerov-{prefix}-{name}.service" else None


def _config_health(value, etc):
    """Report only a health label; never include contents, paths or exceptions."""
    if value in ("", None):
        return "not recorded"
    if not isinstance(value, str) or len(value) > 1024 or "\x00" in value:
        return "unverified"
    path = Path(value)
    try:
        if not path.is_absolute() or path.resolve() != path or (
                not path.is_relative_to(etc) and
                not re.fullmatch(r"/etc/wireguard/kwg[A-Za-z0-9_-]{1,12}\.conf", value)):
            return "unverified"
        if not path.is_file():
            return "missing"
        if path.stat().st_size == 0:
            return "empty"
        if path.suffix == ".json":
            try:
                _doc(path)
            except ValueError:
                return "invalid"
        return "present"
    except (OSError, ValueError, RuntimeError):
        return "unverified"


def _discover(etc, meta, units_dir, direct):
    configs = {}
    warnings = []
    bad = 0
    files, truncated = _entries(meta, "*.json")
    if truncated:
        warnings.append("Tunnel metadata scan reached its local safety limit.")
    for file in files:
        try:
            data = _doc(file)
            service = _known_unit(data, file)
            if not service:
                bad += 1
                continue
            configs[service] = _config_health(data.get("config"), etc)
        except (OSError, ValueError, TypeError):
            bad += 1
    if bad:
        warnings.append(f"{bad} invalid or unrecognized tunnel metadata record(s).")
    # Include Direct services and locally-owned orphans, but no unrelated units.
    files, truncated = _entries(units_dir, "*.service")
    if truncated:
        warnings.append("Service directory scan reached its local safety limit.")
    for path in files:
        unit = path.name
        if not (NORMAL_UNIT.fullmatch(unit) or DIRECT_UNIT.fullmatch(unit) or unit in MANAGEMENT):
            continue
        if unit in configs:
            continue
        try:
            data = _read(path).decode("utf-8")
        except (OSError, UnicodeError, ValueError):
            continue
        if DIRECT_UNIT.fullmatch(unit) and any(line.startswith("Description=Kerov Direct-MultiTunnel ") for line in data.splitlines()):
            key = unit.removeprefix("kerovdirect-").removesuffix(".service")
            metadata = direct / f"{key}.json"
            # Opera does not use a per-location configuration. Other Direct
            # engines need both metadata and a nonempty configuration.
            try:
                entry = _doc(metadata)
                if entry.get("key") != key:
                    configs[unit] = "unverified"
                elif key.startswith("opera-"):
                    configs[unit] = "present"
                else:
                    configs[unit] = _config_health(str(direct / f"{key}.conf"), direct)
            except FileNotFoundError:
                configs[unit] = "missing"
            except (OSError, ValueError, TypeError):
                configs[unit] = "unverified"
        elif ((NORMAL_UNIT.fullmatch(unit) or unit == "kerov-watchdog.service") and
              any(line.startswith("Description=Kerov Tunnel - ") for line in data.splitlines())):
            configs[unit] = "not recorded"
        elif unit == "kerov-web.service" and "Description=Kerov Tunnel Web Panel" in data.splitlines():
            configs[unit] = "not recorded"
        elif unit in MANAGEMENT and "Description=Kerov TCP and UDP load balancing" in data:
            configs[unit] = "not recorded"
    if len(configs) > MAX_ENTRIES:
        warnings.append("Service report limited to the first 256 discovered units.")
    return dict(sorted(configs.items())[:MAX_ENTRIES]), warnings


def _show(units):
    if not units:
        return {}
    args = ["systemctl", "show", "--no-pager", "--property="+",".join(PROPERTIES), "--", *units]
    try:
        command = subprocess.run(args, text=True, capture_output=True, timeout=SHOW_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    rows = {}
    for block in command.stdout.split("\n\n"):
        fields = dict(line.split("=",1) for line in block.splitlines() if "=" in line)
        if fields.get("Id") in units:
            rows[fields["Id"]] = fields
    return rows


def _uint(value):
    # systemd uses UINT64_MAX when a counter is unavailable.
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,20}", value):
        return None
    number = int(value)
    return number if number < 2**64-1 else None


def _scaled(value, divisor):
    number = _uint(value)
    return round(number/divisor, 2) if number is not None else None


def _reason(status, result, load, code, config):
    if config in ("missing","empty","invalid","unverified"):
        return "Configuration " + config
    if load == "not-found":
        return "Service unit not found"
    if load in ("bad-setting", "error", "masked"):
        return {"bad-setting":"Invalid service unit settings", "error":"Unable to load service unit", "masked":"Service is masked"}[load]
    reasons = {"resources":"Service ran out of resources", "protocol":"Service startup protocol failed",
               "timeout":"Service timed out", "exit-code":"Process exited unsuccessfully",
               "signal":"Process terminated by signal", "core-dump":"Process crashed",
               "watchdog":"Service watchdog expired", "start-limit-hit":"Restart rate limit reached",
               "oom-kill":"Process killed due to memory pressure", "condition":"Start condition not met",
               "exec-condition":"Start condition command failed", "assert":"Start assertion failed",
               "dependency":"Required service or dependency failed", "skipped":"Service was skipped"}
    if result in reasons:
        suffix = f" ({code})" if result in ("exit-code","signal","core-dump") and code is not None else ""
        return reasons[result] + suffix
    return {"active":"Running or active", "inactive":"Stopped or not started", "failed":"Failure reason unavailable",
            "activating":"Starting", "deactivating":"Stopping", "reloading":"Reloading"}.get(status,"Service status unavailable")


def _services(configs):
    fields = _show(configs)
    data = []
    for name, config in configs.items():
        row = fields.get(name, {})
        status = row.get("ActiveState", "")
        status = status if status in STATUS else "unknown"
        result = row.get("Result", "")
        result = result if result in RESULTS else "unknown"
        data.append({"name":name, "status":status, "result":result,
                     "reason":_reason(status,result,row.get("LoadState"),_uint(row.get("ExecMainStatus")),config),
                     "memory_mib":_scaled(row.get("MemoryCurrent"),2**20),
                     "cpu_seconds":_scaled(row.get("CPUUsageNSec"),10**9),
                     "restarts":_uint(row.get("NRestarts")), "config":config})
    return data


def _backups(folders):
    count = {"encrypted_count":0, "legacy_count":0}
    seen = set()
    for folder in folders:
        files, _ = _entries(folder, "*")
        for path in files:
            try:
                if path in seen or not _is_bounded_regular(path) or not path.stat().st_size:
                    continue
                seen.add(path)
                if path.name.endswith(".kerov-backup"):
                    count["encrypted_count"] += 1
                elif path.name.endswith(".tar.gz") and (folder != Path("/root") or path.name.startswith("kerov-backup-")):
                    count["legacy_count"] += 1
            except OSError:
                continue
    return count


def report():
    """Return one bounded local health snapshot; no system or network changes."""
    import kerov
    import kerov_direct
    plat = _platform()
    resources = _resources()
    dependencies = _dependencies()
    cores = _cores()
    configs, warnings = _discover(kerov.KEROV_ETC, kerov.META_DIR, kerov.SYSTEMD_DIR, kerov_direct.ROOT)
    services = _services(configs)
    backups = _backups((kerov.KEROV_ETC/"web/backups", kerov.KEROV_ETC/"backups", Path("/root")))
    if not plat["supported"]:
        warnings.append("Platform is not in the tested Ubuntu AMD64 matrix.")
    for field, threshold, title in (("cpu_percent",85,"CPU"),("memory_percent",85,"RAM"),("disk_percent",90,"root disk")):
        if resources[field] is not None and resources[field] >= threshold:
            warnings.append(f"High {title} usage ({resources[field]:.1f}%).")
    missing = sum(not row["present"] and not row["optional"] for row in dependencies + cores)
    if missing:
        warnings.append(f"{missing} required runtime component(s) not found.")
    if any(row["status"]=="failed" for row in services):
        warnings.append("One or more Kerov services have failed.")
    if any(row["config"] in ("missing","empty","invalid","unverified") for row in services):
        warnings.append("One or more service configurations need review.")
    if configs and all(row["status"]=="unknown" for row in services):
        warnings.append("systemd service status unavailable.")
    if not any(backups.values()):
        warnings.append("No backup archives found in the default local directories.")
    return {"platform":plat, "resources":resources, "dependencies":dependencies, "cores":cores,
            "services":services, "backups":backups, "warnings":warnings}


def _root_owned(path, *, directory=False):
    st = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
        raise ValueError("Resource budgets require root-owned non-linked paths.")


def _modifiable_unit(name, units_dir):
    """A narrow, local ownership check. No management/template/orphan changes."""
    import kerov
    import kerov_direct
    if not isinstance(name,str) or not (NORMAL_UNIT.fullmatch(name) or DIRECT_UNIT.fullmatch(name)):
        raise ValueError("Choose a managed individual tunnel; management and template units are read-only.")
    if os.geteuid() != 0:
        raise ValueError("Root is required to change systemd resource budgets.")
    _root_owned(units_dir, directory=True)
    file = units_dir / name
    _root_owned(file)
    description = _read(file).decode("utf-8")
    if DIRECT_UNIT.fullmatch(name):
        key = name.removeprefix("kerovdirect-").removesuffix(".service")
        record = _doc(kerov_direct.ROOT / (key+".json"))
        if record.get("key") != key or not any(line.startswith(kerov_direct.MARKER) for line in description.splitlines()):
            raise ValueError("Direct service ownership not verified.")
    else:
        verified = False
        for path in _entries(kerov.META_DIR, "*.json")[0]:
            try:
                if _known_unit(_doc(path), path) == name:
                    verified = True
                    break
            except (OSError, ValueError, TypeError):
                continue
        if not verified or not any(line.startswith("Description=Kerov Tunnel - ") for line in description.splitlines()):
            raise ValueError("Tunnel service ownership not verified.")
    return file


def _budget_payload(cpu, memory_mib):
    if cpu is None and memory_mib is None:
        return None
    if cpu is not None and (type(cpu) is not int or not 1 <= cpu <= 100*max(1, os.cpu_count() or 1)):
        raise ValueError("CPU quota must be a positive percentage up to 100 × logical CPU count.")
    if memory_mib is not None and (type(memory_mib) is not int or not 64 <= memory_mib <= psutil.virtual_memory().total//2**20):
        raise ValueError("Memory cap must be at least 64 MiB and no greater than host RAM.")
    lines = [RESOURCE_HEADER, "[Service]\n", "CPUAccounting=yes\n", "MemoryAccounting=yes\n"]
    if cpu is not None:
        lines.append(f"CPUQuota={cpu}%\n")
    if memory_mib is not None:
        lines.append(f"MemoryMax={memory_mib}M\n")
    return "".join(lines).encode()


def _budget_label(name, units_dir):
    path = units_dir/(name+".d")/RESOURCE_NAME
    try:
        # Never display a value from an unrecognized or malformed drop-in.
        data = _read(path).decode("utf-8")
        if not data.startswith(RESOURCE_HEADER):
            return "Unverified"
        cpu = re.findall(r"^CPUQuota=([0-9]{1,10})%$",data,re.M)
        mem = re.findall(r"^MemoryMax=([0-9]{1,10})M$",data,re.M)
        return ("CPU "+(cpu[0]+"%" if len(cpu)==1 else "—")+" · RAM "+
                (mem[0]+" MiB" if len(mem)==1 else "—"))
    except FileNotFoundError:
        return "Not set"
    except (OSError,ValueError,UnicodeError):
        return "Unverified"


def _reload():
    result = subprocess.run(["systemctl", "daemon-reload"], capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise RuntimeError("systemd could not reload resource budgets.")


def set_budget(name, *, cpu=None, memory_mib=None, confirmed=False):
    """Write/remove only Doctor's own drop-in following explicit confirmation.

    Does not start, enable or restart units. Depending on systemd, resource
    settings can apply immediately at reload or when next activated by the
    operator. A restrictive RAM limit can kill a service.
    """
    import kerov
    from kerov_balance import write_atomic
    if confirmed is not True:
        raise ValueError("Confirm the resource budget change first.")
    payload = _budget_payload(cpu, memory_mib)
    _modifiable_unit(name, kerov.SYSTEMD_DIR)
    folder = kerov.SYSTEMD_DIR/(name+".d")
    target = folder/RESOURCE_NAME

    # Refuse to overwrite unknown drop-ins or symlinks. Serialize all Doctor
    # writers using a root-only file in an already installed Kerov directory.
    _root_owned(kerov.KEROV_ETC, directory=True)
    lock = kerov.KEROV_ETC/".doctor-budget.lock"
    fd = os.open(lock, os.O_CREAT|os.O_NOFOLLOW|os.O_RDWR, 0o600)
    with os.fdopen(fd, "wb") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        _root_owned(lock)
        _modifiable_unit(name, kerov.SYSTEMD_DIR)
        created = False
        previous = None
        if folder.exists() or folder.is_symlink():
            _root_owned(folder,directory=True)
        if target.exists() or target.is_symlink():
            _root_owned(target)
            previous = _read(target)
            if not previous.startswith(RESOURCE_HEADER.encode()):
                raise ValueError("Unrecognized drop-in; retained.")
        if payload is None and previous is None:
            return False
        if payload == previous:
            return False
        try:
            if payload is None:
                target.unlink()
            else:
                if not folder.exists():
                    folder.mkdir(mode=0o755)
                    created = True
                write_atomic(target,payload,mode=0o644)
            _reload()
        except (OSError, RuntimeError, subprocess.SubprocessError):
            # Restore previous file contents and refresh only the unit manager.
            if previous is None:
                target.unlink(missing_ok=True)
                if created:
                    with contextlib.suppress(OSError):
                        folder.rmdir()
            else:
                write_atomic(target,previous,mode=0o644)
            with contextlib.suppress(OSError,RuntimeError,subprocess.SubprocessError):
                _reload()
            raise RuntimeError("Resource budget change failed; previous file restored.") from None
        return True


def _table(title, headings):
    import kerov
    table = Table(title=title, title_style=f"bold {kerov.ACCENT}", header_style=kerov.ACCENT,
                  border_style=kerov.DIVIDER, expand=True)
    for heading in headings:
        table.add_column(heading, overflow="fold")
    return table


def _num(value, suffix):
    return "N/A" if value is None else f"{value:g}{suffix}"


def print_report(data):
    import kerov
    con = kerov.console
    plat, resource = data["platform"], data["resources"]
    con.print(Text(f"{plat['os']} {plat['version']}  ·  {plat['architecture']}",
                   style=kerov.OK_C if plat["supported"] else kerov.WARN_C))
    metrics = _table("LOCAL RESOURCE HEALTH", ("Metric", "Current"))
    metrics.add_row("CPU", _num(resource["cpu_percent"],"%"))
    metrics.add_row("RAM", _num(resource["memory_percent"],"%") + " · " +
                    _num(resource["memory_available_mib"]," MiB") + " available")
    metrics.add_row("Root disk", _num(resource["disk_percent"],"%") + " · " +
                    _num(resource["disk_free_gib"]," GiB") + " free")
    con.print(metrics)
    compact = con.width < 76
    headings = ("Service / state and reason", "Resource use") if compact else ("Service / state", "Reason", "RAM", "CPU total", "Restarts")
    services = _table("MANAGED SERVICES", headings)
    if data["services"]:
        for row in data["services"]:
            tone = kerov.OK_C if row["status"]=="active" else kerov.BAD_C if row["status"]=="failed" else kerov.MUTED
            name = Text(row["name"].removesuffix(".service")+"\n"+row["status"],style=tone)
            memory = _num(row["memory_mib"]," MiB")
            cpu = _num(row["cpu_seconds"]," s")
            restarts = _num(row["restarts"],"")
            if compact:
                name.append("\n"+row["reason"],style=kerov.MUTED)
                services.add_row(name, f"RAM {memory}\nCPU {cpu}\nRestarts {restarts}")
            else:
                services.add_row(name,row["reason"],memory,cpu,restarts)
        con.print(services)
    else:
        con.print(Text("No managed units discovered.",style=kerov.MUTED))
    checks = _table("DEPENDENCIES & CORES",("Component","Status"))
    for row in data["dependencies"] + data["cores"]:
        status = "Present" if row["present"] else "Optional / missing" if row["optional"] else "Missing"
        checks.add_row(row["name"],Text(status,style=kerov.OK_C if row["present"] else kerov.MUTED if row["optional"] else kerov.BAD_C))
    con.print(checks)
    backups = data["backups"]
    con.print(Text(f"Local backups: {backups['encrypted_count']} encrypted · {backups['legacy_count']} legacy",style=kerov.MUTED))
    for warning in data["warnings"]:
        con.print(Text("! "+warning,style=kerov.WARN_C))
    con.print(Text("Read-only snapshot. No logs, credentials or outside network probes. CPU total is cumulative; N/A means unavailable.",style=kerov.MUTED))


def _budget_menu():
    import kerov
    data = report()
    names = [row["name"] for row in data["services"]
             if NORMAL_UNIT.fullmatch(row["name"]) or DIRECT_UNIT.fullmatch(row["name"])]
    if not names:
        kerov.console.print(Text("No individual tunnel units found.",style=kerov.WARN_C))
        return
    table = _table("RESOURCE BUDGETS",("No.","Tunnel service","Status / Doctor budget"))
    rows = {row["name"]:row for row in data["services"]}
    for index,name in enumerate(names,1):
        table.add_row(str(index),name,rows[name]["status"]+"\n"+_budget_label(name,kerov.SYSTEMD_DIR))
    kerov.console.print(table)
    selected = kerov.Prompt.ask("Unit number (0 cancels)",choices=["0",*[str(i) for i in range(1,len(names)+1)]],default="0")
    if selected == "0":
        return
    name = names[int(selected)-1]
    action = kerov.Prompt.ask("Set or remove Doctor's budget",choices=["set","remove","cancel"],default="cancel")
    if action == "cancel":
        return
    cpu = memory = None
    if action == "set":
        answer = kerov.Prompt.ask("CPU quota % (100 = 1 logical CPU; blank = unlimited)",default="")
        cpu = int(answer) if answer else None
        answer = kerov.Prompt.ask("Memory max MiB (blank = unlimited)",default="")
        memory = int(answer) if answer else None
        if cpu is None and memory is None:
            raise ValueError("Select a CPU or RAM limit, or choose remove.")
        _budget_payload(cpu,memory)
    kerov.console.print(Text("Warning: quota changes may affect a running service; a tight RAM cap can cause termination. No restart, enable or stop is requested.",style=kerov.WARN_C))
    if not kerov.Confirm.ask(f"Apply resource budget change to {name}?", default=False):
        return
    changed = set_budget(name,cpu=cpu,memory_mib=memory,confirmed=True)
    kerov.console.print(Text("Resource budget updated. No service restart requested." if changed else "No change needed.",style=kerov.OK_C))


def cli_menu():
    import kerov
    while True:
        kerov.render_header()
        kerov._print_cli_options("KEROV DOCTOR",(
            ("1","Health report","Read-only local system and service diagnostics"),
            ("2","Resource budgets","Opt-in per-tunnel CPU and RAM limits"),
            ("0","Back","No changes"),
        ))
        action = kerov.Prompt.ask("Select",choices=["1","2","0"],default="1")
        if action == "0":
            return
        try:
            if action == "1":
                print_report(report())
            elif action == "2":
                _budget_menu()
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError):
            kerov.console.print(Text("Doctor operation could not be completed. Review permissions, the service or the selected budget.",style=kerov.BAD_C))
        kerov.pause()
