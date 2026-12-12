"""Operations and persistent counters for managed Overal-Tun instances."""
from contextlib import closing, contextmanager
from datetime import date, timedelta
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import threading
import time


def certificate(cfg, *, renew=False):
    from kerov_overal import options
    _, _, domain, *_ = options(cfg)
    if not domain:
        raise ValueError("Set the public certificate hostname first.")
    tool = shutil.which("certbot")
    if tool is None:
        raise FileNotFoundError("Install Certbot or use the Kerov offline dependency bundle.")
    config = Path("/etc/letsencrypt/live") / domain
    if not renew and (config / "fullchain.pem").is_file() and (config / "privkey.pem").is_file():
        return f"Certificate exists for {domain}."
    email = cfg.get("overal_acme_email", "")
    if not isinstance(email, str) or not re.fullmatch(r"[A-Za-z0-9._+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}", email):
        raise ValueError("Set an email address for Let's Encrypt.")
    method = cfg.get("overal_acme", "manual")
    command = [tool, "certonly", "--non-interactive", "--agree-tos", "--keep-until-expiring",
               "--preferred-challenges", "http", "--cert-name", domain, "-m", email, "-d", domain]
    if method == "standalone":
        command += ["--standalone"]
    elif method == "webroot":
        path = Path("/var/www/kerov-acme")
        path.mkdir(mode=0o755, parents=True, exist_ok=True)
        command += ["--webroot", "-w", str(path)]
    else:
        raise ValueError("Choose standalone or webroot ACME mode to issue a certificate.")
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    if result.returncode or not (config / "fullchain.pem").is_file() or not (config / "privkey.pem").is_file():
        message = (result.stderr or result.stdout).strip().splitlines()
        raise RuntimeError(f"Certificate for {domain} was not issued. " + (message[-1] if message else "Check Certbot output."))
    timer = subprocess.run(["systemctl", "enable", "--now", "certbot.timer"], capture_output=True, timeout=15)
    suffix = " Renewal timer enabled." if timer.returncode == 0 else " Start the Certbot renewal scheduler on this host."
    return f"Certificate installed for {domain}." + suffix


def cert_revision(cfg):
    name = cfg.get("overal_domain")
    if not name or not re.fullmatch(r"[A-Za-z0-9.-]+", name):
        return None
    try:
        return (Path("/etc/letsencrypt/live") / name.lower() / "fullchain.pem").stat().st_mtime_ns
    except OSError:
        return None


PROFILES = {
    "medium": {"buffer": 16 * 1024 ** 2, "cwnd": 16, "queue": 2000, "gc": 150},
    "turbo": {"buffer": 64 * 1024 ** 2, "cwnd": 32, "queue": 5000, "gc": 250},
    "advanced": {"buffer": 128 * 1024 ** 2, "cwnd": 64, "queue": 10000, "gc": 400},
}


