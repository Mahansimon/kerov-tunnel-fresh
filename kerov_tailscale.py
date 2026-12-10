"""Manage Kerov port forwards carried by the official Tailscale service."""
import asyncio
from contextlib import suppress
import fcntl
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import shutil
import shlex
import socket
import subprocess
import sys
import urllib.request

import kerov

NETWORK = ipaddress.IPv4Network("100.64.0.0/10")
RELAY = "tailscale0"
LOG = logging.getLogger("kerov.tailscale")
LOGIN = re.compile(r"https://login\.tailscale\.com/[A-Za-z0-9/_-]+")


def address(value):
    try:
        ip = ipaddress.IPv4Address(value if isinstance(value, str) else "")
    except ValueError:
        raise ValueError("Enter a Tailscale IPv4 address in 100.64.0.0/10.") from None
    if ip not in NETWORK:
        raise ValueError("Enter a Tailscale IPv4 address in 100.64.0.0/10.")
    return str(ip)


def _addresses(row):
    values = []
    for value in row.get("TailscaleIPs") or []:
        with suppress(ValueError):
            values.append(address(value))
    return values


def status():
    binary = shutil.which("tailscale")
    if not binary:
        return {"installed":False, "state":"Not installed", "addresses":[], "peers":[]}
    result = subprocess.run([binary, "status", "--json"], capture_output=True, text=True, timeout=8)
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return {"installed":True, "state":"Daemon unavailable", "addresses":[], "peers":[]}
    nodes = []
    for peer in (data.get("Peer") or {}).values():
        ips = _addresses(peer)
        if ips:
            path = ("Direct" if peer.get("CurAddr") else "Peer relay" if peer.get("PeerRelay")
                    else "DERP" if peer.get("Active") and peer.get("Relay") else "Idle")
            nodes.append({"ip":ips[0], "name":peer.get("HostName",""), "online":bool(peer.get("Online")), "path":path})
    url = data.get("AuthURL") or ""
    return {"installed":True, "state":data.get("BackendState","Unknown"), "addresses":_addresses(data.get("Self") or {}),
            "peers":sorted(nodes, key=lambda node:(node["name"], node["ip"])), "login":url if LOGIN.fullmatch(url) else ""}


def _ubuntu_noble(release=Path("/etc/os-release")):
    try:
        fields = {}
        for line in release.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key in {"ID", "VERSION_ID", "UBUNTU_CODENAME", "VERSION_CODENAME"}:
                parts = shlex.split(value)
                if len(parts) == 1:
                    fields[key] = parts[0]
    except (OSError, ValueError):
        return False
    codename = fields.get("UBUNTU_CODENAME") or fields.get("VERSION_CODENAME")
    return fields.get("ID") == "ubuntu" and (codename == "noble" or not codename and fields.get("VERSION_ID") == "24.04")


def _download_install_file(url, limit):
    with urllib.request.urlopen(url, timeout=20) as response:
        data = response.read(limit + 1)
    if not data or len(data) > limit:
        raise RuntimeError("Unexpected response from the official Tailscale download server.")
    return data


def _install_command(args, stage, *, timeout, input_data=None):
    result = subprocess.run(args, input=input_data, capture_output=True, timeout=timeout,
                            env={**os.environ, "DEBIAN_FRONTEND":"noninteractive"})
    if result.returncode:
        details = b"\n".join(output.strip() for output in (result.stdout, result.stderr) if output.strip())
        raise RuntimeError(f"{stage} failed (exit {result.returncode}). " +
                           details[-3000:].decode(errors="replace"))


