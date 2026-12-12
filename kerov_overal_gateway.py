"""Reconcile the shared Nginx HTTPS listener from running Kerov tunnel instances."""
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess


SERVICE = "kerov-overal-gateway.service"
RUNTIME = Path("/run")
GATEWAY = RUNTIME / "kerov-overal-gateway"


def document(directory, servers):
    return f"""daemon off;
worker_shutdown_timeout 4s;
error_log stderr warn;
pid "{directory / 'nginx.pid'}";
events {{ worker_connections 16384; }}
http {{
    server_tokens off;
    access_log off;
    log_format kerov_peer '$status $remote_addr';
    map $status $kerov_upgrade {{ 101 1; default 0; }}
    client_body_temp_path "{directory / 'client-body'}";
    proxy_temp_path "{directory / 'proxy'}";
    fastcgi_temp_path "{directory / 'fastcgi'}";
    uwsgi_temp_path "{directory / 'uwsgi'}";
    scgi_temp_path "{directory / 'scgi'}";
    {"".join(servers)}
}}
"""


def command(*args, check=True):
    return subprocess.run(args, capture_output=True, text=True, timeout=16, check=check)


def _records():
    active = {}
    markers = sorted(RUNTIME.glob("kerov-overal-*/overal-*/gateway.ready"))
    for marker in markers:
        if not re.fullmatch(r"kerov-overal-[A-Za-z0-9_-]{1,32}", marker.parent.parent.name):
            continue
        try:
            row = json.loads(marker.read_text())
            site = marker.with_name("gateway.site").read_text()
        except FileNotFoundError:
            continue
        key = row["hostname"], row["port"]
        if key in active:
            raise ValueError(f'Stealth Pro+ already serves {key[0]} on port {key[1]}.')
        active[key] = site
    return list(active.values())


def _reload():
    from kerov_balance import write_atomic
    nginx = shutil.which("nginx")
    if not nginx:
        raise FileNotFoundError("Install Nginx for the shared Stealth Pro+ listener.")
    servers = _records()
    config = GATEWAY / "nginx.conf"
    candidate = GATEWAY / "nginx.next"
    running = command("systemctl", "is-active", "--quiet", SERVICE, check=False).returncode == 0
    if not servers:
        if running:
            command("systemctl", "stop", SERVICE)
        config.unlink(missing_ok=True)
        return
    write_atomic(candidate, document(GATEWAY, servers).encode())
    try:
        verify = command(nginx, "-t", "-p", str(GATEWAY), "-c", str(candidate), check=False)
        if verify.returncode:
            raise ValueError("Shared Stealth Pro+ config rejected: " + verify.stderr.strip()[-450:])
        previous = config.read_bytes() if config.exists() else None
        candidate.replace(config)
        try:
            if running:
                command("systemctl", "kill", "--kill-whom=main", "--signal=HUP", SERVICE)
            else:
                command("systemd-run", f"--unit={SERVICE}", "--collect", "--property=Type=exec",
                        "--property=Restart=on-failure", "--property=RestartSec=2", "--",
                        nginx, "-p", str(GATEWAY), "-c", str(config))
        except (OSError, subprocess.SubprocessError):
            if previous is None:
                config.unlink(missing_ok=True)
            else:
                write_atomic(config, previous)
            raise
    finally:
        candidate.unlink(missing_ok=True)


@contextmanager
def locked():
    GATEWAY.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (GATEWAY / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


@contextmanager
def register(directory, hostname, port):
    from kerov_balance import write_atomic
    marker = directory / "gateway.ready"
    with locked():
        write_atomic(marker, json.dumps({"hostname":hostname, "port":port}).encode())
        try:
            _reload()
        except BaseException:
            marker.unlink(missing_ok=True)
            raise
    try:
        yield
    finally:
        with locked():
            marker.unlink(missing_ok=True)
            _reload()
