"""Provision the bundled native Rakhsh core as a Kerov Layer 4 tunnel."""
import base64
import fcntl
import os
import hmac
import json
import ipaddress
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time


TRANSPORTS = (
    ("tcp", "Encrypted stream over TCP"), ("tls", "TLS over TCP"),
    ("ws", "WebSocket"), ("wss", "Secure WebSocket"),
    ("quic", "QUIC"), ("quicv2", "QUIC v2"), ("kcp", "KCP over UDP"),
    ("faketcp", "Raw TCP carrier"), ("l2tcp", "Layer 2 TCP carrier"),
    ("icmp", "ICMP carrier"), ("spoof", "Raw packet carrier"),
    ("shabdiz-udp", "UDP service over Shabdiz UDP"), ("shabdiz-tcp", "UDP service over Shabdiz TCP"),
    ("shabdiz-gre", "UDP service over GRE"), ("shabdiz-gre6", "UDP service over IPv6 GRE"),
    ("shabdiz-ipip", "UDP service over IP-in-IP"), ("shabdiz-6to4", "UDP service over 6to4"),
    ("shabdiz-etherip", "UDP service over EtherIP"), ("shabdiz-l2tp", "UDP service over L2TPv3"),
    ("shabdiz-mpls", "UDP service over MPLS"), ("shabdiz-esp", "UDP service over ESP"),
    ("shabdiz-l2", "UDP service over Ethernet"), ("shabdiz-braid", "UDP service over Braid"),
)
CARRIERS = dict(TRANSPORTS)
UDP_CARRIERS = ("quic", "quicv2", "kcp", "shabdiz-udp")
RAW_STREAMS = ("faketcp", "l2tcp", "icmp", "spoof")
DATAGRAMS = frozenset(name for name in CARRIERS if name.startswith("shabdiz-"))
RAW_CARRIERS = frozenset(RAW_STREAMS) | (DATAGRAMS - {"shabdiz-udp", "shabdiz-tcp"})
CASES = tuple(("rakhsh", carrier, direction) for carrier in CARRIERS for direction in ("reverse", "direct"))


def peer_ip(value, carrier):
    try:
        addr = ipaddress.ip_address(value)
    except ValueError as error:
        raise ValueError("Enter a valid address for each Rakhsh server.") from error
    version = 6 if carrier == "shabdiz-gre6" else 4
    if addr.version != version or addr.is_unspecified or addr.is_multicast or addr.is_link_local:
        raise ValueError(f"{carrier} needs an IPv{version} address on both servers.")
    return str(addr)


def global_ipv6():
    """Discover the primary global IPv6 for paired benchmark workflows."""
    from kerov import run_cmd
    result = run_cmd(["ip", "-6", "-j", "addr", "show", "scope", "global"])
    try:
        for link in json.loads(result.stdout):
            for info in link.get("addr_info", []):
                address = ipaddress.IPv6Address(info["local"])
                if address.is_global and not any(info.get(flag) for flag in ("temporary", "deprecated", "tentative")):
                    return str(address)
    except (ValueError, TypeError, KeyError):
        pass
    return ""


def raw_problem(carrier):
    if carrier not in RAW_CARRIERS:
        return ""
    try:
        with socket.socket(socket.AF_INET6 if carrier == "shabdiz-gre6" else socket.AF_INET,
                           socket.SOCK_RAW, 47 if carrier == "shabdiz-gre6" else socket.IPPROTO_ICMP):
            return ""
    except OSError as error:
        return f"{carrier} needs Linux raw socket access (CAP_NET_RAW): {error.strerror or error}."