def tune(cfg, side):
    """Apply the selected server-wide profile to the route towards this peer."""
    from kerov_overal import options
    options(cfg)
    name = cfg.get("overal_mode", "advanced")
    profile = PROFILES[name]
    peer_address = cfg.get("foreign_ip") if side == "iran" else cfg["iran_ip"]
    config = Path("/etc/sysctl.d/96-kerov-overal.conf")
    values = {
        "net.core.rmem_max": profile["buffer"],
        "net.core.wmem_max": profile["buffer"],
        "net.ipv4.tcp_rmem": f'4096 131072 {profile["buffer"]}',
        "net.ipv4.tcp_wmem": f'4096 131072 {profile["buffer"]}',
        "net.ipv4.tcp_mtu_probing": 1,
        "net.ipv4.tcp_fastopen": 3,
        "net.core.netdev_max_backlog": profile["queue"],
        "net.core.default_qdisc": "fq",
    }
    # Keep kernel tuning persistent. Route and NIC values belong to the live network.
    from kerov_balance import write_atomic
    from kerov import run_cmd
    available = Path("/proc/sys/net/ipv4/tcp_available_congestion_control")
    congestion = available.read_text().split()
    if "bbr" not in congestion and shutil.which("modprobe"):
        run_cmd(["modprobe", "tcp_bbr"], timeout=8)
        congestion = available.read_text().split()
    if "bbr" in congestion:
        values["net.ipv4.tcp_congestion_control"] = "bbr"
    previous = config.read_bytes() if config.exists() else None
    old = run_cmd(["sysctl", "-n", *values], check=True, timeout=8).stdout.splitlines()
    write_atomic(config, "".join(f"{key} = {value}\n" for key, value in values.items()).encode(), 0o644)
    try:
        run_cmd(["sysctl", "-p", str(config)], check=True, timeout=8)
    except (OSError, subprocess.SubprocessError):
        if previous is None:
            config.unlink(missing_ok=True)
        else:
            write_atomic(config, previous, 0o644)
        run_cmd(["sysctl", "-w", *(f"{key}={value}" for key, value in zip(values, old))], timeout=8)
        raise
    status = [f"Applied {name} network buffers, MTU probing, TCP Fast Open and fq" +
              (" with BBR." if "bbr" in congestion else ".")]
    if not peer_address:
        return " ".join(status)
    peer = str(ipaddress.IPv4Address(peer_address))
    route = json.loads(run_cmd(["ip", "-j", "route", "get", peer], check=True, timeout=8).stdout)[0]
    device = route.get("dev")
    if not device or device == "lo" or not re.fullmatch(r"[a-zA-Z0-9._-]{1,15}", device):
        return " ".join(status)
    checked = run_cmd(["ip", "link", "set", "dev", device, "txqueuelen", str(profile["queue"])], timeout=8)
    if not checked.returncode:
        status.append(f"{device} queue set to {profile['queue']}.")
    existing = json.loads(run_cmd(["ip", "-j", "route", "show", "exact", peer + "/32"], check=True, timeout=8).stdout)
    if all(str(item.get("protocol")) == "187" for item in existing):
        args = ["ip", "route", "replace" if existing else "add", peer + "/32"]
        if route.get("gateway"):
            args.extend(["via", str(ipaddress.IPv4Address(route["gateway"]))])
        args.extend(["dev", device, "proto", "187"])
        if route.get("prefsrc"):
            args.extend(["src", str(ipaddress.IPv4Address(route["prefsrc"]))])
        args.extend(["initcwnd", str(profile["cwnd"]), "initrwnd", str(profile["cwnd"])])
        if not run_cmd(args, timeout=8).returncode:
            status.append(f"Set initial TCP windows for {peer}.")
    available_cpus = os.sched_getaffinity(0)
    mask = sum(1 << cpu for cpu in available_cpus)
    mask_text = f"{mask:x}"
    groups = [mask_text[max(0, end-8):end] for end in range(len(mask_text),0,-8)]
    cpu_mask = ",".join(reversed(groups)) + "\n"
    queues = Path("/sys/class/net") / device / "queues"
    updated = 0
    for pattern in ("rx-*/rps_cpus", "tx-*/xps_cpus"):
        for entry in queues.glob(pattern):
            try:
                entry.write_text(cpu_mask)
                updated += 1
            except OSError:
                continue
    if updated:
        status.append(f"Set RPS/XPS on {updated} available queues.")
    return " ".join(status)


def store_path(name):
    import kerov
    if not kerov.SAFE_NAME_RE.fullmatch(name):
        raise ValueError("Invalid Overal-Tun instance name.")
    parent = kerov.KEROV_ETC / "overal" / "usage"
    parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    return parent / f"{name}.sqlite"


