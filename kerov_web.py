"""HTTPS management panel for Kerov. The CLI installs and controls its systemd unit."""
import argparse
import base64
from collections import deque
import contextlib
import fcntl
from functools import lru_cache
import gzip
import hashlib
import hmac
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit
from zlib import error as zlib_error

import psutil

import kerov
import kerov_audit
from kerov_health import link_rates
import logging

ROOT = Path(__file__).resolve().parent
STATE = kerov.KEROV_ETC / "web"
UNIT = "kerov-web.service"
PORT = 7777
PASSWORD_PATH = STATE / "login.json"
PASSWORD_RECOVERY_DIR = STATE / "password-recovery"
CERT = STATE / "certificate.pem"
KEY = STATE / "private-key.pem"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/kerov-advanced.css": ("kerov-advanced.css", "text/css; charset=utf-8"),
    "/kerov-hero.webp": ("kerov-hero.webp", "image/webp"),
    "/kerov-node.webp": ("kerov-node.webp", "image/webp"),
    "/kerov-shield.webp": ("kerov-shield.webp", "image/webp"),
    "/kerov-platform.webp": ("kerov-platform.webp", "image/webp"),
    "/kerov-exploded.webp": ("kerov-exploded.webp", "image/webp"),
    "/kerov-router.webp": ("kerov-router.webp", "image/webp"),
    "/kerov-route-draft.webp": ("kerov-route-draft.webp", "image/webp"),
    "/kerov-route-draft-exact.webp": ("kerov-route-draft-exact.webp", "image/webp"),
    "/kerov-tunnel-cutaway-exact.webp": ("kerov-tunnel-cutaway-exact.webp", "image/webp"),
    "/kerov-backend-stack.webp": ("kerov-backend-stack.webp", "image/webp"),
    "/kerov-instrument-floor.webp": ("kerov-instrument-floor.webp", "image/webp"),
    "/kerov-mobile-hero.webp": ("kerov-mobile-hero.webp", "image/webp"),
    "/kerov-mobile-node.webp": ("kerov-mobile-node.webp", "image/webp"),
    "/kerov-mobile-platform.webp": ("kerov-mobile-platform.webp", "image/webp"),
    "/kerov-roster-hero.webp": ("kerov-roster-hero.webp", "image/webp"),
    "/kerov-roster-node.webp": ("kerov-roster-node.webp", "image/webp"),
    "/kerov-roster-platform.webp": ("kerov-roster-platform.webp", "image/webp"),
    "/velvet-grain.png": ("velvet-grain.png", "image/png"),
    "/inter-latin-wght-normal.woff2": ("inter-latin-wght-normal.woff2", "font/woff2"),
    "/cinzel-latin-wght-normal.woff2": ("cinzel-latin-wght-normal.woff2", "font/woff2"),
    "/cormorant-garamond-latin-wght-normal.woff2": ("cormorant-garamond-latin-wght-normal.woff2", "font/woff2"),
    "/bodoni-moda-latin-wght-normal.woff2": ("bodoni-moda-latin-wght-normal.woff2", "font/woff2"),
    "/vazirmatn-arabic-wght-normal.woff2": ("vazirmatn-arabic-wght-normal.woff2", "font/woff2"),
    "/unbounded-latin-wght-normal.woff2": ("unbounded-latin-wght-normal.woff2", "font/woff2"),
    "/NotoSans-Regular.ttf": ("NotoSans-Regular.ttf", "font/ttf"),
    "/NotoSansArabic-Regular.ttf": ("NotoSansArabic-Regular.ttf", "font/ttf"),
}
OPTIONAL_FONT_FILES = {
    "Peyda-Regular.woff2": ("Peyda", 400),
    "Peyda-Medium.woff2": ("Peyda", 500),
    "Peyda-ExtraBold.woff2": ("Peyda Display", 800),
    "YekanBakh-Bold.woff2": ("Yekan Bakh", 700),
    "TrajanPro-Bold.woff2": ("Trajan Pro", 700),
}

FLOWS = {"overal-smart", "balance-auto", "balance-join", "create", "coordinator", "peer", "managed", "speed-peer", "watchdog", "mtu", "tune", "backup", "restore"}
COMMANDS = {"start", "stop", "restart", "delete", "logs", "link", "ping", "config", "ports", "edit", "overal-usage", "overal-studio"}
SESSION_AGE = 8 * 3600
SESSION_COOKIE = "__Host-kerov_session"


def panel_stylesheet(web):
    """Only declare optional fonts that the server operator has installed."""
    stylesheet = (web / "style.css").read_bytes()
    faces = []
    for filename, (family, weight) in OPTIONAL_FONT_FILES.items():
        if (web / filename).is_file():
            faces.append(
                f'@font-face{{font-family:"{family}";font-style:normal;font-display:swap;'
                f'font-weight:{weight};src:url("/{filename}") format("woff2")}}'
            )
    return stylesheet + ("\n" + "\n".join(faces)).encode("utf-8")



def _asset_stamp(path):
    stat = path.stat()
    return (stat.st_ino, stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=40)
def _asset_bytes(web, filename, stamp, optional_fonts):
    # Only public, immutable-for-this-stamp files are eligible. Never compress
    # or cache authenticated JSON, credentials, API results or error messages.
    body = panel_stylesheet(web) if filename == "style.css" else (web / filename).read_bytes()
    compressed = gzip.compress(body, compresslevel=5, mtime=0) if filename.endswith((".css", ".js", ".html")) else None
    return body, compressed, hashlib.sha256(body).hexdigest()


def asset_bytes(web, filename):
    stamp = _asset_stamp(web / filename)
    fonts = tuple(name for name in OPTIONAL_FONT_FILES if (web / name).is_file()) if filename == "style.css" else ()
    return _asset_bytes(web, filename, stamp, fonts)


def accepts_gzip(header):
    for entry in header.lower().split(","):
        name, *params = entry.strip().split(";")
        if name.strip() == "gzip":
            try:
                return all(float(param.split("=", 1)[1]) > 0 for param in params
                           if param.strip().startswith("q="))
            except (ValueError, IndexError):
                return False
    return False


def command(*args, timeout=20):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"{args[0]} exited with status {result.returncode}.")
    return result.stdout