def _install_noble(root=Path("/")):
    from kerov_balance import write_atomic

    archive = "https://pkgs.tailscale.com/stable/ubuntu"
    key = Path("/usr/share/keyrings/tailscale-archive-keyring.gpg")
    source = root / "etc/apt/sources.list.d/tailscale.list"
    key_path = root / key.relative_to("/")
    if not source.exists():
        key_data = _download_install_file(f"{archive}/noble.noarmor.gpg", 64 * 1024)
        if key_data[0] < 128:
            raise RuntimeError("The Tailscale repository signing key was not a binary OpenPGP key.")
        key_path.parent.mkdir(parents=True, mode=0o755, exist_ok=True)
        source.parent.mkdir(parents=True, mode=0o755, exist_ok=True)
        if not key_path.exists():
            write_atomic(key_path, key_data, mode=0o644)
        line = f"deb [signed-by={key}] {archive} noble main\n"
        write_atomic(source, line.encode(), mode=0o644)
    elif not key_path.exists():
        # Restore the key only if the existing source references the official path.
        current = source.read_text(encoding="utf-8")
        if str(key) in current and f"{archive} noble " in current:
            key_data = _download_install_file(f"{archive}/noble.noarmor.gpg", 64 * 1024)
            if key_data[0] < 128:
                raise RuntimeError("The Tailscale repository signing key was not a binary OpenPGP key.")
            key_path.parent.mkdir(parents=True, mode=0o755, exist_ok=True)
            write_atomic(key_path, key_data, mode=0o644)
    apt = ["apt-get", "-o", "Acquire::Retries=1", "-o", "DPkg::Lock::Timeout=25"]
    _install_command([*apt, "update"], "APT repository refresh", timeout=95)
    _install_command([*apt, "install", "-y", "tailscale"], "Tailscale APT install", timeout=95)


def setup():
    kerov.KEROV_ETC.mkdir(parents=True, exist_ok=True)
    with (kerov.KEROV_ETC / ".tailscale-setup.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Tailscale setup is already running on this server.") from None
        if not shutil.which("tailscale"):
            if _ubuntu_noble():
                _install_noble()
            else:
                script = _download_install_file("https://tailscale.com/install.sh", 256 * 1024)
                _install_command(["/bin/sh"], "Official Tailscale installer", timeout=220, input_data=script)
        _systemctl("enable", "--now", "tailscaled.service")
        current = status()
        if current["state"] == "Running":
            return current
        result = subprocess.run(["tailscale", "up", "--timeout=12s"], capture_output=True, text=True, timeout=17)
        current = status()
        if not current.get("login") and (match := LOGIN.search(result.stdout + result.stderr)):
            current["login"] = match[0]
        if result.returncode and current["state"] != "Running" and not current.get("login"):
            raise ValueError(result.stderr.strip()[:800] or "Tailscale could not connect. Check the host network and tailscaled logs.")
        return current


def port(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,5}", value):
        value = int(value)
    if type(value) is not int or not 1 <= value <= 65535:
        raise ValueError("Enter a port between 1 and 65535.")
    return value