class UsageArchive:
    def __init__(self, cfg):
        self.path = store_path(cfg["name"])
        self.seed = bytes.fromhex(cfg["psk"])
        self.lock = threading.Lock()
        self.previous = {}
        self.day = date.today().isoformat()
        with self.db() as db:
            db.executescript("""
              CREATE TABLE IF NOT EXISTS daily (
                day TEXT, port INTEGER, proto TEXT, received INTEGER DEFAULT 0,
                sent INTEGER DEFAULT 0,
                PRIMARY KEY(day,port,proto)
              );
              CREATE TABLE IF NOT EXISTS clients (
                day TEXT, port INTEGER, hash TEXT,
                PRIMARY KEY(day, port, hash)
              );
              CREATE TABLE IF NOT EXISTS known_clients (
                port INTEGER, hash TEXT, PRIMARY KEY(port, hash)
              );
              INSERT OR IGNORE INTO known_clients(port,hash) SELECT port,hash FROM clients;
            """)
            db.execute("DELETE FROM clients WHERE day < ?", ((date.today()-timedelta(days=35)).isoformat(),))

    @contextmanager
    def db(self):
        with self.lock, closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            yield db

    def observe(self, rows):
        day = date.today().isoformat()
        if day != self.day:
            self.previous.clear()
            self.day = day
        following = {}
        with self.db() as db:
            for row in rows:
                key = row["port"], row["protocol"]
                actual = row["received"], row["sent"]
                prior = self.previous.get(key, (0, 0))
                delta = tuple(value - old if value >= old else value for value, old in zip(actual, prior))
                following[key] = actual
                db.execute("""
                  INSERT INTO daily(day,port,proto,received,sent) VALUES(?,?,?,?,?)
                  ON CONFLICT(day,port,proto) DO UPDATE SET
                    received=received+excluded.received, sent=sent+excluded.sent
                """, (day, *key, *delta))
        self.previous.update(following)

    def connection(self, line):
        match = re.search(r"k[a-f0-9]{20}\.tcp-(\d{1,5})\] get a user connection \[(.+)\]", line)
        if not match:
            return
        port = int(match[1])
        try:
            address = ipaddress.ip_address(match[2].rsplit(":", 1)[0].strip("[]"))
        except ValueError:
            return
        day = date.today().isoformat()
        digest = hmac.new(self.seed, str(address).encode(), hashlib.sha256).hexdigest()
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO known_clients VALUES(?,?)", (port, digest))
            cursor = db.execute("INSERT OR IGNORE INTO clients VALUES(?,?,?)", (day, port, digest))
            if cursor.rowcount:
                db.execute("INSERT OR IGNORE INTO daily(day,port,proto) VALUES(?,?,'tcp')", (day, port))


def report(name):
    path = store_path(name)
    if not path.is_file():
        return []
    today = date.today()
    cutoffs = [today.isoformat(), (today-timedelta(days=6)).isoformat(), (today-timedelta(days=13)).isoformat(), "0000"]
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)) as db:
        rows = []
        for period, cutoff in zip(("today", "7days", "14days", "all"), cutoffs):
            if period == "all":
                counts = dict(db.execute("SELECT port,COUNT(*) FROM known_clients GROUP BY port"))
            else:
                counts = dict(db.execute("SELECT port,COUNT(DISTINCT hash) FROM clients WHERE day >= ? GROUP BY port", (cutoff,)))
            rows.extend(
                dict(period=period, port=port, protocol=proto, received=rx, sent=tx,
                     uniqueIPs=counts.get(port,0) if proto == "tcp" else None)
                for port, proto, rx, tx in db.execute("""
                  SELECT port,proto,SUM(received),SUM(sent) FROM daily
                  WHERE day >= ? GROUP BY port,proto ORDER BY port,proto
                """, (cutoff,))
            )
        return rows


def tail_process(process, archive):
    with process.stdout:
        for line in process.stdout:
            print(line, end="", flush=True)
            try:
                archive.connection(line)
            except sqlite3.Error as error:
                print(f"Overal-Tun user counter: {error}", flush=True)


def studio(tunnel):
    cfg = json.loads(Path(tunnel["config"]).read_text())
    root = Path("/run") / f'kerov-overal-{tunnel["name"]}'
    data = {}
    for key in ("shield.json", "watchdog.json"):
        try:
            source = next(root.glob(f"overal-*/{key}"))
            payload = json.loads(source.read_text())
            if isinstance(payload, dict):
                data[key.split(".")[0]] = payload
        except (StopIteration, OSError, ValueError):
            continue
    try:
        display = display_settings(json.loads(display_path(tunnel["name"]).read_text()))
    except (OSError, ValueError):
        display = dict(enabled=False, multiplier=2.5, floor=0, pingMultiplier=1)
    return {"role":tunnel["role"], "transport":cfg["transport"], "display":display,
            "shieldMode":cfg.get("overal_shield", "off"),
            "ipLock":cfg.get("overal_ip_lock", ""), "profile":cfg.get("overal_mode", "advanced"),
            "certificateHost":cfg.get("overal_domain", ""), "acmeMode":cfg.get("overal_acme", "manual"), "certificatePresent":bool(cert_revision(cfg)),
            **data}