def write_private(path, contents):
    """Replace a config or credential atomically with mode 0600."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(contents)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def hash_password(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 1024 * 1024).hex()


def recovery_cipher():
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        raise ValueError("Install python3-cryptography for encrypted password recovery.") from None
    key = PASSWORD_RECOVERY_DIR / ".key"
    if not key.exists():
        write_private(key, Fernet.generate_key().decode())
    return Fernet(key.read_bytes())


def save_panel_password(settings, password, *, previous=None):
    """Commit the hash after its matching root-only recovery copy is ready."""
    with (STATE / ".password.lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if previous is not None:
            current = json.loads(PASSWORD_PATH.read_text())
            if current.get("salt") != previous.get("salt") or current.get("hash") != previous.get("hash"):
                raise ValueError("The password changed. Sign in again and retry.")
        PASSWORD_RECOVERY_DIR.mkdir(mode=0o700, exist_ok=True)
        PASSWORD_RECOVERY_DIR.chmod(0o700)
        recovery = PASSWORD_RECOVERY_DIR / settings["salt"]
        try:
            sealed = "v1:" + recovery_cipher().encrypt(password.encode()).decode()
        except ValueError as error:
            logging.warning("Recovery disabled: %s", type(error).__name__)
            sealed = None
        if sealed:
            write_private(recovery, sealed)
        try:
            write_private(PASSWORD_PATH, json.dumps(settings))
        except OSError:
            recovery.unlink(missing_ok=True)
            raise
        for stale in PASSWORD_RECOVERY_DIR.glob("[0-9a-f]*"):
            if (not sealed or stale != recovery) and re.fullmatch(r"[0-9a-f]{32}", stale.name):
                with contextlib.suppress(OSError):
                    stale.unlink(missing_ok=True)


def print_panel_login(settings, password):
    authority = f'{host_address(settings["shown"])}:{PORT}'
    kerov.console.print(kerov.Text(f"\nWeb panel: https://{authority}\nUsername: admin\nPassword: {password}"))


def show_panel_password():
    if os.geteuid() != 0:
        raise PermissionError("Run as root: sudo kerov")
    if not PASSWORD_PATH.is_file():
        raise ValueError("Install the web panel first.")
    with (STATE / ".password.lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        settings = json.loads(PASSWORD_PATH.read_text())
        salt = settings.get("salt", "")
        if not re.fullmatch(r"[0-9a-f]{32}", salt):
            raise ValueError("The saved web panel credentials are invalid.")
        try:
            password = (PASSWORD_RECOVERY_DIR / salt).read_text()
        except FileNotFoundError:
            kerov.console.print(kerov.Text(
                "This password was created before password recovery was available. "
                "Select 5 to reset it, or change it in the web settings if you still know it."))
            return
        legacy = not password.startswith("v1:") or len(password) <= 128 and hmac.compare_digest(hash_password(password, bytes.fromhex(salt)), settings["hash"])
        if not legacy:
            try:
                password = recovery_cipher().decrypt(password[3:].encode()).decode()
            except Exception:
                raise ValueError("Password recovery unavailable. Use Reset Password.") from None
        if not hmac.compare_digest(hash_password(password, bytes.fromhex(salt)), settings["hash"]):
            raise ValueError("The saved password cannot be verified. Select 5 to reset it.")
        if legacy:
            with contextlib.suppress(ValueError):
                write_private(PASSWORD_RECOVERY_DIR / salt, "v1:" + recovery_cipher().encrypt(password.encode()).decode())
    print_panel_login(settings, password)


def _wait_panel(bind):
    # Verify the exact interface, real TLS listener and worker startup.
    tls = ssl.create_default_context(cafile=str(CERT))
    for attempt in range(25):
        try:
            with socket.create_connection((bind, PORT), timeout=1) as raw:
                with tls.wrap_socket(raw, server_hostname=bind):
                    return
        except OSError:
            if attempt == 24:
                raise RuntimeError(f"Panel did not bind at {bind}:{PORT}. Check journalctl -u {UNIT}.")
            time.sleep(0.25)


@contextlib.contextmanager
def panel_transaction(active):
    """Keep the old login, TLS and service configuration on a failed setup.

    Stop an active worker before snapshotting, so it cannot change the password
    concurrently. The unit remains root-run and is restarted after rollback.
    """
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    STATE.chmod(0o700)
    unit_path = kerov.SYSTEMD_DIR / UNIT
    with (STATE / ".setup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current_active = kerov.run_cmd(["systemctl", "is-active", UNIT]).stdout.strip() == "active"
        if current_active != active:
            raise ValueError("Panel service state changed. Retry setup.")
        enabled = kerov.run_cmd(["systemctl", "is-enabled", UNIT]).stdout.strip()
        snapshot_complete = retain_snapshot = False
        snapshot = Path(tempfile.mkdtemp(prefix="panel-rollback-", dir=STATE))
        paths = [PASSWORD_PATH, CERT, KEY, unit_path, PASSWORD_RECOVERY_DIR]
        try:
            if active:
                command("systemctl", "stop", UNIT, timeout=40)
            for index, path in enumerate(paths):
                if path.is_dir() and not path.is_symlink():
                    shutil.copytree(path, snapshot / str(index), symlinks=True)
                elif path.exists() or path.is_symlink():
                    shutil.copy2(path, snapshot / str(index), follow_symlinks=False)
            snapshot_complete = True
            yield
        except BaseException as original:
            failed = []
            def attempt(action):
                try:
                    action()
                except Exception:
                    failed.append(True)
            if snapshot_complete:
                if unit_path.exists():
                    attempt(lambda: command("systemctl", "stop", UNIT, timeout=40))
                    if enabled != "enabled":
                        attempt(lambda: command("systemctl", "disable", UNIT))
                for index, path in enumerate(paths):
                    saved = snapshot / str(index)
                    def restore(path=path, saved=saved):
                        if path.is_dir() and not path.is_symlink():
                            shutil.rmtree(path)
                        else:
                            path.unlink(missing_ok=True)
                        if saved.is_dir() and not saved.is_symlink():
                            shutil.copytree(saved, path, symlinks=True)
                        elif saved.exists() or saved.is_symlink():
                            shutil.copy2(saved, path, follow_symlinks=False)
                    attempt(restore)
                attempt(lambda: command("systemctl", "daemon-reload"))
                if enabled == "enabled" and unit_path.exists():
                    attempt(lambda: command("systemctl", "enable", UNIT))
                elif enabled == "enabled-runtime" and unit_path.exists():
                    attempt(lambda: command("systemctl", "enable", "--runtime", UNIT))
            if active:
                attempt(lambda: command("systemctl", "start", UNIT, timeout=40))
            if failed:
                retain_snapshot = True
                raise RuntimeError(f"Panel setup failed and automatic rollback was incomplete. Root-only recovery files retained at {snapshot}.") from original
            raise
        finally:
            if not retain_snapshot:
                shutil.rmtree(snapshot, ignore_errors=True)


def reset_panel_password():
    if os.geteuid() != 0:
        raise PermissionError("Run as root: sudo kerov")
    if not PASSWORD_PATH.is_file():
        raise ValueError("Install the web panel first.")
    active = kerov.run_cmd(["systemctl", "is-active", UNIT]).stdout.strip() == "active"
    with panel_transaction(active):
        previous = json.loads(PASSWORD_PATH.read_text())
        password = secrets.token_urlsafe(24)
        salt = secrets.token_bytes(16)
        updated = {**previous, "salt": salt.hex(), "hash": hash_password(password, salt)}
        save_panel_password(updated, password, previous=previous)
        if active:
            command("systemctl", "start", UNIT, timeout=40)
            _wait_panel(updated["bind"])
    kerov_audit.record(STATE, "admin", "password-change", 200)
    print_panel_login(updated, password)


def host_address(address):
    ip = ipaddress.ip_address(address)
    if (getattr(ip, "scope_id", None) or ip.is_loopback or ip.is_unspecified or ip.is_multicast
            or ip.is_link_local or getattr(ip, "ipv4_mapped", None)):
        raise ValueError("Use a routable address assigned to a server interface.")
    return f"[{ip}]" if ip.version == 6 else str(ip)


def assigned_addresses():
    result = set()
    for name, addresses in psutil.net_if_addrs().items():
        if name.startswith(("lo", "docker", "veth", "br-", "kwg", "kgt")):
            continue
        for address in addresses:
            if address.family in (socket.AF_INET, socket.AF_INET6):
                try:
                    host_address(address.address)
                    result.add(address.address)
                except ValueError:
                    pass
    return sorted(result, key=lambda value: (":" in value, value))


def remove_panel():
    service_path = kerov.SYSTEMD_DIR / UNIT
    if service_path.exists():
        command("systemctl", "disable", "--now", UNIT, timeout=60)
        service_path.unlink()
        command("systemctl", "daemon-reload")
    shutil.rmtree(STATE, ignore_errors=True)


def setup():
    if not all((ROOT / "web" / file).is_file() for file, _ in ASSETS.values()):
        raise ValueError("Panel files are missing. Run kerov-install.sh from the complete archive.")
    addresses = assigned_addresses()
    if not addresses:
        raise ValueError("No suitable IP address was found on this server.")
    active = kerov.run_cmd(["systemctl", "is-active", UNIT]).stdout.strip() == "active"
    previous = json.loads(PASSWORD_PATH.read_text()) if PASSWORD_PATH.exists() else {}
    previous_bind = previous.get("bind")
    detected = kerov.detect_net_info()["ip"]
    bind = kerov.Prompt.ask("Server interface IP", choices=addresses,
                            default=next((a for a in (previous_bind, detected) if a in addresses), addresses[0]))
    shown = kerov.Prompt.ask("Browser IP (use public IP for NAT, otherwise keep default)", default=bind).strip()
    authority = f"{host_address(shown)}:{PORT}"
    if active and (bind != previous_bind or shown != previous.get("shown")):
        raise ValueError("Stop the panel before changing its addresses.")
    if active and not kerov.Confirm.ask("Rotate the administrator password and close active sessions?", default=False):
        kerov.console.print(f"https://{authority}")
        return

    with panel_transaction(active):
        previous = json.loads(PASSWORD_PATH.read_text()) if PASSWORD_PATH.exists() else {}
        if not CERT.exists() or not KEY.exists() or shown != previous.get("shown") or bind != previous.get("bind"):
            with tempfile.TemporaryDirectory(dir=STATE) as work:
                cert, key = Path(work) / "cert", Path(work) / "key"
                names = ",".join(f"IP:{ip}" for ip in dict.fromkeys((shown, bind)))
                command("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "825",
                        "-sha256", "-subj", "/CN=Kerov Tunnel", "-addext", f"subjectAltName={names}",
                        "-keyout", str(key), "-out", str(cert))
                key.chmod(0o600)
                cert.replace(CERT)
                key.replace(KEY)

        password = secrets.token_urlsafe(24)
        salt = secrets.token_bytes(16)
        settings = {"bind": bind, "shown": shown, "salt": salt.hex(), "hash": hash_password(password, salt)}
        save_panel_password(settings, password, previous=previous or None)
        unit_path = kerov.SYSTEMD_DIR / UNIT
        unit_path.write_text(f"""[Unit]
Description=Kerov Tunnel Web Panel
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory={ROOT}
ExecStart=/usr/bin/python3 {ROOT}/kerov_web.py serve
Environment=PYTHONUNBUFFERED=1
UMask=0077
Restart=on-failure
RestartSec=3
TimeoutStopSec=12

