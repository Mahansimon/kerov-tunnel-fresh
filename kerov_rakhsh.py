"""Provision the bundled native Rakhsh core as a Kerov Layer 4 tunnel."""
import base64
import fcntl
import hmac
import json
from pathlib import Path
import re
import subprocess


TRANSPORTS = (
    ("tcp", "Encrypted stream over TCP"), ("tls", "TLS over TCP"),
    ("ws", "WebSocket"), ("wss", "Secure WebSocket"),
    ("quic", "QUIC"), ("quicv2", "QUIC v2"), ("kcp", "KCP over UDP"),
)
CARRIERS = dict(TRANSPORTS)
UDP_CARRIERS = ("quic", "quicv2", "kcp")
CASES = tuple(("rakhsh", carrier, direction) for carrier in CARRIERS for direction in ("reverse", "direct"))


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


def config(cfg, side, *, local=False):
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
    listener_ip = kerov._added_ipv4(cfg[f"{listener_side}_ip"])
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
        "carrier":carrier, "lanes":lanes, "resume":resume, "encryption":"full",
        "token":base64.b64encode(hmac.digest(seed, b"kerov/rakhsh/token", "sha256")).decode("ascii"),
        "static_secret":key, "peer_public":peer_public,
    }
    listening = side == listener_side
    endpoint = f"{listener_ip}:{carrier_port}"
    if listening:
        options["tunnel_listen"] = f"0.0.0.0:{carrier_port}"
    else:
        options["tunnel_connect"] = endpoint
    if carrier in ("ws", "wss"):
        options["ws_credential"] = hmac.digest(seed, b"kerov/rakhsh/websocket", "sha256").hex()
    lines = [f"{key} = {json.dumps(value)}" for key, value in options.items()]
    reserved = set()
    if listening:
        reserved.add(("udp" if carrier in UDP_CARRIERS else "tcp", carrier_port))
    sockets = set(reserved)
    for row in cfg["ports"]:
        for kind in (("tcp", "udp") if row["proto"] == "both" else (row["proto"],)):
            port = row["bind"]
            if port == 7777 or (role == "entry" and (kind, port) in sockets):
                raise ValueError("Each Rakhsh local port must be distinct per protocol and outside the panel port.")
            if role == "entry":
                sockets.add((kind, port))
                lines += ["", "[[forward]]", f'listen = "{bind}:{port}"',
                          f'target = "127.0.0.1:{row["target"]}"', f"udp = {str(kind == 'udp').lower()}"]
    return role, endpoint, "\n".join(lines) + "\n", sockets


def deploy(cfg, side, link="", *, checked=True):
    import kerov
    role, endpoint, contents, sockets = config(cfg, side)
    binary = kerov.core_executable("rakhsh")
    if not Path(binary).is_file():
        raise FileNotFoundError("Rakhsh is missing. Install the bundled Linux amd64 core.")
    name = cfg["name"]
    service = f"kerov-rakhsh-{name}"
    path = kerov.KEROV_ETC / "rakhsh" / f"{name}.toml"
    unit = kerov.SYSTEMD_DIR / f"{service}.service"
    metadata = kerov.META_DIR / f"{name}.json"
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (path.parent / ".deploy.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        existing = metadata.is_file()
        if existing:
            meta = json.loads(metadata.read_text())
            if meta["engine"] != "rakhsh" or meta["role"] != side or not unit.is_file():
                raise ValueError("This name belongs to a different tunnel.")
            if kerov.run_cmd(["systemctl", "is-active", "--quiet", service]).returncode == 0:
                raise ValueError("Stop the local Rakhsh service before replacing its configuration.")
        elif path.exists() or unit.exists():
            raise ValueError("A partial Rakhsh instance with this name already exists.")
        kerov._check_added_listeners(sockets)
        previous = path.read_bytes() if existing else None
        from kerov_balance import write_atomic
        try:
            write_atomic(path, contents.encode())
            check = subprocess.run([binary, "check", "-c", str(path)], capture_output=True, text=True, timeout=10)
            if check.returncode:
                raise ValueError(kerov._bench_log_excerpt(check.stderr or check.stdout, cfg, limit=300))
            if existing:
                kerov.run_cmd(["systemctl", "start", service], check=checked)
            else:
                kerov.write_systemd(service, f"Rakhsh ({role}/{name})", f"{binary} run -c {path}",
                                    check=checked, exec_type=True,
                                    service_lines=("UMask=0077", "NoNewPrivileges=yes", "IPAccounting=yes",
                                                   "ProtectSystem=full", "ProtectHome=yes", "PrivateTmp=yes"))
            kerov.save_meta(dict(name=name, engine="rakhsh", direction=cfg["direction"], transport=cfg["transport"],
                                 role=side, endpoint=endpoint, service=service, config=str(path),
                                 sync_link=link or kerov.encode_link("kerov", cfg)))
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            if previous is None:
                kerov.run_cmd(["systemctl", "disable", "--now", service])
                path.unlink(missing_ok=True)
                metadata.unlink(missing_ok=True)
                unit.unlink(missing_ok=True)
                kerov.run_cmd(["systemctl", "daemon-reload"])
            else:
                write_atomic(path, previous)
            raise
    return service