def variants(cfg):
    """Give datagram-only group members a separate native probe path."""
    if cfg.get("engine") != "rakhsh" or cfg.get("transport") not in DATAGRAMS or len(cfg.get("ports", [])) <= 1:
        return [cfg]
    if not (cfg.get("balance_local") or cfg.get("group_member")) or len(cfg["ports"]) != 2:
        raise ValueError("A Shabdiz transport carries one UDP service. Use a separate forward for another service.")
    paired = cfg.get("rakhsh_probe_carrier")
    if type(paired) is not int or not 1 <= paired <= 65535 or paired in (7777,cfg.get("tunnel_port")):
        raise ValueError("A Shabdiz balancing probe needs a distinct carrier port.")
    if any(row.get("proto") != "udp" for row in cfg["ports"]):
        raise ValueError("Shabdiz balancing paths carry UDP only.")
    seed = bytes.fromhex(cfg["psk"])
    key = hmac.digest(seed, b"kerov/rakhsh/balance-probe", "sha256").hex()
    return [{**cfg, "ports":cfg["ports"][:1]}, {**cfg, "tunnel_port":paired, "ports":cfg["ports"][1:], "psk":key}]


def runtime_path(name):
    import kerov
    if not kerov.SAFE_NAME_RE.fullmatch(name):
        raise ValueError("Invalid Rakhsh instance name.")
    return Path("/run") / f"kerov-rakhsh-{name}"


def probe_file(path):
    return Path(path).with_suffix(".probe.toml")


def _keypair(seed, role):
    key = hmac.digest(seed, ("kerov/rakhsh/key/" + role).encode(), "sha256")
    # RFC 8410 PKCS#8 private key and SubjectPublicKeyInfo for X25519.
    private_der = bytes.fromhex("302e020100300506032b656e04220420") + key
    result = subprocess.run(["openssl", "pkey", "-inform", "DER", "-pubout", "-outform", "DER"],
                            input=private_der, capture_output=True, check=True, timeout=5)
    prefix = bytes.fromhex("302a300506032b656e032100")
    if not result.stdout.startswith(prefix) or len(result.stdout) != len(prefix) + 32:
        raise RuntimeError("OpenSSL returned an invalid X25519 public key.")
    return tuple(base64.b64encode(value).decode("ascii") for value in (key, result.stdout[len(prefix):]))