def configuration(data):
    name = data.get("name")
    if not isinstance(name, str) or not kerov.SAFE_NAME_RE.fullmatch(name):
        raise ValueError("Use 1–32 letters, digits, underscores or dashes for the name.")
    if kerov.is_balance_route({"name":name}):
        raise ValueError("Choose a name outside Kerov's automatic group namespace.")
    peer = address(data.get("foreign_ip"))
    bind = data.get("listen", "127.0.0.1")
    if bind not in ("127.0.0.1", "0.0.0.0"):
        raise ValueError("Use loopback for load balancing or the public listener for direct clients.")
    rows = data.get("ports")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 8:
        raise ValueError("Enter one to eight forwarding rules.")
    ports, listeners = [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Enter a local port, destination port and protocol for each forward.")
        local, target, protocol = port(row.get("bind")), port(row.get("target")), row.get("proto")
        if local == 7777 or protocol not in ("tcp", "udp", "both"):
            raise ValueError("Select TCP, UDP or both and keep port 7777 for the web panel.")
        sockets = {(p, local) for p in (("tcp", "udp") if protocol == "both" else (protocol,))}
        if listeners & sockets:
            raise ValueError("A listener can only appear once per protocol.")
        ports.append({"bind":local,"target":target,"proto":protocol})
        listeners.update(sockets)
    return {"name":name, "engine":"tailscale", "direction":"direct", "transport":"tailnet",
            "foreign_ip":peer, "listen":bind, "ports":ports}


def _systemctl(*args):
    return subprocess.run(["systemctl", *args], check=True, text=True, capture_output=True, timeout=25)


def deploy(data, *, update=False):
    cfg = configuration(data)
    current = status()
    if current["state"] != "Running" or not current["addresses"]:
        raise ValueError("Connect this server to its Tailnet before creating a forward.")
    if cfg["foreign_ip"] not in {node["ip"] for node in current["peers"]}:
        raise ValueError("The destination must be a peer visible in this server's Tailnet.")
    name = cfg["name"]
    service = f"kerov-tailscale-{name}"
    path = kerov.KEROV_ETC / "tailscale" / f"{name}.json"
    unit = kerov.SYSTEMD_DIR / f"{service}.service"
    metadata = kerov.META_DIR / f"{name}.json"
    kerov.KEROV_ETC.mkdir(parents=True, exist_ok=True)
    with (kerov.KEROV_ETC / ".tailscale-deploy.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if update:
            if not (path.is_file() and unit.is_file() and metadata.is_file()):
                raise ValueError("The existing Tailscale route files are incomplete.")
            kerov._write_private_json(path, cfg)
            kerov.save_meta(_metadata(cfg, service, path))
        else:
            if any(file.exists() for file in (path, unit, metadata)):
                raise ValueError("That tunnel name is already in use.")
            source = Path(__file__).resolve()
            kerov._write_private_json(path, cfg)
            try:
                kerov.write_systemd(service, f"Tailscale forward ({name})", f'/usr/bin/python3 "{source}"',
                    check=True, unit_lines=["After=tailscaled.service", "Wants=tailscaled.service"], service_lines=[
                        "Type=notify", "NotifyAccess=main", "TimeoutStartSec=12s", "TimeoutStopSec=8s",
                        f'LoadCredential=route:{path}', "DynamicUser=yes", "NoNewPrivileges=yes",
                        "AmbientCapabilities=CAP_NET_RAW CAP_NET_BIND_SERVICE",
                        "CapabilityBoundingSet=CAP_NET_RAW CAP_NET_BIND_SERVICE",
                        "RestrictAddressFamilies=AF_INET AF_UNIX",
                        "ProtectSystem=strict", "ProtectHome=yes", "PrivateTmp=yes", "IPAccounting=yes"])
                kerov.save_meta(_metadata(cfg, service, path))
            except BaseException:
                with suppress(OSError, subprocess.SubprocessError):
                    _systemctl("disable", "--now", service)
                path.unlink(missing_ok=True)
                unit.unlink(missing_ok=True)
                metadata.unlink(missing_ok=True)
                with suppress(OSError, subprocess.SubprocessError):
                    _systemctl("daemon-reload")
                raise
    return service


def _metadata(cfg, service, path):
    return {"name":cfg["name"], "engine":"tailscale", "direction":"direct", "role":"iran",
            "transport":"tailnet", "config":str(path), "service":service, "endpoint":cfg["foreign_ip"],
            "sync_link":kerov.encode_link("kerov", cfg)}


def _socket(kind):
    sock = socket.socket(socket.AF_INET, kind)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, RELAY.encode() + b"\0")
        sock.setblocking(False)
        return sock
    except BaseException:
        sock.close()
        raise


def connect_tcp(peer, port_number, timeout):
    sock = _socket(socket.SOCK_STREAM)
    try:
        sock.settimeout(timeout)
        sock.connect((address(peer), port_number))
        return sock
    except BaseException:
        sock.close()
        raise


async def pipe(reader, writer):
    while chunk := await reader.read(65536):
        writer.write(chunk)
        await writer.drain()
    writer.write_eof()


async def relay_tcp(reader, writer, peer, target, active):
    task = asyncio.current_task()
    remote = None
    if len(active) >= 1024:
        writer.close()
        return
    active.add(task)
    sock = None
    try:
        sock = _socket(socket.SOCK_STREAM)
        await asyncio.wait_for(asyncio.get_running_loop().sock_connect(sock, (peer, target)), 5)
        upstream, remote = await asyncio.open_connection(sock=sock)
        sock = None
        pumps = [asyncio.create_task(pipe(reader, remote)), asyncio.create_task(pipe(upstream, writer))]
        try:
            await asyncio.gather(*pumps)
        finally:
            for pump in pumps:
                pump.cancel()
            await asyncio.gather(*pumps, return_exceptions=True)
    except (OSError, TimeoutError) as error:
        LOG.debug("TCP %s:%d: %s", peer, target, error)
    finally:
        if sock is not None:
            sock.close()
        writer.close()
        if remote is not None:
            remote.close()
        active.discard(task)


class DatagramRelay(asyncio.DatagramProtocol):
    def __init__(self, peer, target):
        self.peer = (peer, target)
        self.flows = {}
        self.listener = None

    def connection_made(self, transport):
        self.listener = transport

    def datagram_received(self, data, client):
        if client in self.flows:
            sock, _ = self.flows[client]
            with suppress(OSError):
                sock.send(data)
            return
        if len(self.flows) >= 256:
            return
        sock = None
        try:
            sock = _socket(socket.SOCK_DGRAM)
            sock.connect(self.peer)
            sock.send(data)
        except OSError:
            if sock is not None:
                sock.close()
            return
        self.flows[client] = (sock, asyncio.create_task(self.responses(sock, client)))

    async def responses(self, sock, client):
        loop = asyncio.get_running_loop()
        try:
            while True:
                data = await asyncio.wait_for(loop.sock_recv(sock, 65535), 60)
                self.listener.sendto(data, client)
        except (OSError, TimeoutError):
            pass
        finally:
            sock.close()
            self.flows.pop(client, None)

    def connection_lost(self, error):
        for sock, task in self.flows.values():
            sock.close()
            task.cancel()


def notify():
    if endpoint := os.environ.get("NOTIFY_SOCKET"):
        if endpoint.startswith("@"):
            endpoint = "\0" + endpoint[1:]
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.sendto(b"READY=1", endpoint)


async def serve(cfg):
    loop = asyncio.get_running_loop()
    listeners, datagrams, active = [], [], set()
    if not socket.if_nametoindex(RELAY):
        raise OSError("tailscale0 is unavailable")
    try:
        for row in cfg["ports"]:
            host, local, peer, target = cfg["listen"], row["bind"], cfg["foreign_ip"], row["target"]
            if row["proto"] in ("tcp", "both"):
                def client(reader, writer, peer=peer, target=target):
                    return relay_tcp(reader, writer, peer, target, active)
                listeners.append(await asyncio.start_server(client, host, local))
            if row["proto"] in ("udp", "both"):
                transport, _ = await loop.create_datagram_endpoint(
                    lambda: DatagramRelay(peer, target), local_addr=(host, local))
                datagrams.append(transport)
            LOG.info("%s %s:%d -> %s:%d", row["proto"], host, local, peer, target)
        notify()
        await asyncio.Future()
    finally:
        for listener in listeners:
            listener.close()
        for transport in datagrams:
            transport.close()
        for task in active:
            task.cancel()
        await asyncio.gather(*(listener.wait_closed() for listener in listeners), *active, return_exceptions=True)


def cli_menu():
    while True:
        kerov._print_cli_options("TAILSCALE", (
            ("1", "Status and peers", "Show local Tailnet IP and active peer routes"),
            ("2", "Install or connect", "Run the official client setup on this server"),
            ("3", "Create a port forward", "Run on the entry server after both peers join"),
            ("0", "Back", "")))
        action = kerov.Prompt.ask("Action", choices=["0","1","2","3"], default="0")
        if action == "0":
            return
        try:
            if action == "3":
                create_cli()
            else:
                data = setup() if action == "2" else status()
                print_status(data)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            kerov.console.print(kerov.Text(kerov.operation_error(error), style=kerov.BAD_C))
        kerov.pause()


def print_status(data):
    kerov.console.print(kerov.Text(f"{data['state']} · {' / '.join(data['addresses']) or 'No Tailnet IP'}"))
    if data.get("login"):
        kerov.console.print(kerov.Text("Approve this server using " + data["login"]))
    for peer in data["peers"]:
        kerov.console.print(kerov.Text(f"{peer['ip']} · {peer['name']} · {peer['path']}"))


def create_cli():
    print_status(status())
    data = {"name":kerov.Prompt.ask("Forward name"),
            "foreign_ip":kerov.Prompt.ask("Destination server Tailnet IPv4"),
            "listen":kerov.Prompt.ask("Listener", choices=["127.0.0.1", "0.0.0.0"], default="127.0.0.1"),
            "ports":kerov.ask_port_mappings()}
    if kerov.Confirm.ask("Create this forward on this server?", default=False):
        service = deploy(data)
        kerov.console.print(kerov.Text(f"Forward active ({service}). Manage it under 02 Manage Tunnels.", style=kerov.OK_C))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    config_path = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "route"
    asyncio.run(serve(configuration(json.loads(config_path.read_text()))))