[Install]
WantedBy=multi-user.target
""", encoding="utf-8")
        command("systemctl", "daemon-reload")
        command("systemctl", "enable", UNIT)
        command("systemctl", "restart", UNIT, timeout=40)
        _wait_panel(bind)
        fingerprint = command("openssl", "x509", "-in", str(CERT), "-noout", "-sha256", "-fingerprint").strip()
    kerov_audit.record(STATE, "admin", "password-change", 200)
    print_panel_login(settings, password)
    kerov.console.print(fingerprint)
    kerov.console.print("Verify the certificate fingerprint on first access. Permit TCP 7777 in your server firewall if required.")


def access_policy():
    try:
        data = json.loads((STATE/"access.json").read_text())
    except FileNotFoundError:
        return {"revision":"initial","viewers":{},"otp":""}
    if (not isinstance(data,dict) or not isinstance(data.get("viewers"),dict)
            or not isinstance(data.get("revision"),str) or not isinstance(data.get("otp"),str)
            or not re.fullmatch(r"(?:[A-Z2-7]{32})?",data["otp"])
            or any(not isinstance(account, dict) or not isinstance(account.get("otp", ""), str)
                   or not re.fullmatch(r"(?:[A-Z2-7]{32})?", account.get("otp", ""))
                   or name == "admin" or not kerov_audit.ACTOR.fullmatch(name)
                   for name, account in data["viewers"].items())):
        raise ValueError("Invalid panel access file.")
    return data


def otp_value(secret, counter):
    raw = hmac.digest(base64.b32decode(secret),counter.to_bytes(8,"big"),"sha1")
    offset = raw[-1]&15
    return f"{(int.from_bytes(raw[offset:offset+4],'big')&0x7fffffff)%1000000:06}"


def otp_step(secret, value, now):
    if not isinstance(value,str) or not re.fullmatch("[0-9]{6}",value):
        return None
    step = int(now)//30
    return next((i for i in (step,step-1,step+1) if i>=0 and hmac.compare_digest(otp_value(secret,i),value)),None)


def account_otp(policy, username):
    return policy["otp"] if username == "admin" else policy["viewers"].get(username, {}).get("otp", "")


def consume_otp(policy, username, step, *, previous_policy=None):
    """Consume a TOTP counter across processes and restarts. Caller holds the
    access lock so concurrent policy changes cannot invalidate this decision.
    Store only a one-way fingerprint bound to account and OTP key, not the key.
    During enrollment retain old credentials' counters until policy commits.
    """
    if step is None:
        return False
    secret = account_otp(policy, username)
    if not secret:
        return False
    path = STATE / "otp-replay.json"
    try:
        replay = json.loads(path.read_text())
    except FileNotFoundError:
        replay = {}
    if not isinstance(replay, dict) or any(
            not re.fullmatch(r"[a-f0-9]{64}", key) or type(value) is not int or value < 0
            for key, value in replay.items()):
        raise ValueError("Invalid panel two-factor replay state.")

    def fingerprint(name, key):
        return hashlib.sha256((name + ":" + key).encode("ascii")).hexdigest()

    def active_keys(data):
        return {fingerprint(name, key) for name in ("admin", *data["viewers"])
                if (key := account_otp(data, name))}

    current = active_keys(policy)
    if previous_policy is not None:
        current.update(active_keys(previous_policy))
    replay = {key: value for key, value in replay.items() if key in current}
    key = fingerprint(username, secret)
    if step <= replay.get(key, -1):
        return False
    replay[key] = step
    write_private(path, json.dumps(replay))
    return True


def account_scope(choice,names):
    if choice=="*":
        return "*"
    if choice=="-":
        return []
    selected=sorted(set(part.strip() for part in choice.split(",")))
    if any(not kerov.SAFE_NAME_RE.fullmatch(n) or n not in names for n in selected):
        raise ValueError("Unknown tunnel. No permissions changed.")
    return selected


def scoped_response(identity,path,payload):
    scope=identity.get("scope",[])
    allowed=None if scope=="*" else set(scope) if isinstance(scope,list) else set()
    def visible(row):
        return allowed is None or row.get("name") in allowed
    if path in ("/api/timeline","/api/notices"):
        return dict(payload,events=[row for row in payload["events"] if visible(row)])
    keys=("name","engine","transport","status","throughput","traffic")
    metrics=dict(payload["metrics"])
    if allowed is not None:
        metrics.pop("host",None)
    return dict(metrics=metrics,server_time=payload.get("server_time"),tunnels=[{k:r[k] for k in keys if k in r}
                                          for r in payload["tunnels"] if visible(r)])


def scope_settings(change=None):
    policy=access_policy()
    names=sorted({row["name"] for row in kerov.list_tunnels()})
    if change is None:
        return dict(revision=policy["revision"],names=names,adminOtpEnabled=bool(policy["otp"]),users=[
            dict(name=name,role=user.get("role","viewer"),scope=user.get("scope","*"),otpEnabled=bool(user.get("otp")))
            for name,user in sorted(policy["viewers"].items())])
    name=change.get("name")
    requested=change.get("scope")
    if not isinstance(name,str) or name not in policy["viewers"]:
        raise ValueError("Unknown account.")
    if requested!="*":
        if not isinstance(requested,list) or any(not isinstance(t,str) or t not in names for t in requested):
            raise ValueError("Review the tunnel list before saving.")
        requested=sorted(set(requested))
    with (STATE/".access.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if policy["revision"]!=change.get("revision") or policy["revision"]!=access_policy()["revision"]:
            raise APIError(409,"Account permissions changed. Reload settings.")
        policy["viewers"][name]["scope"]=requested
        policy["revision"]=secrets.token_hex(16)
        write_private(STATE/"access.json",json.dumps(policy))
    return {"ok":True}


def access_menu():
    if not PASSWORD_PATH.is_file():
        raise ValueError("Set up the panel first.")
    policy = access_policy()
    revision = policy["revision"]
    viewers = policy["viewers"]
    kerov.console.print(kerov.Text("Accounts: "+(", ".join(n+" ("+viewers[n].get("role","viewer")+", TOTP "+("ON" if viewers[n].get("otp") else "OFF")+")" for n in sorted(viewers)) or "none")))
    kerov.console.print("Administrator TOTP: "+("ON" if policy["otp"] else "OFF"))
    kerov._print_cli_options("PANEL ACCESS", (
        ("1","Add or reset viewer","Overview and statistics only"),
        ("2","Remove account",""),("3","Set up admin TOTP","Authenticator app"),
        ("4","Disable admin TOTP","Root recovery"),("5","Add or reset operator","Start, stop or restart permitted tunnels"),("6","Tunnel permissions","Restrict a viewer or operator by tunnel name"),
        ("7","Set up account TOTP","Viewer or operator authenticator"),("8","Disable account TOTP","Root recovery"),("0","Back","")))
    action=kerov.Prompt.ask("Action",choices=list("012345678"),default="0")
    password = None
    enrolled = None
    name = None
    if action=="0":
        return
    if action in ("1","2","5","6","7","8"):
        name=kerov.Prompt.ask("Account username").strip()
        if not re.fullmatch("[a-z][a-z0-9_-]{2,31}",name) or name=="admin":
            raise ValueError("Use 3–32 lowercase letters, numbers, dashes or underscores, starting with a letter. admin is reserved.")
        if action in ("6","7","8") and name not in viewers:
            raise ValueError("Unknown account.")
        if action in ("1","5","6"):
            names=sorted({row["name"] for row in kerov.list_tunnels()})
            current=viewers[name].get("scope","*") if name in viewers else []
            kerov.console.print(kerov.Text("Available: "+(", ".join(names) or "none")))
            choice=kerov.Prompt.ask("Allowed tunnels (comma-separated names, * all incl. future, - none)",
                       default=current if current=="*" else ",".join(current) or "-").strip()
            scope=account_scope(choice,names)
            kerov.console.print(kerov.Text("Access for "+name+": "+("ALL" if scope=="*" else ", ".join(scope) or "NONE")))
            if action=="6":
                viewers[name]["scope"]=scope
        if action in ("1","5"):
            if name not in viewers and len(viewers)>=32:
                raise ValueError("Remove an unused account first.")
            password=secrets.token_urlsafe(20)
            salt=secrets.token_bytes(16)
            viewers[name]=dict(scope=scope,role="operator" if action=="5" else "viewer",salt=salt.hex(),
                               hash=hash_password(password,salt),otp=viewers.get(name,{}).get("otp",""))
        elif action=="2" and viewers.pop(name,None) is None:
            raise ValueError("Unknown account.")
    if action in ("3", "7"):
        secret=base64.b32encode(secrets.token_bytes(20)).decode()
        kerov.console.print(kerov.Text("Add this private key in an authenticator (time based, SHA1, 6 digits, 30 seconds):"))
        kerov.console.print(kerov.Text(secret))
        code=kerov.Prompt.ask("Verify six-digit code", password=True).strip()
        step=otp_step(secret,code,time.time())
        if step is None:
            raise ValueError("Verification failed. Settings unchanged. Check both clocks.")
        account = "admin" if action == "3" else name
        if account == "admin":
            policy["otp"]=secret
        else:
            viewers[account]["otp"]=secret
        enrolled=(account,step)
    elif action == "4":
        policy["otp"]=""
    elif action == "8":
        viewers[name]["otp"]=""
    if not kerov.Confirm.ask("Save access changes and sign out all browser sessions?",default=False):
        return
    with (STATE/".access.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        previous_policy = access_policy()
        if previous_policy["revision"]!=revision:
            raise ValueError("Access settings changed. Retry.")
        policy["revision"]=secrets.token_hex(16)
        if enrolled and not consume_otp(policy, *enrolled, previous_policy=previous_policy):
            raise ValueError("That authentication code was already used. Retry enrollment.")
        write_private(STATE/"access.json",json.dumps(policy))
    kerov_audit.record(STATE, "admin", "account-change", 200)
    if password:
        kerov.console.print(kerov.Text("Account password (shown once): "+password))
    kerov.console.print("Access changes saved.")


def cli_menu():
    while _web_panel_action():
        pass


def _web_panel_action():
    kerov._print_cli_options("WEB PANEL", (
        ("1", "Install / Start Web Panel", "HTTPS on server IP, port 7777"),
        ("2", "Stop Web Panel", ""),
        ("3", "Remove Web Panel Service", ""),
        ("4", "Show Web Panel Password", "Root console only"),
        ("5", "Reset Web Panel Password", "Generate a new password"),
        ("6", "Users & two-factor login", "Viewers, operators and per-account TOTP"),
        ("0", "Back", ""),
    ))
    action = kerov.Prompt.ask("Select", choices=["0", "1", "2", "3", "4", "5","6"], default="0")
    try:
        if action == "1":
            setup()
        elif action == "2":
            command("systemctl", "disable", "--now", UNIT, timeout=60)
            kerov.console.print("Web panel stopped.")
        elif action == "3" and kerov.Confirm.ask("Remove the web service and its login settings?", default=False):
            remove_panel()
            kerov.console.print("Web panel removed.")
        elif action == "4":
            show_panel_password()
        elif action == "5" and kerov.Confirm.ask("Reset the password and sign out panel sessions?", default=False):
            reset_panel_password()
        elif action == "6":
            access_menu()
    except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as error:
        kerov.console.print(kerov.Text(f"Web panel: {kerov.operation_error(error)}", style=kerov.BAD_C))
    if action != "0":
        kerov.pause()
    return action != "0"


def finite_json(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: finite_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [finite_json(item) for item in value]
    return value


def metadata_history():
    return finite_json(kerov.read_history())


def peer_address(tunnel):
    try:
        cfg = kerov.decode_link(tunnel.get("sync_link", ""), "kerov")
        side = tunnel["role"]
        if side not in ("iran", "foreign"):
            side = "iran" if (side == "server") == (cfg["direction"] == "reverse") else "foreign"
        remote = "foreign" if side == "iran" else "iran"
        fields = (f"{remote}_tun_ip", f"{remote}_wg_ip", f"ct_{remote}_tun", f"{remote}_ip")
        for field in fields:
            if cfg.get(field):
                return str(ipaddress.ip_address(cfg[field]))
    except (ValueError, TypeError, KeyError, zlib_error, AttributeError):
        pass
    return ""


class TrafficLedger:
    """Keep observed per-interface traffic across panel restarts."""
    def __init__(self, path):
        self.path = path
        self.last = {}
        self.dirty = False
        self.saved_at = time.monotonic()
        try:
            self.data = json.loads(path.read_text())
            if not isinstance(self.data, dict):
                self.data = {}
            else:
                self.data = {name: row for name, row in self.data.items()
                             if isinstance(row, dict) and isinstance(row.get("day"), str)
                             and isinstance(row.get("month"), str)
                             and all(isinstance(row.get(period), list) and len(row[period]) == 2
                                     and all(type(value) is int and value >= 0 for value in row[period])
                                     for period in ("today", "thisMonth", "total"))}
        except (OSError, ValueError):
            self.data = {}

    def begin_sample(self):
        previous, self.last = self.last, {}
        return previous

    def track(self, name, device, counters, previous, stamp):
        day = time.strftime("%Y-%m-%d", stamp)
        month = day[:7]
        record = self.data.get(name)
        if device and counters:
            current = (counters.bytes_recv, counters.bytes_sent)
            self.last[name] = (device, current)
            old_device, old = previous.get(name, ("", None))
            delta = [max(0, new - old_value) for new, old_value in zip(current, old)] if device == old_device else [0, 0]
            if record is None:
                record = self.data[name] = {"day": day, "month": month, "today": [0, 0],
                                            "thisMonth": [0, 0], "total": [0, 0]}
                self.dirty = True
            if record["day"] != day:
                record.update(day=day, today=[0, 0])
                self.dirty = True
            if record["month"] != month:
                record.update(month=month, thisMonth=[0, 0])
                self.dirty = True
            if any(delta):
                for key in ("today", "thisMonth", "total"):
                    record[key] = [a + b for a, b in zip(record[key], delta)]
                self.dirty = True
        if not record:
            return None
        return {"today": record["today"] if record["day"] == day else [0, 0],
                "thisMonth": record["thisMonth"] if record["month"] == month else [0, 0],
                "total": record["total"]}

    def save(self, *, flush=False):
        if self.dirty and (flush or time.monotonic() - self.saved_at >= 30):
            write_private(self.path, json.dumps(self.data, separators=(",", ":")))
            self.dirty = False
            self.saved_at = time.monotonic()


class Monitor:
    def __init__(self):
        self.lock = threading.Lock()
        self.metrics = {}
        self.tunnels = []
        self.stop = threading.Event()
        self.traffic = TrafficLedger(STATE / "tunnel-traffic.json")
        self.tunnel_traffic = kerov.TunnelTraffic()
        self.speed_eligibility = {}
        self.events = deque(maxlen=80)
        self.series = deque(maxlen=1440)
        self.states = {}
        self.minute_count = 0
        self.minute_totals = [0.0]*4
        self.daily = {}
        self.saved_minute = None
        self.archive_ok = True
        self.archive = STATE / "statistics-v3.json"
        self.restore_stats()

    def restore_stats(self):
        import math
        try:
            payload=json.loads(self.archive.read_text())
            now=int(time.time())
            def valid(row):
                return all(isinstance(row[k],(float,int)) and math.isfinite(row[k]) and row[k]>=0
                           for k in ("sample","rx","tx","cpu","ram"))
            samples=[r for r in payload["samples"] if valid(r) and now-86400<r["sample"]<=now]
            events=[r for r in payload["events"] if isinstance(r["name"],str) and
                    isinstance(r["status"],str) and 0<=r["at"]<=now]
            daily={r["sample"]:r for r in payload["daily"] if valid(r) and
                   isinstance(r["count"],int) and r["count"]>0 and now-400*86400<r["sample"]<=now}
            if samples:
                count=int(payload["count"])
                totals=payload["totals"]
                if count<1 or len(totals)!=4 or not all(math.isfinite(x) for x in totals):
                    raise ValueError()
                self.minute_count,self.minute_totals=count,totals
            self.daily=daily
            self.series.extend(samples)
            self.events.extend(events[:80])
            if samples and samples[-1]["sample"]>=now-120:
                for event in self.events:
                    self.states.setdefault(event["name"],event["status"])
        except FileNotFoundError:
            pass
        except (ValueError,KeyError,TypeError,OSError,OverflowError):
            self.archive_ok=False
            logging.warning("Could not restore statistics. Starting a new series.")

    def save_stats(self,force=False):
        with self.lock:
            if not self.series:
                return
            minute=self.series[-1]["sample"]
            if not force and minute==self.saved_minute:
                return
            payload=json.dumps(dict(samples=list(self.series),events=list(self.events),
                count=self.minute_count,totals=self.minute_totals,daily=list(self.daily.values())),
                separators=(",",":"),allow_nan=False)
        try:
            write_private(self.archive,payload)
        except OSError:
            logging.warning("Statistics archive unavailable")
            self.archive_ok=False
        else:
            self.archive_ok=True
        self.saved_minute=minute

    def collect(self, metrics, rows):
        at = int(metrics["sample"])
        new = {row["name"]:row["status"] for row in rows}
        for name,status in new.items():
            previous=self.states.get(name)
            if previous != status and (previous is not None or status=="failed"):
                self.events.appendleft(dict(at=at,name=name,before=previous,status=status))
        for name,previous in self.states.items():
            if name not in new and previous!="removed":
                self.events.appendleft(dict(at=at,name=name,before=previous,status="removed"))
        self.states = new
        minute=at//60*60
        if self.series and minute < self.series[-1]["sample"]:
            return
        while self.series and self.series[0]["sample"]<=minute-86400:
            self.series.popleft()
        day=at//86400*86400
        if day not in self.daily:
            self.daily={d:r for d,r in self.daily.items() if d>day-400*86400}
            self.daily[day]=dict(sample=day,count=0,rx=0.,tx=0.,cpu=0.,ram=0.)
        bucket=self.daily[day]
        bucket["count"]+=1
        if not self.series or self.series[-1]["sample"] != minute:
            self.series.append({"sample":minute})
            self.minute_totals=[0.0]*4
            self.minute_count=0
        self.minute_count+=1
        for i,key in enumerate(("rx","tx","cpu","ram")):
            bucket[key]+=metrics[key]
            self.minute_totals[i]+=metrics[key]
            self.series[-1][key]=round(self.minute_totals[i]/self.minute_count,3)

    def timeline(self):
        with self.lock:
            daily=[dict(sample=d,count=r["count"],**{k:round(r[k]/r["count"],4)
                    for k in ("cpu","ram","rx","tx")}) for d,r in sorted(self.daily.items())]
            return {"samples":[dict(row) for row in self.series],"events":list(self.events),
                    "daily":daily,"persistent":self.archive_ok}


    def speed_available(self, tunnel):
        if tunnel["status"] != "active":
            return False
        name = tunnel["name"]
        try:
            stat_result = Path(tunnel.get("config") or "").stat() if tunnel.get("config") else None
        except OSError:
            stat_result = None
        stamp = (tunnel.get("sync_link"), tunnel["engine"], tunnel["transport"], tunnel["role"],
                 tunnel.get("config"), stat_result.st_mtime_ns if stat_result else None)
        if name not in self.speed_eligibility or self.speed_eligibility[name][0] != stamp:
            self.speed_eligibility[name] = (stamp, kerov._managed_bench_eligible(tunnel))
        return self.speed_eligibility[name][1]

    def run(self):
        previous = {}
        sampled = time.monotonic()
        last_error = -60
        while not self.stop.wait(2):
            try:
                now = time.monotonic()
                current = kerov.network_counters()
                rates = {name: kerov.traffic_rate(previous.get(name), values, now - sampled)
                         for name, values in current.items() if name != "lo"}
                previous, sampled = current, now
                network = link_rates(rates)
                rx = sum(value[0] for value in network)
                tx = sum(value[1] for value in network)
                memory, disk = psutil.virtual_memory(), psutil.disk_usage("/")
                congestion = Path("/proc/sys/net/ipv4/tcp_congestion_control")
                bbr = congestion.read_text().strip() == "bbr" if congestion.is_file() else None
                metrics = {"bbr": bbr, "cpu": psutil.cpu_percent(), "ram": memory.percent, "disk": disk.percent,
                           "memory": [memory.used, memory.total], "storage": [disk.used, disk.total],
                           "rx": rx, "tx": tx, "uptime": int(time.time() - psutil.boot_time()),
                           "host": socket.gethostname(), "sample": time.time()}
                tunnel_rows = []
                previously_seen = self.traffic.begin_sample()
                stamp = time.localtime()
                tunnels = kerov.list_tunnels(include_retired=True, traffic=True)
                self.speed_eligibility = {row["name"]: self.speed_eligibility[row["name"]] for row in tunnels
                                          if row["status"] == "active" and row["name"] in self.speed_eligibility}
                tunnel_samples = self.tunnel_traffic.sample(tunnels, current)
                for item in tunnels:
                    row = {key: item.get(key, "") for key in (
                        "name", "engine", "transport", "direction", "role", "endpoint", "status")}
                    source, counters, throughput = tunnel_samples.get(row["name"], ("", None, None))
                    kind = "tcp" if source.startswith("tcp:") else "service" if source.startswith("service:") else "interface"
                    row.update(device=source if kind == "interface" else "", throughput=throughput,
                               trafficSource=kind if source else "", peer=peer_address(item),
                               speedTest=self.speed_available(item),
                               traffic=self.traffic.track(row["name"], source, counters,
                                                          previously_seen, stamp))
                    tunnel_rows.append(row)
                with self.lock:
                    self.collect(metrics,tunnel_rows)
                    self.metrics, self.tunnels = metrics, tunnel_rows
                self.save_stats()
                self.traffic.save()
            except (OSError, RuntimeError, TypeError, KeyError, ValueError, AttributeError, subprocess.SubprocessError) as error:
                if time.monotonic()-last_error >= 60:
                    logging.warning("Panel sampling failed (%s)", type(error).__name__)
                    last_error = time.monotonic()
                continue
        with contextlib.suppress(OSError):
            self.save_stats(force=True)
            self.traffic.save(flush=True)

    def notices(self):
        with self.lock:
            return {"events":list(self.events)}

    def snapshot(self):
        with self.lock:
            return {"metrics": self.metrics, "tunnels": self.tunnels, "server_time": time.time()}


class Job:
    def __init__(self, flow, owner, payload=None, settings=None, tunnel=None, audit_actor="anonymous"):
        self.audit_actor = audit_actor
        self.id = secrets.token_urlsafe(16)
        self.owner = owner
        self.lock = threading.Lock()
        self.events = []
        self.sequence = 0
        self.pending = False
        self.finished = False
        self.flow = flow
        self.created = time.monotonic()
        self.touched = self.created
        self.cancelling = False
        worker = "kerov_web_worker.py" if payload is None else "kerov_web_form.py"
        args = [sys.executable, str(ROOT / worker), flow]
        if settings is not None or tunnel is not None:
            args.append(json.dumps(settings))
        if tunnel is not None:
            args.append(tunnel)
        self.process = subprocess.Popen(args,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                        text=True, encoding="utf-8", errors="replace", start_new_session=True)
        if payload is not None:
            try:
                self.process.stdin.write(json.dumps(payload, ensure_ascii=True) + "\n")
                self.process.stdin.close()
            except (OSError, ValueError):
                self.process.kill()
                self.process.wait()
                raise
        threading.Thread(target=self.read, daemon=True).start()
        if flow == "provision":
            deadline = threading.Timer(90, self.cancel)
            deadline.daemon = True
            deadline.start()

    def append(self, item):
        self.sequence += 1
        item["seq"] = self.sequence
        self.events.append(item)
        if len(self.events) > 1600:
            # Keep a resumable board and current wizard state for browser reloads.
            snapshot = {}
            for event in self.events[:-400]:
                kind = event["type"]
                if kind == "board":
                    snapshot = {key: value for key, value in snapshot.items()
                                if not (isinstance(key, tuple) and key[0] == "progress")}
                if kind in {"board", "stage", "note", "diagnostics", "options",
                            "prompt", "accepted", "results", "speed-peer-ready", "deployed"}:
                    snapshot[kind] = event
                elif kind == "progress":
                    snapshot[(kind, event["index"])] = event
                elif kind in ("link", "download"):
                    snapshot[(kind, event["seq"])] = event
            self.events = sorted(snapshot.values(), key=lambda event:event["seq"]) + self.events[-400:]

    def read(self):
        for line in self.process.stdout:
            try:
                item = json.loads(line)
                if not isinstance(item, dict):
                    continue
            except ValueError:
                continue
            with self.lock:
                if item.get("type") == "prompt":
                    self.pending = True
                    self.touched = time.monotonic()
                self.append(item)
        result = self.process.wait()
        with self.lock:
            self.finished = True
            self.pending = False
            self.append({"type": "done", "code": result})
            cancelled = self.cancelling
        if self.flow in kerov_audit.WORKFLOWS:
            kerov_audit.record(STATE, self.audit_actor, "workflow-" + self.flow + "-finished",
                               200 if result == 0 else 500, outcome="cancelled" if cancelled else None)

    def answer(self, value):
        with self.lock:
            if self.finished or not self.pending:
                raise ValueError("The workflow is not waiting for input.")
            try:
                self.process.stdin.write(json.dumps(value, ensure_ascii=True) + "\n")
                self.process.stdin.flush()
            except OSError as error:
                raise ValueError("The workflow has already stopped.") from error
            self.pending = False
            self.touched = time.monotonic()
            self.append({"type": "accepted"})

    def cancel(self):
        with self.lock:
            if self.finished or self.cancelling:
                return
            self.cancelling = True
            with contextlib.suppress(ProcessLookupError):
                os.kill(self.process.pid, signal.SIGINT)
        threading.Thread(target=self.reap, daemon=True).start()

    def reap(self):
        try:
            self.process.wait(timeout=7)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(self.process.pid, signal.SIGKILL)

    def snapshot(self, after):
        with self.lock:
            return {"id": self.id, "events": [event for event in self.events if event["seq"] > after],
                    "finished": self.finished}


class Panel(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, handler, settings):
        if ":" in address[0]:
            self.address_family = socket.AF_INET6
        super().__init__(address, handler)
        self.settings = settings
        self.authorities = {f"{host_address(settings[key])}:{PORT}" for key in ("bind", "shown")}
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.minimum_version = ssl.TLSVersion.TLSv1_2
        self.tls.load_cert_chain(CERT, KEY)
        self.monitor = Monitor()
        self.lock = threading.Lock()
        self.operations = threading.Lock()
        self.sessions = {}
        self.identities = {}
        self.jobs = {}
        self.attempts = {}
        self.reconnections = threading.BoundedSemaphore(24)
        self.password_slots = threading.BoundedSemaphore(2)
        self.form_slots = threading.BoundedSemaphore(2)

    def process_request(self, request, address):
        if self.reconnections.acquire(blocking=False):
            try:
                super().process_request(request, address)
            except BaseException:
                self.reconnections.release()
                raise
        else:
            self.shutdown_request(request)

    def process_request_thread(self, request, address):
        try:
            request.settimeout(8)
            with self.tls.wrap_socket(request, server_side=True) as secured:
                super().process_request_thread(secured, address)
        except (OSError, ssl.SSLError):
            request.close()
        finally:
            self.reconnections.release()

    def verify_password(self, address, password, message, status, viewer=None):
        now = time.monotonic()
        with self.lock:
            self.attempts = {k: v for k, v in self.attempts.items() if now - v[0] < 60}
            began, count = self.attempts.get(address, (now, 0))
            if count >= 8 or (len(self.attempts) >= 1024 and address not in self.attempts):
                raise APIError(429, "Too many attempts. Try again in a minute.")
            self.attempts[address] = (began, count + 1)
            settings = self.settings if viewer is None else viewer
        if not isinstance(password, str) or len(password) > 128:
            raise APIError(status, message)
        digest = self.password_digest(password, bytes.fromhex(settings["salt"]))
        if not hmac.compare_digest(digest, settings["hash"]):
            raise APIError(status, message)
        return settings

    def password_digest(self, password, salt):
        if not self.password_slots.acquire(blocking=False):
            raise APIError(429, "Try again in a moment.")
        try:
            return hash_password(password, salt)
        finally:
            self.password_slots.release()

    def sign_in(self, address, payload):
        policy = access_policy()
        username=payload.get("username")
        viewer = policy["viewers"].get(username) if isinstance(username,str) else None
        password = payload.get("password") if username=="admin" or viewer else None
        error="Invalid credentials or authentication code."
        settings = self.verify_password(address,password,error,401,viewer)
        secret = account_otp(policy, username)
        step = otp_step(secret,payload.get("otp"),time.time()) if secret else None
        session = secrets.token_urlsafe(32)
        with self.lock:
            with (STATE/".access.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                current = access_policy()
                if (viewer is None and self.settings is not settings) or policy != current:
                    raise APIError(401,error)
                if secret and not consume_otp(current, username, step):
                    raise APIError(401,error)
            now = time.monotonic()
            self.attempts.pop(address, None)
            self.sessions = {k: v for k, v in self.sessions.items() if v > now}
            if len(self.sessions) >= 128:
                self.sessions.pop(next(iter(self.sessions)))
            self.sessions[session] = now + SESSION_AGE
            self.identities={key:v for key,v in self.identities.items() if key in self.sessions}
            self.identities[session]=(username,policy["revision"])
        return session

    def change_password(self, address, session, payload):
        current = payload.get("currentPassword")
        new = payload.get("newPassword")
        if (not isinstance(new, str) or not 12 <= len(new) <= 128 or not new.strip()
                or any(ord(char) < 32 or 127 <= ord(char) < 160 for char in new)):
            raise APIError(400, "Use a new password between 12 and 128 characters.")
        if payload.get("confirmation") != new:
            raise APIError(400, "The new passwords do not match.")
        settings = self.verify_password(address, current, "The current password is incorrect.", 400)
        if current == new:
            raise APIError(400, "Choose a password different from the current one.")

        salt = secrets.token_bytes(16)
        updated = {**settings, "salt": salt.hex(), "hash": self.password_digest(new, salt)}
        token = secrets.token_urlsafe(32)
        with self.lock:
            expires = self.sessions.get(session, 0)
            if self.settings is not settings or expires <= time.monotonic():
                raise APIError(401, "Sign in to continue.")
            save_panel_password(updated, new, previous=settings)
            self.settings = updated
            self.sessions = {token: expires}
            self.identities = {token:self.identities[session]}
            self.attempts.pop(address, None)
            for job in self.jobs.values():
                if job.owner == session:
                    job.owner = token
        return token

    def authenticated(self, session):
        with self.lock:
            return (session in self.sessions and self.sessions[session] > time.monotonic()
                    and self.identities[session][1]==access_policy()["revision"])

    def identity(self,session):
        with self.lock:
            user=self.identities.get(session,(None,None))[0]
            if not user or self.sessions.get(session,0)<=time.monotonic():
                raise APIError(401,"Sign in to continue.")
            policy=access_policy()
            if policy["revision"] != self.identities[session][1]:
                raise APIError(401,"Sign in to continue.")
            role="admin" if user=="admin" else "viewer"
            if role=="viewer" and policy["viewers"].get(user,{}).get("role")=="operator":
                role="operator"
            identity = {"username":user,"role":role,"scope":policy["viewers"].get(user,{}).get("scope","*"),"viewer":user!="admin","version":kerov.KEROV_VERSION}
            if role == "admin":
                # Display existing limits only; no authentication policy is altered.
                identity.update(session_max_age=SESSION_AGE, audit_recent_limit=kerov_audit.MAX_EVENTS,
                                audit_bytes_per_file=kerov_audit.MAX_BYTES)
            return identity

    def start_job(self, flow, owner, payload=None, settings=None, tunnel=None):
        with self.operations, self.lock:
            self.jobs = {k: job for k, job in self.jobs.items()
                         if not job.finished or time.monotonic() - job.created < 4 * 3600}
            if any(not job.finished for job in self.jobs.values()):
                raise APIError(409, "A workflow is already active on this server.")
            if len(self.jobs) >= 32:
                self.jobs.pop(next(iter(self.jobs)))
            job = Job(flow, owner, payload, settings, tunnel,
                      audit_actor=self.identities.get(owner, ("anonymous",))[0])
            self.jobs[job.id] = job
            return job.id

    def inspect_form(self, data):
        if not self.form_slots.acquire(blocking=False):
            raise APIError(429, "The settings form is busy. Try again in a moment.")
        try:
            result = subprocess.run([sys.executable, str(ROOT / "kerov_web_form.py"), "inspect"],
                                    input=json.dumps(data), capture_output=True, text=True, timeout=8)
            schema = json.loads(result.stdout)
            if result.returncode:
                raise ValueError(schema.get("error", "Unable to load transport settings."))
            return schema
        finally:
            self.form_slots.release()

    def get_job(self, job_id, owner):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or job.owner != owner:
                raise APIError(404, "Workflow not found.")
            return job

    def service_actions(self):
        now = time.monotonic()
        with self.lock:
            for job in self.jobs.values():
                if now - job.created > 4 * 3600 or (job.pending and now - job.touched > 1800):
                    job.cancel()

    def shutdown_jobs(self):
        self.monitor.stop.set()
        with self.lock:
            for job in self.jobs.values():
                job.cancel()


class APIError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def safe_tunnel(name):
    if not isinstance(name, str) or not kerov.SAFE_NAME_RE.fullmatch(name):
        raise ValueError("Invalid tunnel name.")
    tunnel = next((item for item in kerov.list_tunnels(include_retired=True) if item["name"] == name), None)
    if not tunnel:
        raise APIError(404, "Tunnel not found.")
    if not re.fullmatch(r"(?:kerov-[A-Za-z0-9_-]+|ctunnel(?:-engine)?@[A-Za-z0-9_-]+)(?:\.service)?", tunnel["service"]):
        raise ValueError("Unexpected managed service name.")
    if tunnel.get("native_name") and not kerov.SAFE_NAME_RE.fullmatch(tunnel["native_name"]):
        raise ValueError("Unexpected C-Tunnel name.")
    return tunnel


def tunnel_logs(tunnel):
    units = [tunnel["service"]]
    if tunnel["engine"] == "ctunnel" and tunnel.get("native_name"):
        name = tunnel["native_name"]
        units = [f"ctunnel@{name}.service", f"ctunnel-engine@{name}.service"]
    args = [arg for unit in units for arg in ("-u", unit)]
    return command("journalctl", *args, "-n", "500", "--no-pager", "-o", "short-iso")[-160000:]


def tunnel_config(tunnel):
    path = Path(tunnel["config"])
    allowed = [kerov.KEROV_ETC.resolve(), Path("/etc/wireguard")]
    resolved = path.resolve()
    if (path.is_symlink() or resolved.is_relative_to(STATE.resolve())
            or not any(resolved.is_relative_to(root) for root in allowed)):
        raise ValueError("This configuration is managed through the CLI.")
    return path


CONFIG_NUMBERS = {
    "mtu": (576, 9216), "heartbeat_sec": (1, 600), "idle_timeout_sec": (1, 86400),
    "connection_pool": (1, 1024), "retry_interval": (1, 3600), "dial_timeout": (1, 3600),
    "ct_mtu": (0, 9216), "ct_rate": (0, 100_000), "ct_quota": (0, 100_000),
}


def validate_config_edit(original, proposed, *, field=""):
    if original == proposed and type(original) is type(proposed):
        return
    if type(original) is not type(proposed):
        raise ValueError("Preserve the existing configuration types.")
    if isinstance(original, dict) and original.keys() == proposed.keys():
        for key in original:
            validate_config_edit(original[key], proposed[key], field=key)
        return
    if isinstance(original, list) and len(original) == len(proposed):
        for old, new in zip(original, proposed):
            validate_config_edit(old, new, field=field)
        return
    if type(proposed) is int and field in CONFIG_NUMBERS:
        low, high = CONFIG_NUMBERS[field]
        if low <= proposed <= high:
            return
    raise ValueError(f"'{field or 'configuration structure'}' requires the CLI editor.")


def configure_tunnel(tunnel, data, server):
    path = tunnel_config(tunnel)
    editable = (not kerov.is_balance_route(tunnel) and path.suffix == ".json"
                and tunnel["engine"] in ("brokennode", "dagger", "ctunnel"))
    if "text" not in data:
        return {"text": path.read_text()[:60000], "editable": editable}
    if not editable or not isinstance(data["text"], str):
        raise APIError(400, "Use the CLI to edit this engine's native configuration.")
    proposed = json.loads(data["text"])
    with server.operations:
        with server.lock:
            if any(not job.finished for job in server.jobs.values()):
                raise APIError(409, "Finish or cancel the active workflow first.")
        previous = path.read_text()
        validate_config_edit(json.loads(previous), proposed)
        if tunnel["engine"] == "ctunnel" and tunnel.get("native_name"):
            kerov.deploy_ctunnel(proposed, tunnel["role"], kerov.encode_link("kerov", proposed), update=True)
        else:
            write_private(path, json.dumps(proposed, indent=2))
            try:
                command("systemctl", "restart", tunnel["service"], timeout=65)
            except (OSError, RuntimeError, subprocess.TimeoutExpired):
                write_private(path, previous)
                with contextlib.suppress(OSError, RuntimeError, subprocess.TimeoutExpired):
                    command("systemctl", "restart", tunnel["service"], timeout=65)
                raise
    return {"ok": True}


def editable_forwards(tunnel):
    import kerov_balance as balance
    cfg = kerov.decode_link(tunnel.get("sync_link", ""), "kerov")
    owner = {r["name"] for r in balance.settings("entry").get("routes", [])}
    if kerov.is_balance_route(tunnel) or cfg.get("group_member") or tunnel["name"] in owner:
        raise ValueError("Edit the public port on the Load Balancing page for a group member.")
    if tunnel["engine"] not in {"ctunnel", "brokennode", "backhaul", "dagger", "paqet", "tailscale", "rakhsh", "overal"}:
        raise ValueError("Public port editing is unavailable for this engine.")
    if not balance.local_forward_side(tunnel, cfg):
        raise ValueError("Open the tunnel on the entry server to edit its public port.")
    mappings = balance.configured_forwards(kerov, tunnel)
    if not mappings:
        raise ValueError("No editable forwards were found in this tunnel.")
    return cfg, mappings


def rewrite_forward_text(engine, previous, old, new):
    def specs_replacement(match):
        spec = match[1]
        previous_port, equals, target = spec.partition("=")
        if previous_port != str(old):
            return match[0]
        if not equals:
            target = str(old)
        return f'"{new}={target}"'
    if engine == "backhaul":
        return re.sub(r"(?m)^(\s*mapping\s*=\s*\[)([^\]]*)(\])",
                      lambda match: match[1] + re.sub(r'"([0-9]+(?:=[0-9]+)?)"', specs_replacement, match[2])
                      + match[3], previous)
    if engine == "brokennode":
        config = json.loads(previous)
        changed = []
        for item in config["ports"]:
            if re.fullmatch(rf"{old}(?:/(?:tcp|udp|both))?", item):
                item = f"{new}={item}"
            else:
                item = re.sub(rf"^{old}(?==)", str(new), item)
            changed.append(item)
        config["ports"] = changed
        return json.dumps(config, indent=2)
    config = json.loads(previous) if engine == "dagger" else kerov.yaml.safe_load(previous)
    if engine == "dagger":
        mappings = [item for listener in config.get("listeners", []) for item in listener.get("maps", [])]
        field = "bind"
    else:
        mappings = config.get("forward", [])
        field = "listen"
    for item in mappings:
        host, _, number = item[field].rpartition(":")
        if number == str(old):
            item[field] = f"{host}:{new}"
    return json.dumps(config, indent=2) if engine == "dagger" else kerov.yaml.safe_dump(config, sort_keys=False)


def edit_tunnel_port(tunnel, data):
    import kerov_balance as balance
    cfg, mappings = editable_forwards(tunnel)
    if "newPort" not in data:
        return {"ports": mappings}
    old, new = balance.port(data.get("oldPort")), balance.port(data["newPort"])
    changed = [p for p in mappings if p["bind"] == old]
    if not changed:
        raise ValueError("Refresh the tunnel and select an existing public port.")
    if old == new:
        return {"ports": mappings}
    if new == PORT or new in (cfg.get("tunnel_port"), cfg.get("ct_port"), cfg.get("carrier_port")):
        raise ValueError("Choose a port different from the panel and carrier port.")
    protocols = {proto for row in changed for proto in balance.mapping_protocols(row)}
    if tunnel["engine"] == "ctunnel":
        protocols = {"tcp", "udp"}
    if any(p["bind"] == new and protocols.intersection(balance.mapping_protocols(p)) for p in mappings):
        raise ValueError("A forward in this tunnel already uses the new port.")
    kerov._check_added_listeners([(proto, new) for proto in protocols])
    if tunnel["engine"] in ("tailscale", "rakhsh", "overal"):
        next_mappings = [{**p, "bind":new} if p["bind"] == old else p for p in mappings]
        result = edit_tunnel_configuration(tunnel, {"configuration":{**cfg, "ports":next_mappings}})
        return {"ports":next_mappings, "changed":result.get("changed", False)}
    path = tunnel_config(tunnel)
    previous = path.read_text()
    native = tunnel["engine"] == "ctunnel"
    active = tunnel["status"] == "active"
    if native and not active:
        raise ValueError("Start this C-Tunnel instance before changing its public port.")
    next_mappings = [{**p, "bind":new} if p["bind"] == old else p for p in mappings]
    updated = {**cfg, "ports":next_mappings}
    if native:
        original = json.loads(previous)
        updated = {**original, "ports":next_mappings}
        side = tunnel["role"]
        command("systemctl", "stop", tunnel["service"], timeout=65)
        try:
            kerov.deploy_ctunnel(updated, side, kerov.encode_link("kerov", updated), update=True)
            command("systemctl", "is-active", "--quiet", tunnel["service"])
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            try:
                kerov.deploy_ctunnel(original, side, kerov.encode_link("kerov", original), update=True)
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as repair:
                raise RuntimeError(f"Could not restore the old C-Tunnel configuration: {repair}") from error
            raise
    else:
        text = rewrite_forward_text(tunnel["engine"], previous, old, new)
        if text == previous:
            raise ValueError("Could not locate this forward in the installed configuration.")
        metadata = kerov.META_DIR / f'{tunnel["name"]}.json'
        original_meta = metadata.read_text()
        meta = {**json.loads(original_meta), "sync_link":kerov.encode_link("kerov", updated)}
        write_private(path, text)
        try:
            if active:
                command("systemctl", "restart", tunnel["service"], timeout=65)
                command("systemctl", "is-active", "--quiet", tunnel["service"])
            write_private(metadata, json.dumps(meta, indent=2))
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            write_private(path, previous)
            if active:
                try:
                    command("systemctl", "restart", tunnel["service"], timeout=65)
                except (OSError, RuntimeError, subprocess.SubprocessError) as repair:
                    raise RuntimeError(f"Original port restored in configuration. Restart the tunnel: {repair}") from error
            raise
    return {"ports":next_mappings, "changed":True}


def tunnel_edit_original(tunnel):
    from kerov_balance import settings
    if kerov.is_balance_route(tunnel) or any(r["name"] == tunnel["name"] for r in settings("entry").get("routes", [])):
        raise ValueError("Use Edit group and members for a managed balancing route.")
    from kerov_web_worker import safe_link
    cfg = safe_link(tunnel.get("sync_link", ""), "kerov")
    if tunnel["engine"] == "overal":
        from kerov_overal import defaults
        cfg = defaults(cfg)
    if cfg.get("group_member"):
        raise ValueError("This tunnel uses group-specific forwarding. Edit it through Load Balancing.")
    if cfg["name"] != tunnel["name"] or cfg["engine"] != tunnel["engine"]:
        raise ValueError("The saved link does not match this tunnel.")
    side = tunnel["role"]
    if side not in ("iran", "foreign"):
        side = "iran" if (side == "server") == (cfg["direction"] == "reverse") else "foreign"
    return cfg, side


def validate_tunnel_update(original, proposed):
    from kerov_web_worker import validate_tunnel
    from kerov_web_form import ENGINES, transports
    if not isinstance(proposed, dict) or not isinstance(proposed.get("ports", []), list):
        raise ValueError("Enter a JSON tunnel configuration.")
    for field in ("name", "engine", "direction", "balance_local", "group_member", "passkey"):
        if proposed.get(field) != original.get(field):
            raise ValueError(f"This edit must preserve {field}.")
    if set(proposed) - original.keys():
        raise ValueError("Use the fields in the existing configuration.")
    if {"name", "engine", "direction", "transport"} - proposed.keys():
        raise ValueError("The required tunnel fields are missing.")
    if len(proposed.get("ports", [])) > 50:
        raise ValueError("At most 50 forwarding rules are allowed.")

    def check_value(value, prior):
        if value == prior:
            return
        if isinstance(value, dict):
            old = prior if isinstance(prior, dict) else {}
            for name, item in value.items():
                if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", name):
                    raise ValueError("Invalid configuration field.")
                check_value(item, old.get(name))
        elif isinstance(value, (list, tuple)):
            old = prior if isinstance(prior, (list,tuple)) else ()
            if len(value) > 100:
                raise ValueError("Too many items in the tunnel configuration.")
            for index, item in enumerate(value):
                check_value(item, old[index] if index < len(old) else None)
        elif isinstance(value, str):
            if not re.fullmatch(r"[a-zA-Z0-9_:/@+.=,%*\[\] -]{0,1024}", value):
                raise ValueError("An edited field contains unsupported characters.")
        elif type(value) is int:
            if not 0 <= value <= 2**31 - 1:
                raise ValueError("A tunnel setting is out of range.")
        elif type(value) is not bool:
            raise ValueError("Use text, integers, switches or lists in the tunnel configuration.")

    check_value(proposed, original)
    for field in ("wg_port","socks_port","api_port","tunnel_port","carrier_port"):
        if field in proposed and (type(proposed[field]) is not int or not 1 <= proposed[field] <= 65535):
            raise ValueError(f"{field} must be an integer port.")
    for field in ("mtu","ct_index","ct_port","ct_lanes","ct_mtu","ct_padding","ct_rate","ct_quota","ct_vni","ct_tunnel_id","ct_backup_port"):
        if field in proposed and type(proposed[field]) is not int:
            raise ValueError(f"{field} must be an integer.")
    for mapping in proposed.get("ports", []):
        if not isinstance(mapping, dict) or type(mapping.get("bind")) is not int or type(mapping.get("target")) is not int:
            raise ValueError("Enter integer ports in every forwarding rule.")
    cfg = validate_tunnel(proposed)
    engine, direction, transport = cfg["engine"], cfg["direction"], cfg["transport"]
    if engine in ENGINES.get(direction, ()):
        if transport not in dict(transports(engine, direction)):
            if transport != original["transport"]:
                raise ValueError("This transport is unavailable for the current engine and direction.")
    elif transport != original["transport"]:
        raise ValueError("This transport is unavailable for the current engine and direction.")
    return cfg


def apply_tunnel_config(tunnel, side, cfg):
    engine = tunnel["engine"]
    link = kerov.encode_link("kerov", cfg)
    if engine == "tailscale":
        from kerov_tailscale import deploy
        service = deploy(cfg, update=True)
        command("systemctl", "start", service, timeout=25)
        return service
    if engine == "overal":
        from kerov_overal import deploy
        return deploy(cfg, side, link, update=True)
    if engine == "rakhsh":
        from kerov_rakhsh import deploy
        return deploy(cfg, side, link)
    if engine == "ctunnel":
        return kerov.deploy_ctunnel(cfg, side, link, update=True)
    if engine in {"brokennode", "dagger", "backhaul", "paqet"}:
        return getattr(kerov, f"deploy_{engine}")(cfg, side, link, checked=True, replace_existing=True)
    if engine in kerov.ADDED_ENGINES:
        return kerov.deploy_added_engine(cfg, side, link)
    if engine == "kerov-udp":
        return kerov.deploy_kerov_udp(cfg, side, link, replace_existing=True)
    if engine == "gretap-ipsec":
        service = kerov.deploy_gretap_ipsec(cfg, side, link, replace_existing=True)
        command("systemctl","start",service,timeout=60)
        return service
    raise ValueError("Editing is unavailable for this tunnel engine.")


def tunnel_edit_response(cfg, side, **extra):
    from kerov_web_form import ENGINES, transports
    engine, direction = cfg["engine"], cfg["direction"]
    options = [item[0] for item in transports(engine, direction)] if engine in ENGINES.get(direction, ()) else []
    if cfg["transport"] not in options:
        options.insert(0, cfg["transport"])
    return {"configuration":cfg, "side":side, "transports":options, **extra}


def edit_tunnel_configuration(tunnel, data):
    cfg, side = tunnel_edit_original(tunnel)
    if not data:
        return tunnel_edit_response(cfg, side)
    from kerov_web_worker import safe_link
    if "link" in data:
        if tunnel["engine"] == "tailscale":
            raise ValueError("Edit this Tailscale forward on its entry server. No sync link is required.")
        proposed = safe_link(data["link"], "kerov")
    elif "configuration" in data:
        proposed = data["configuration"]
    else:
        raise ValueError("Enter a configuration or an updated synchronization link.")
    updated = validate_tunnel_update(cfg, proposed)
    if tunnel["engine"] == "tailscale":
        from kerov_tailscale import configuration
        updated = configuration(updated)
    if cfg == updated:
        return tunnel_edit_response(cfg, side, changed=False)
    if tunnel["status"] != "active":
        raise ValueError("Start the tunnel before applying an updated configuration.")
    # Old generated service files are still in place while stopping, so
    # their exact interface and forwarding rules can be torn down.
    command("systemctl", "stop", tunnel["service"], timeout=65)
    try:
        service = apply_tunnel_config(tunnel, side, updated)
        command("systemctl", "is-active", "--quiet", service)
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        try:
            service = apply_tunnel_config(tunnel, side, cfg)
            command("systemctl", "is-active", "--quiet", service)
        except (OSError, RuntimeError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as repair:
            raise RuntimeError(f"Failed to restore the original tunnel: {repair}") from error
        raise
    return tunnel_edit_response(updated, side, changed=True, link=kerov.encode_link("kerov",updated))


def tunnel_action(name, action, data, server):
    if action not in COMMANDS:
        raise APIError(404, "Unknown tunnel action.")
    tunnel = safe_tunnel(name)
    if action == "overal-usage":
        from kerov_overal import usage
        from kerov_overal_ops import report
        live = usage(tunnel)
        return {"rows":live, "history":report(tunnel["name"])}
    if action == "overal-studio":
        if tunnel["engine"] != "overal":
            raise ValueError("This operation is available for Overal-Tun.")
        from kerov_overal_ops import studio, studio_action
        if not data:
            return studio(tunnel)
        with server.operations:
            with server.lock:
                if any(not job.finished for job in server.jobs.values()):
                    raise APIError(409, "Finish or cancel the active workflow first.")
            return {**studio_action(tunnel, data), **studio(safe_tunnel(name))}
    if action == "logs":
        return {"text": tunnel_logs(tunnel)}
    if action == "link":
        if tunnel["engine"] == "tailscale":
            return {"text": "", "tailnet": True}
        return {"text": tunnel.get("sync_link", "")}
    if action == "config":
        return configure_tunnel(tunnel, data, server)
    if action == "ports" and not data:
        return edit_tunnel_port(tunnel, data)
    if action == "edit" and not data:
        return edit_tunnel_configuration(tunnel, data)
    if action == "ping":
        peer = peer_address(tunnel)
        if not peer:
            raise APIError(400, "Peer IP unavailable for this tunnel.")
        result = subprocess.run(["ping", "-n", "-c", "3", "-W", "1", peer], capture_output=True,
                                text=True, timeout=8, env={**os.environ, "LC_ALL": "C"})
        output = result.stdout or result.stderr
        rtt = re.search(r"= [\d.]+/([\d.]+)/[\d.]+/[\d.]+ ms", output)
        loss = re.search(r"([\d.]+)% packet loss", output)
        return {"text": output, "latency": float(rtt[1]) if rtt else None,
                "loss": float(loss[1]) if loss else None}
    with server.operations:
        with server.lock:
            if any(not job.finished for job in server.jobs.values()):
                raise APIError(409, "Finish or cancel the active workflow first.")
        tunnel = safe_tunnel(name)
        if action == "ports":
            return edit_tunnel_port(tunnel, data)
        if action == "edit":
            return edit_tunnel_configuration(tunnel, data)
        if action == "delete":
            if data.get("confirm") != name:
                raise ValueError("Enter the exact tunnel name to delete it.")
            kerov._cleanup_tunnel(tunnel)
            command("systemctl", "daemon-reload")
        elif tunnel["engine"] == "ctunnel" and tunnel.get("native_name"):
            native = {"start": "up", "stop": "down", "restart": "restart"}[action]
            command(kerov.BINS["ctunnel"], native, tunnel["native_name"], timeout=65)
        elif tunnel["engine"] == kerov.RETIRED_PRIVATE_IP_ENGINE:
            raise APIError(400, "Retired tunnels can only be removed.")
        else:
            command("systemctl", action, tunnel["service"], timeout=65)
    return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    server_version = "Kerov"
    sys_version = ""

    def log_message(self, *args):
        pass

    def reply(self, status, body, content_type="application/json; charset=utf-8", cookie=None, attachment=None, *, asset=None):
        self.audit_status = status
        if isinstance(body, dict) or isinstance(body, list):
            body = json.dumps(finite_json(body), ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        if status != 304:
            self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "private, no-cache" if asset and asset[0] else "no-store")
        if asset:
            etag, encoding, varies = asset
            if etag:
                self.send_header("ETag", etag)
            if encoding:
                self.send_header("Content-Encoding", encoding)
            if varies:
                self.send_header("Vary", "Accept-Encoding")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        if attachment:
            self.send_header("Content-Disposition", f'attachment; filename="{attachment}"')
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def reply_asset(self, filename, content_type):
        body, compressed, digest = asset_bytes(ROOT / "web", filename)
        encoding = "gzip" if compressed is not None and accepts_gzip(self.headers.get("Accept-Encoding", "")) else None
        # The HTML entry remains no-store so deployments cannot retain an old
        # shell. Revalidate every other asset using a representation-specific tag.
        etag = None if filename == "index.html" else f'"{digest}{"-gzip" if encoding else ""}"'
        if etag and (etag in [v.strip() for v in self.headers.get("If-None-Match", "").split(",")] or self.headers.get("If-None-Match") == "*"):
            self.reply(304, b"", content_type, asset=(etag, None, compressed is not None))
        else:
            self.reply(200, compressed if encoding else body, content_type,
                       asset=(etag, encoding, compressed is not None))

    def session(self):
        morsels = cookies.SimpleCookie()
        with contextlib.suppress(cookies.CookieError):
            morsels.load(self.headers.get("Cookie", ""))
        return morsels[SESSION_COOKIE].value if SESSION_COOKIE in morsels else ""

    def body(self):
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            raise APIError(415, "Send a JSON request.")
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise APIError(400, "Invalid request size.") from None
        if not 0 < size <= 100_000:
            raise APIError(413, "Request size is outside the allowed range.")
        value = json.loads(self.rfile.read(size))
        if not isinstance(value, dict):
            raise ValueError("Expected a JSON object.")
        return value

    def handle_route(self, write=False):
        self.audit_actor = "anonymous"
        self.audit_action = "unknown-request" if write else None
        self.audit_status = 500
        try:
            host = self.headers.get("Host", "").lower()
            if host not in self.server.authorities:
                raise APIError(421, "Use the panel IP address printed by the installer.")
            path = urlsplit(self.path).path
            self.audit_action = kerov_audit.action_for(path, write)
            if not write and path in ASSETS:
                filename, content_type = ASSETS[path]
                self.reply_asset(filename, content_type)
                return
            if not write and path[1:] in OPTIONAL_FONT_FILES:
                font = ROOT / "web" / path[1:]
                if not font.is_file():
                    raise APIError(404, "Font not installed.")
                self.reply_asset(font.name, "font/woff2")
                return
            if write and (self.headers.get("Origin") != f"https://{host}" or
                          self.headers.get("X-Kerov-Request") != "1"):
                raise APIError(403, "Cross-origin request rejected.")
            session = self.session()
            if write and path == "/api/login":
                payload = self.body()
                username = payload.get("username")
                if isinstance(username, str) and (username == "admin" or username in access_policy()["viewers"]):
                    self.audit_actor = username
                token = self.server.sign_in(self.client_address[0], payload)
                self.reply(200, {"ok": True, **self.server.identity(token)}, cookie=f"{SESSION_COOKIE}={token}; Secure; HttpOnly; SameSite=Strict; Path=/")
                return
            if not self.server.authenticated(session):
                raise APIError(401, "Sign in to continue.")
            identity = self.server.identity(session)
            self.audit_actor = identity["username"]
            if identity["viewer"]:
                if not write and path in ("/api/snapshot","/api/timeline","/api/notices"):
                    monitor=self.server.monitor
                    payload={"/api/snapshot":monitor.snapshot,"/api/timeline":monitor.timeline,"/api/notices":monitor.notices}[path]()
                    self.reply(200,scoped_response(identity,path,payload))
                    return
                match=re.fullmatch(r"/api/tunnel/([A-Za-z0-9_-]{1,32})/(start|stop|restart)",path)
                scope=identity.get("scope",[])
                operation=(write and identity["role"]=="operator" and match and
                           (scope=="*" or isinstance(scope,list) and match[1] in scope))
                if not (operation or (not write and path in ("/api/session","/api/timeline")) or (write and path=="/api/logout")):
                    raise APIError(403,"This account cannot perform that operation.")
            if write and path == "/api/settings/password":
                token = self.server.change_password(self.client_address[0], session, self.body())
                self.reply(200, {"ok": True}, cookie=f"{SESSION_COOKIE}={token}; Secure; HttpOnly; SameSite=Strict; Path=/")
                return
            if write and path == "/api/logout":
                with self.server.lock:
                    self.server.sessions.pop(session, None)
                    self.server.identities.pop(session,None)
                    for job in self.server.jobs.values():
                        if job.owner == session:
                            job.cancel()
                self.reply(200, {"ok": True}, cookie=f"{SESSION_COOKIE}=; Max-Age=0; Secure; HttpOnly; SameSite=Strict; Path=/")
                return
            if not write and (match := re.fullmatch(r"/api/backup/([0-9]{8}-[0-9]{6}-[0-9]{6}\.tar\.gz)", path)):
                filename = match[1]
                backup = STATE / "backups" / filename
                if not backup.is_file() or backup.is_symlink() or not backup.with_suffix(".sig").is_file():
                    raise APIError(404, "Backup not found.")
                self.reply(200, backup.read_bytes(), "application/gzip", attachment=filename)
                return
            data = self.body() if write else {}
            self.reply(200, self.api(path, urlsplit(self.path).query, session, data, write))
        except APIError as error:
            self.reply(error.status, {"error": str(error)})
        except (ValueError, KeyError, TypeError, RecursionError) as error:
            self.reply(400, {"error": str(error)})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except (TimeoutError, subprocess.TimeoutExpired) as error:
            self.reply(504, {"error": kerov.operation_error(error)})
        except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
            self.reply(500, {"error": kerov.operation_error(error)})
        finally:
            kerov_audit.record(STATE, self.audit_actor, self.audit_action, self.audit_status)

    def api(self, path, query, session, data, write):
        if not write and path in ("/api/audit", "/api/doctor"):
            if self.server.identity(session)["role"] != "admin":
                raise APIError(403, "This account cannot perform that operation.")
            if path == "/api/audit":
                return kerov_audit.recent(STATE)
            import kerov_doctor
            return kerov_doctor.report()
        if path == "/api/direct-multitunnel":
            import kerov_direct
            if write:
                with self.server.operations:
                    return kerov_direct.action(data)
            return kerov_direct.status()
        if path == "/api/tailscale":
            import kerov_tailscale as tailscale
            if not write:
                return tailscale.status()
            with self.server.operations:
                if data.get("action") == "setup":
                    return tailscale.setup()
                if data.get("action") == "forward":
                    with self.server.lock:
                        if any(not job.finished for job in self.server.jobs.values()):
                            raise APIError(409, "Finish or cancel the active workflow before creating a forward.")
                    return {"service":tailscale.deploy(data)}
                raise ValueError("Select a Tailscale action.")
        if path in ("/api/balance", "/api/balance/status"):
            import kerov_balance
            if write and path == "/api/balance":
                if data.get("action") in ("preview", "preview-edit"):
                    if not self.server.form_slots.acquire(blocking=False):
                        raise APIError(429, "The settings form is busy. Try again in a moment.")
                    try:
                        return kerov_balance.preview(data, editing=data["action"] == "preview-edit")
                    finally:
                        self.server.form_slots.release()
                if data.get("action") in ("rebind", "edit"):
                    with self.server.operations:
                        with self.server.lock:
                            if any(not job.finished for job in self.server.jobs.values()):
                                raise APIError(409, "Finish or cancel the active workflow first.")
                        kerov_balance.change(data)
                else:
                    kerov_balance.change(data)
            elif write:
                raise APIError(404, "Unknown load balancing route.")
            return kerov_balance.overview(include_catalog=path == "/api/balance")
        if not write and path == "/api/balance/logs":
            from kerov_balance import journal_arguments
            return {"logs": command(*journal_arguments(), timeout=8)[-160000:]}
        if not write and path == "/api/snapshot":
            return self.server.monitor.snapshot()
        if not write and path == "/api/notices":
            return self.server.monitor.notices()
        if not write and path == "/api/timeline":
            return self.server.monitor.timeline()
        if not write and path == "/api/history":
            return {"history": metadata_history()}
        if path=="/api/scopes":
            return scope_settings(data if write else None)
        if not write and path == "/api/inventory":
            return kerov.core_inventory()
        if not write and path == "/api/watch-report":
            return kerov.watch_summary()
        if not write and path == "/api/cores":
            result = {key: kerov._ctunnel_ready() if key == "ctunnel" else os.access(kerov.core_executable(key), os.X_OK)
                      for key in kerov.BINS}
            from kerov_overal import problem as overal_problem
            result["overal"] = not overal_problem()
            result["tailscale"] = shutil.which("tailscale") is not None
            return result
        if not write and path == "/api/jobs/active":
            with self.server.lock:
                job = next((job for job in self.server.jobs.values() if not job.finished and job.owner == session), None)
            return {"job": {"id": job.id, "flow": job.flow} if job else None}
        if not write and path == "/api/session":
            return self.server.identity(session)
        if not write and path == "/api/tunnel-form":
            from kerov_web_form import catalog
            return {"directions": catalog(), "serverIp": self.server.settings.get("shown", "")}
        if write and path == "/api/tunnel-form":
            return self.server.inspect_form(data)
        if write and path == "/api/provision":
            return {"id": self.server.start_job("provision", session, data)}
        if write and path == "/api/job":
            flow = data.get("flow")
            if not isinstance(flow, str) or flow not in FLOWS:
                raise ValueError("Unknown workflow.")
            settings = data.get("measurement") if flow == "managed" else None
            tunnel = data.get("tunnel") if flow == "managed" else None
            if tunnel is not None and (not isinstance(tunnel, str) or not kerov.SAFE_NAME_RE.fullmatch(tunnel)):
                raise ValueError("Select an eligible running tunnel.")
            if settings is not None:
                kerov.speed_measurement(settings)
            return {"id": self.server.start_job(flow, session, settings=settings, tunnel=tunnel)}
        parts = path.strip("/").split("/")
        if parts[:2] == ["api", "job"] and len(parts) in (3, 4):
            job = self.server.get_job(parts[2], session)
            if not write and len(parts) == 3:
                after = int(query.removeprefix("after=") or "0")
                return job.snapshot(after)
            if write and len(parts) == 4 and parts[3] == "answer":
                value = data.get("value")
                if not isinstance(value, str) or len(value) > 65000 or any(x in value for x in "\r\n\x00"):
                    raise ValueError("Invalid workflow input.")
                job.answer(value)
                return {"ok": True}
            if write and len(parts) == 4 and parts[3] == "cancel":
                job.cancel()
                return {"ok": True}
        if write and parts[:2] == ["api", "tunnel"] and len(parts) == 4:
            return tunnel_action(parts[2], parts[3], data, self.server)
        raise APIError(404, "Route not found.")

    def do_GET(self):
        self.handle_route()

    def do_POST(self):
        self.handle_route(write=True)


def serve():
    settings = json.loads(PASSWORD_PATH.read_text())
    address = settings["bind"]
    host_address(address)
    with Panel((address, PORT), Handler, settings) as server:
        def shut_down(*_):
            server.shutdown_jobs()
            server.monitor.stop.set()
            threading.Thread(target=server.shutdown, daemon=True).start()
        signal.signal(signal.SIGTERM, shut_down)
        signal.signal(signal.SIGINT, shut_down)
        monitor = threading.Thread(target=server.monitor.run, daemon=True)
        monitor.start()
        try:
            server.serve_forever()
        finally:
            server.monitor.stop.set()
            monitor.join(timeout=3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["serve"])
    parser.parse_args()
    serve()