def config(cfg, side, *, local=False, status_socket=None):
    import kerov
    cfg = kerov._validate_cfg(cfg)
    carrier, direction = cfg["transport"], cfg["direction"]
    if cfg["engine"] != "rakhsh" or carrier not in CARRIERS or direction not in {"reverse", "direct"}:
        raise ValueError("Unsupported Rakhsh carrier or direction.")
    if side not in ("iran", "foreign"):
        raise ValueError("Choose the entry or exit server.")
    if "tunnel_port" not in cfg or cfg["tunnel_port"] == 7777:
        raise ValueError("Choose a carrier port other than the Kerov panel port.")
    if len(cfg["ports"]) > 50 or not cfg["ports"]:
        raise ValueError("Enter between one and fifty forwarding rules.")
    listener_side = "iran" if direction == "reverse" else "foreign"
    listener_ip = peer_ip(cfg[f"{listener_side}_ip"], carrier)
    if carrier in DATAGRAMS and (len(cfg["ports"]) != 1 or cfg["ports"][0]["proto"] != "udp"):
        raise ValueError("Shabdiz carries exactly one UDP forward per native instance.")
    carrier_port = cfg["tunnel_port"]
    seed = bytes.fromhex(kerov._added_secret(cfg["psk"], 64))
    role = "entry" if side == "iran" else "exit"
    peer_role = "exit" if role == "entry" else "entry"
    key, _ = _keypair(seed, role)
    _, peer_public = _keypair(seed, peer_role)
    bind = "127.0.0.1" if local or cfg.get("balance_local") or cfg.get("group_member") else "0.0.0.0"
    lanes = cfg.get("lanes", 4)
    if type(lanes) is not int or not 1 <= lanes <= 16:
        raise ValueError("Rakhsh lanes must be between 1 and 16.")
    resume = cfg.get("resume", True)
    if type(resume) is not bool:
        raise ValueError("Set Resume to on or off.")
    options = {
        "role":role, "dial":"exit" if direction == "reverse" else "entry",
        "carrier":carrier, "encryption":"full",
        "token":base64.b64encode(hmac.digest(seed, b"kerov/rakhsh/token", "sha256")).decode("ascii"),
        "static_secret":key, "peer_public":peer_public,
    }
    listening = side == listener_side
    endpoint = f"[{listener_ip}]:{carrier_port}" if carrier == "shabdiz-gre6" else f"{listener_ip}:{carrier_port}"
    if status_socket:
        options["control_socket"] = str(status_socket)
    if carrier not in DATAGRAMS:
        options["resume"] = resume
        if carrier in RAW_STREAMS:
            raw_lanes = cfg.get("raw_lanes", 1)
            if type(raw_lanes) is not int or not 1 <= raw_lanes <= 8:
                raise ValueError("Rakhsh raw lanes must be between 1 and 8.")
            if cfg.get("reliability", "quic") not in ("quic", "kcp"):
                raise ValueError("Choose QUIC or KCP for raw transport reliability.")
            options.update(raw_lanes=raw_lanes, reliability=cfg.get("reliability", "quic"))
        else:
            options["lanes"] = lanes
    if carrier in RAW_CARRIERS:
        other = "foreign" if side == "iran" else "iran"
        options["peer_ip"] = peer_ip(cfg[f"{other}_ip"], carrier)
    if listening:
        wildcard = "[::]" if carrier == "shabdiz-gre6" else "0.0.0.0"
        options["tunnel_listen"] = f"{wildcard}:{carrier_port}"
    else:
        options["tunnel_connect"] = endpoint
    if carrier in ("ws", "wss"):
        options["ws_credential"] = hmac.digest(seed, b"kerov/rakhsh/websocket", "sha256").hex()
    lines = [f"{key} = {json.dumps(value)}" for key, value in options.items()]
    reserved = set()
    if listening and carrier not in RAW_CARRIERS:
        reserved.add(("udp" if carrier in UDP_CARRIERS else "tcp", carrier_port))
    sockets = set(reserved)
    for row in cfg["ports"]:
        for kind in (("tcp", "udp") if row["proto"] == "both" else (row["proto"],)):
            port = row["bind"]
            if port == 7777 or (role == "entry" and (kind, port) in sockets):
                raise ValueError("Each Rakhsh local port must be distinct per protocol and outside the panel port.")
            if role == "entry":
                sockets.add((kind, port))
            if role == "entry" or carrier in DATAGRAMS:
                lines += ["", "[[forward]]", f'listen = "{bind}:{port}"',
                          f'target = "127.0.0.1:{row["target"]}"', f"udp = {str(kind == 'udp').lower()}"]
    return role, endpoint, "\n".join(lines) + "\n", sockets