def rotate(cfg):
    import secrets
    from kerov_overal import RAW
    if cfg["transport"] not in RAW:
        raise ValueError("Raw rekey is available with FakeTCP, Raw UDP and Raw ICMP.")
    return {**cfg, "overal_raw_secret":secrets.token_hex(32)}


def display_path(name):
    return store_path(name).with_suffix(".display.json")


def display_settings(data):
    enabled = data.get("enabled")
    if type(enabled) is not bool:
        raise ValueError("Select whether simulated display is enabled.")
    limits = {"multiplier":(0,20), "floor":(0,10000), "pingMultiplier":(0,20)}
    values = {"enabled":enabled}
    for key, (low, high) in limits.items():
        try:
            number = float(data[key])
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError("Enter numeric simulation settings.") from error
        if not low <= number <= high:
            raise ValueError("A simulation setting is out of range.")
        values[key] = number
    return values



def observed_peers(tunnel, cfg):
    """Use a successful proxy registration or an accepted Stealth upgrade."""
    addresses = []
    if cfg["transport"] == "stealth":
        runtime = Path("/run") / f'kerov-overal-{tunnel["name"]}'
        for log in runtime.glob("overal-*/gateway.peers"):
            with log.open("rb") as stream:
                stream.seek(max(0, log.stat().st_size - 65536))
                for line in stream.read(65536).decode(errors="replace").splitlines():
                    if line.startswith("101 "):
                        addresses.append(line[4:].strip())
    elif cfg["transport"] not in ("faketcp", "raw-icmp", "raw-udp"):
        result = subprocess.run(["journalctl", "--no-pager", "-u", tunnel["service"], "-n", "1500", "-o", "cat"],
                                capture_output=True, text=True, timeout=5)
        sessions = {}
        for line in result.stdout.splitlines():
            login = re.search(r"\[([a-f0-9]{16})\] client login info: ip \[(?:[a-z]+://)?([0-9.]+):[0-9]+\]", line)
            if login:
                sessions[login[1]] = login[2]
            registration = re.search(r"\[([a-f0-9]{16})\] new proxy .* type \[\w+\] success$", line)
            if registration and registration[1] in sessions:
                addresses.append(sessions[registration[1]])
    result = []
    for address in reversed(addresses):
        try:
            ip = ipaddress.ip_address(address)
        except ValueError:
            continue
        if isinstance(ip, ipaddress.IPv4Address) and not ip.is_loopback and not ip.is_unspecified and str(ip) not in result:
            result.append(str(ip))
        if len(result) >= 20:
            break
    return result

def studio_action(tunnel, data):
    from kerov_balance import write_atomic
    from kerov_overal import allowed_peers, defaults, options
    cfg = defaults(json.loads(Path(tunnel["config"]).read_text()))
    mode = data.get("mode")
    if mode == "certificate":
        if tunnel["role"] != "iran":
            raise ValueError("Issue the certificate on Iran.")
        return {"message":certificate(cfg, renew=True)}
    if mode == "tune":
        return {"message":tune(cfg, tunnel["role"])}
    if mode == "verify":
        _, _, host, *_ = options(cfg)
        state = studio(tunnel)
        return {"diagnostics":{
            "transport":cfg["transport"], "carrierPort":cfg["tunnel_port"], "service":tunnel["status"],
            "allowedPeers":allowed_peers(cfg), "certificateHost":host,
            "certificateRead":bool(cert_revision(cfg)) if host and tunnel["role"] == "iran" else None,
            "iptables":bool(shutil.which("iptables")), "nginx":bool(shutil.which("nginx")),
            "nfqueueReporting":bool(state.get("shield")),
        }}
    if mode == "probe":
        if tunnel["role"] != "foreign" or cfg["overal_shield"] == "off":
            raise ValueError("Run the live shield probe on Foreign while NFQUEUE is enabled.")
        before = studio(tunnel).get("shield")
        if not before:
            raise RuntimeError("The NFQUEUE service has no live counters.")
        address = str(ipaddress.IPv4Address(cfg["iran_ip"]))
        hostname = cfg["overal_domain"] or "overal.kerov.internal"
        args = ["openssl", "s_client", "-connect", f'{address}:{int(cfg["tunnel_port"])}',
                "-servername", hostname, "-brief"]
        try:
            subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=6)
        except subprocess.TimeoutExpired:
            pass
        time.sleep(.65)
        after = studio(tunnel).get("shield", {})
        return {"probe":{field:max(0,int(after.get(field,0))-int(before.get(field,0)))
                         for field in ("inspected", "fake_sent", "frag_sent")}}
    if mode in ("rekey", "auto-lock", "unlock"):
        from kerov_web import edit_tunnel_configuration
        if mode == "rekey":
            updated = rotate(cfg)
            message = "Raw key changed. Apply the new synchronization link on the peer."
        else:
            if tunnel["role"] != "iran":
                raise ValueError("Change IP Lock on Iran.")
            peers = observed_peers(tunnel, cfg) if mode == "auto-lock" else []
            if mode == "auto-lock" and not peers:
                if cfg.get("foreign_ip"):
                    peers = [str(ipaddress.IPv4Address(cfg["foreign_ip"]))]
                else:
                    raise ValueError("No verified connection has been recorded. Set the Foreign IPv4 address or allowlist.")
            updated = {**cfg, "overal_ip_lock":",".join(peers)}
            message = "IP Lock updated."
        result = edit_tunnel_configuration(tunnel, {"configuration":updated})
        return {"message":message, "link":result.get("link")}
    if mode == "display":
        write_atomic(display_path(cfg["name"]), json.dumps(display_settings(data)).encode())
        return {"message":"Simulated display settings saved."}
    raise ValueError("Select an Overal-Tun Studio action.")


def cli_studio(tunnel):
    import kerov
    options = [
        ("1", "Status and diagnostics", "Show carrier, lock, certificate, shield and watchdog"),
        ("2", "Live NFQUEUE check", "Connect to the configured Iran endpoint and show queue counters"),
        ("3", "Renew or issue certificate", "Run the configured Let's Encrypt setup"),
        ("4", "Apply server speed profile", "Set host network buffers and queue settings"),
        ("5", "Rekey Raw transport", "Produce a synchronization link for the peer"),
        ("6", "Simulated display", "Set the display multipliers and floor"),
        ("7", "Auto IP Lock", "Lock to authenticated or configured peers"),
        ("8", "Disable IP Lock", ""),
        ("0", "Back", ""),
    ]
    kerov._print_cli_options("OVERAL-TUN STUDIO", options)
    action = kerov.Prompt.ask("Action", choices=[row[0] for row in options], default="0")
    if action == "0":
        return
    mode = {"1":"verify","2":"probe","3":"certificate","4":"tune","5":"rekey","6":"display","7":"auto-lock","8":"unlock"}[action]
    data = {"mode":mode}
    if mode in ("certificate", "tune", "rekey", "auto-lock", "unlock") and not kerov.Confirm.ask("Apply this change?", default=False):
        return
    if mode == "display":
        data.update(enabled=kerov.Confirm.ask("Enable simulated display?", default=False),
                    multiplier=kerov.Prompt.ask("Speed multiplier", default="2.5"),
                    floor=kerov.Prompt.ask("Speed floor in Mbps", default="0"),
                    pingMultiplier=kerov.Prompt.ask("Ping multiplier", default="1.0"))
    try:
        result = studio_action(tunnel, data)
        if result.get("link"):
            kerov.print_copyable_link("OVERAL-TUN REKEY", result.pop("link"), "Apply the updated link on the peer.")
        kerov.console.print(kerov.Text(json.dumps({**studio(tunnel), **result}, indent=2)))
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        kerov.console.print(kerov.Text(kerov.operation_error(error), style=kerov.BAD_C))
    kerov.pause()