def deploy(cfg, side, link="", *, checked=True):
    import kerov
    if problem := raw_problem(cfg["transport"]):
        raise RuntimeError(problem)
    runtime = runtime_path(cfg["name"])
    primary, *companions = [config(variant, side, status_socket=runtime / f"{index}.sock")
                            for index, variant in enumerate(variants(cfg))]
    role, endpoint, contents, sockets = primary
    for _, _, _, extra_sockets in companions:
        if sockets & extra_sockets:
            raise ValueError("Rakhsh service and probe listeners use the same local port.")
        sockets.update(extra_sockets)
    binary = kerov.core_executable("rakhsh")
    if not Path(binary).is_file() or not os.access(binary, os.X_OK):
        raise FileNotFoundError("Rakhsh is missing. Install the bundled Linux amd64 core.")
    name = cfg["name"]
    service = f"kerov-rakhsh-{name}"
    path = kerov.KEROV_ETC / "rakhsh" / f"{name}.toml"
    companion_path = probe_file(path)
    unit = kerov.SYSTEMD_DIR / f"{service}.service"
    metadata = kerov.META_DIR / f"{name}.json"
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (path.parent / ".deploy.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if any(p.is_symlink() for p in (path, metadata, unit, companion_path, runtime)):
            raise ValueError("Refusing a symbolic link in Rakhsh instance paths.")
        existing = metadata.is_file()
        if existing:
            if not path.is_file():
                raise ValueError("Missing existing Rakhsh config. Restore the backup first.")
            meta = json.loads(metadata.read_text())
            if companions or companion_path.exists():
                raise ValueError("Edit the balancing group before replacing a managed Shabdiz probe.")
            if meta["engine"] != "rakhsh" or meta["role"] != side or not unit.is_file():
                raise ValueError("This name belongs to a different tunnel.")
            if kerov.run_cmd(["systemctl", "is-active", "--quiet", service]).returncode == 0:
                raise ValueError("Stop the local Rakhsh service before replacing its configuration.")
        elif path.exists() or unit.exists() or companion_path.exists():
            raise ValueError("A partial Rakhsh instance with this name already exists.")
        kerov._check_added_listeners(sockets)
        previous = path.read_bytes() if existing else None
        previous_meta = metadata.read_bytes() if existing else None
        attempted = False
        from kerov_balance import write_atomic
        try:
            write_atomic(path, contents.encode())
            paths = [path]
            if companions:
                write_atomic(companion_path, companions[0][2].encode())
                paths.append(companion_path)
            for staged in paths:
                check = subprocess.run([binary, "check", "-c", str(staged)], capture_output=True, text=True, timeout=10)
                if check.returncode:
                    raise ValueError(kerov._bench_log_excerpt(check.stderr or check.stdout, cfg, limit=300))
            args = f"{binary} run -c {path}"
            if companions:
                module = Path(__file__).resolve()
                args = f'/usr/bin/python3 "{module}" "{binary}" "{path}" "{companion_path}"'
            if existing:
                runtime.mkdir(mode=0o700,exist_ok=True)
                attempted = True
                kerov.run_cmd(["systemctl", "start", service], check=True)
            else:
                attempted = True
                kerov.write_systemd(service, f"Rakhsh ({role}/{name})", args,
                                    check=checked, exec_type=True,
                                    service_lines=(f"RuntimeDirectory={runtime.name}", "RuntimeDirectoryMode=0700", "UMask=0077", "NoNewPrivileges=yes", "IPAccounting=yes",
                                                   "ProtectSystem=full", "ProtectHome=yes", "PrivateTmp=yes"))
            kerov.save_meta(dict(name=name, engine="rakhsh", direction=cfg["direction"], transport=cfg["transport"],
                                 role=side, endpoint=endpoint, service=service, config=str(path),
                                 sync_link=link or kerov.encode_link("kerov", cfg)))
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt):
            if previous is None:
                if attempted:
                    stopped = kerov.run_cmd(["systemctl", "disable", "--now", service])
                    if stopped.returncode and not kerov.run_cmd(["systemctl","is-active","--quiet",service]).returncode:
                        raise RuntimeError("Could not stop Rakhsh. Retained configuration for recovery.")
                path.unlink(missing_ok=True)
                companion_path.unlink(missing_ok=True)
                metadata.unlink(missing_ok=True)
                unit.unlink(missing_ok=True)
                kerov.run_cmd(["systemctl", "daemon-reload"])
            else:
                if attempted:
                    kerov.run_cmd(["systemctl","stop",service],check=True)
                write_atomic(path, previous)
                write_atomic(metadata, previous_meta)
            raise
    return service

def supervise(binary, *files):
    """Keep the data and probe processes in one systemd service lifecycle."""
    children = []
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        for path in files:
            if stopping:
                break
            children.append(subprocess.Popen([binary, "run", "-c", path]))
        while not stopping:
            for child in children:
                if child.poll() is not None:
                    return child.returncode or 1
            time.sleep(.2)
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
    return 0


if __name__ == "__main__":
    sys.exit(supervise(*sys.argv[1:]))
