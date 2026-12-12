"""Overal-Tun 6.0 transport integration using the pinned upstream FRP engine."""
import base64
import datetime
import http.client
import fcntl
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import subprocess
import threading
import sqlite3
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager



ENGINE = "overal"
TRANSPORTS = (
    ("tls", "FRP over TCP with TLS"),
    ("wss", "FRP WebSocket with TLS"),
    ("quic", "FRP QUIC over UDP"),
    ("kcp", "FRP KCP with TLS over UDP"),
    ("stealth", "Stealth Pro+ with two Nginx instances"),
    ("faketcp", "QUIC over udp2raw FakeTCP"),
    ("raw-icmp", "QUIC over udp2raw ICMP"),
    ("raw-udp", "QUIC over udp2raw UDP"),
)
CASES = tuple((ENGINE, name, "reverse") for name, _ in TRANSPORTS)
RAW = {"faketcp": "faketcp", "raw-icmp": "icmp", "raw-udp": "udp"}
PROFILES = {
    "medium": {False: (25, 200), True: (15, 120)},
    "turbo": {False: (50, 400), True: (30, 300)},
    "advanced": {False: (100, 600), True: (60, 500)},
}
CIPHERS = ("none", "xor", "aes128cbc")
AUTH = ("crc32", "md5", "hmac_sha1", "none")
SHIELD = ("off", "combo", "fake", "frag")
SHIELD_CARRIERS = ("tls", "wss", "stealth")



def defaults(cfg):
    """Populate fields editable on older sync links without rewriting them."""
    settings = dict(overal_shared=False, overal_acme="manual", overal_acme_email="",
                    overal_failover=False, overal_raw_secret="", overal_icmp_global_lock=False,
                    overal_ip_lock="", overal_shield="off", overal_shield_sni="www.aparat.com",
                    overal_shield_ttl=4, overal_shield_badsum=True, overal_decoy="",
                    overal_domain="", overal_mode="advanced", overal_cipher="none", overal_auth="crc32",
                    overal_mux=cfg.get("transport") not in ("tls", "wss"))
    return {**settings, **cfg}


def shared_stealth(cfg):
    return cfg.get("transport") == "stealth" and cfg.get("overal_shared") is True

def options(cfg):
    import kerov
    cfg = kerov._validate_cfg(cfg)
    if (cfg["engine"], cfg["transport"], cfg["direction"]) not in CASES:
        raise ValueError("Overal-Tun supports Reverse with an Overal-Tun transport.")
    transport = cfg["transport"]
    kerov._added_ipv4(cfg["iran_ip"])
    port = cfg["tunnel_port"]
    if port == 7777:
        raise ValueError("Port 7777 is reserved for the Kerov panel.")
    seed = bytes.fromhex(kerov._added_secret(cfg["psk"], 64))
    mode = cfg.get("overal_mode", "advanced")
    mux = cfg.get("overal_mux", transport not in ("tls", "wss"))
    if mode not in PROFILES or type(mux) is not bool:
        raise ValueError("Set the Overal-Tun speed profile and TCP mux.")
    cipher, auth = cfg.get("overal_cipher", "none"), cfg.get("overal_auth", "crc32")
    if cipher not in CIPHERS or auth not in AUTH:
        raise ValueError("Invalid udp2raw cipher or authentication mode.")
    domain = cfg.get("overal_domain", "")
    if not isinstance(domain, str) or (domain and not re.fullmatch(
            r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", domain)):
        raise ValueError("Enter a valid certificate hostname.")
    if domain and transport in RAW:
        raise ValueError("Raw transports use their paired TLS certificate.")
    for key in ("overal_shared", "overal_failover", "overal_icmp_global_lock"):
        if type(cfg.get(key, False)) is not bool:
            raise ValueError(f"{key} must be a switch.")
    if shared_stealth(cfg) and not domain:
        raise ValueError("Shared Stealth Pro+ requires a public hostname and certificate.")
    if cfg.get("overal_failover") and transport not in ("tls", "wss"):
        raise ValueError("Protocol fallback is available with TLS, WSS and Stealth Pro+.")
    if cfg.get("overal_raw_secret"):
        kerov._added_secret(cfg["overal_raw_secret"], 64)
    if cfg.get("overal_acme", "manual") not in ("manual", "standalone", "webroot"):
        raise ValueError("Choose a supported ACME mode.")
    endpoints = set()
    rows = cfg.get("ports", [])
    if not 1 <= len(rows) <= 50:
        raise ValueError("Configure between one and fifty forwarding rules.")
    for row in rows:
        bind = int(row["bind"])
        for protocol in ("tcp", "udp") if row["proto"] == "both" else (row["proto"],):
            endpoint = protocol, bind
            if bind in (port, 7777) or endpoint in endpoints:
                raise ValueError("Forwarding ports must be unique per protocol and separate from the carrier and panel.")
            endpoints.add(endpoint)
    return seed, endpoints, domain.lower(), mux, PROFILES[mode][mux], cipher, auth



def allowed_peers(cfg):
    value = cfg.get("overal_ip_lock", "")
    if not isinstance(value, str):
        raise ValueError("IP Lock expects a comma-separated list of IPv4 addresses.")
    if value.strip().lower() == "auto":
        value = cfg.get("foreign_ip") or ""
        if not value:
            raise ValueError("IP Lock auto needs a configured Foreign IPv4 address.")
    peers = []
    for address in value.split(","):
        if address.strip():
            ip = ipaddress.IPv4Address(address.strip())
            if ip.is_unspecified or ip.is_multicast:
                raise ValueError("IP Lock requires unicast IPv4 addresses.")
            if str(ip) not in peers:
                peers.append(str(ip))
    if len(peers) > 20:
        raise ValueError("Enter at most twenty IP Lock peer addresses.")
    if peers and cfg["transport"] == "raw-icmp" and not cfg.get("overal_icmp_global_lock"):
        raise ValueError("Raw ICMP uses a server-wide incoming echo rule. Enable the ICMP echo lock explicitly.")
    return peers


def firewall(cfg, side, cleanup):
    peers = allowed_peers(cfg)
    if side != "iran" or not peers or cfg["transport"] == "stealth":
        return
    tool = shutil.which("iptables")
    if tool is None:
        raise FileNotFoundError("IP Lock requires iptables.")
    command = [tool, "-w", "5", "-t", "raw"]
    chain = "KVOT-" + hashlib.sha256(cfg["name"].encode()).hexdigest()[:16]
    port = str(cfg["tunnel_port"])
    carrier = cfg["transport"]
    protocols = ("tcp", "udp") if carrier in ("quic", "kcp") else ("udp",) if carrier == "raw-udp" else ("tcp",)
    local = ["-m", "addrtype", "--dst-type", "LOCAL", "-j", chain]
    if carrier == "raw-icmp":
        lock = cleanup.enter_context(Path("/run/kerov-overal-icmp.lock").open("a"))
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("A different Overal-Tun instance already owns the host-wide ICMP lock.") from error
        matches = [["PREROUTING", "-p", "icmp", "--icmp-type", "echo-request", *local]]
    else:
        matches = [["PREROUTING", "-p", proto, "--dport", port, *local] for proto in protocols]

    def remove():
        for match in matches:
            subprocess.run([*command, "-D", *match], capture_output=True, timeout=8)
        for action in ("-F", "-X"):
            subprocess.run([*command, action, chain], capture_output=True, timeout=8)

    # Reclaim rules that may have survived an unclean process exit.
    remove()
    subprocess.run([*command, "-N", chain], check=True, capture_output=True, timeout=8)
    cleanup.callback(remove)
    for peer in ("127.0.0.0/8", *peers):
        subprocess.run([*command, "-A", chain, "-s", peer, "-j", "RETURN"],
                       check=True, capture_output=True, timeout=8)
    subprocess.run([*command, "-A", chain, "-j", "DROP"], check=True, capture_output=True, timeout=8)
    for match in matches:
        subprocess.run([*command, "-I", *match], check=True, capture_output=True, timeout=8)


def shield_settings(cfg):
    mode = cfg.get("overal_shield", "off")
    hostname = cfg.get("overal_shield_sni", "www.aparat.com")
    ttl = cfg.get("overal_shield_ttl", 4)
    badsum = cfg.get("overal_shield_badsum", True)
    if mode not in SHIELD or type(ttl) is not int or not 1 <= ttl <= 15 or type(badsum) is not bool:
        raise ValueError("Invalid NFQUEUE mode, TTL or checksum setting.")
    if not isinstance(hostname, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,119}", hostname):
        raise ValueError("Enter a valid NFQUEUE hostname.")
    if mode != "off" and cfg["transport"] not in SHIELD_CARRIERS:
        raise ValueError("The NFQUEUE shield is available with TLS, WSS and Stealth Pro+.")
    return mode, hostname, ttl, badsum


def start_shield(cfg, side, directory, cleanup, env, log):
    from kerov_balance import write_atomic
    mode, hostname, ttl, badsum = shield_settings(cfg)
    if mode == "off" or side != "foreign":
        return None
    tool = shutil.which("iptables")
    if tool is None:
        raise FileNotFoundError("The NFQUEUE shield needs iptables and Linux NFQUEUE.")
    queue = str(12000 + secrets.randbelow(48000))
    ip = str(ipaddress.IPv4Address(cfg["iran_ip"]))
    port = str(cfg["tunnel_port"])
    config, stats = directory / "shield.conf", directory / "shield.json"
    values = dict(SPOOF_MODE=mode, SPOOF_SNI=hostname, SPOOF_TTL=ttl, SPOOF_BADSUM=int(badsum),
                  SPOOF_QNUM=queue, SPOOF_PEER=ip)
    write_atomic(config, "".join(f"{key}={value}\n" for key, value in values.items()).encode())
    daemon = Path(__file__).with_name("kerov_overal_shield.py")
    process = subprocess.Popen([sys.executable, str(daemon), str(config), str(stats)],
                               stdout=log, stderr=subprocess.STDOUT if log is not None else None, env=env)
    cleanup.callback(_stop, process, False)
    deadline = time.monotonic() + 6
    while not stats.exists():
        if process.poll() is not None or time.monotonic() >= deadline:
            raise RuntimeError("The NFQUEUE shield could not bind a kernel queue.")
        time.sleep(.05)
    command = [tool, "-w", "5", "-t", "mangle"]
    match = ["OUTPUT", "!", "-o", "lo", "-p", "tcp", "-d", ip, "--dport", port,
             "-m", "mark", "!", "--mark", "0x40000000", "--tcp-flags", "PSH,ACK", "PSH,ACK",
             "-m", "length", "--length", "80:1500", "-m", "comment", "--comment", f"kerov-overal-{cfg['name']}",
             "-j", "NFQUEUE", "--queue-num", queue, "--queue-bypass"]
    subprocess.run([*command, "-I", *match], check=True, capture_output=True, timeout=8)
    cleanup.callback(subprocess.run, [*command, "-D", *match], capture_output=True, timeout=8)
    return process

def binaries():
    import kerov
    return kerov.BINS[ENGINE], kerov.BINS["overal-client"]


def problem(transport=None):
    if any(not os.access(path, os.X_OK) for path in binaries()):
        return "Install the bundled Overal-Tun FRP server and client on both hosts."
    if transport is not None:
        try:
            import cryptography  # noqa: F401
        except ImportError:
            return "Install python3-cryptography for Overal-Tun TLS."
    if transport == "stealth" and not shutil.which("nginx"):
        return "Stealth Pro+ needs Nginx on both hosts."
    if transport in RAW:
        import kerov
        if not os.access(kerov.BINS["udp2raw"], os.X_OK) or not shutil.which("iptables"):
            return "Raw Overal-Tun transports need the bundled udp2raw and iptables."
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP):
                pass
        except OSError:
            return "Raw Overal-Tun transports need Linux raw sockets (CAP_NET_RAW)."
    return ""


def derive(seed, purpose):
    return hmac.digest(seed, ("kerov/overal/" + purpose).encode(), "sha256")


def paired_certificate(seed, directory, server):
    """Derive a private per-tunnel trust anchor from the pairing secret."""
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.x509.oid import NameOID
    from kerov_balance import write_atomic
    key = Ed25519PrivateKey.from_private_bytes(derive(seed, "certificate"))
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "overal.kerov.internal")])
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(int.from_bytes(derive(seed, "serial")[:19], "big") or 1)
            .not_valid_before(datetime.datetime(2025, 1, 1))
            .not_valid_after(datetime.datetime(2125, 1, 1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("overal.kerov.internal")]), critical=False)
            .sign(key, None))
    cert_path, key_path = directory / "frp.crt", directory / "frp.key"
    write_atomic(cert_path, cert.public_bytes(serialization.Encoding.PEM))
    if server:
        write_atomic(key_path, key.private_bytes(serialization.Encoding.PEM,
                                                  serialization.PrivateFormat.PKCS8,
                                                  serialization.NoEncryption()))
    return "overal.kerov.internal", cert_path, key_path


def local_port(excluded, socktype=socket.SOCK_STREAM):
    for _ in range(20):
        with socket.socket(socket.AF_INET, socktype) as sock:
            sock.bind(("127.0.0.1", 0))
            value = sock.getsockname()[1]
        if value not in excluded:
            return value
    raise RuntimeError("Could not allocate an Overal-Tun loopback port.")


def nginx_config(server, directory, public, remote, internal, host, cert, key, path, edge_key, peers, decoy, *, fragment=False, access_path=None):
    connection = """
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400s;
        proxy_send_timeout 86400s;
        proxy_buffering off;
        proxy_request_buffering off;
        proxy_socket_keepalive on;
"""
    if server:
        peer_log = f'access_log "{access_path}" kerov_peer if=$kerov_upgrade;' if access_path else ""
        lock = " ".join(f"allow {peer};" for peer in peers) + " deny all;" if peers else ""
        cover = """
    location = / { default_type text/html; return 200 '<!doctype html><title>Welcome</title><h1>Welcome</h1>'; }
    location / { return 404; }
""" if not decoy else f"""
    location / {{
        proxy_pass {decoy};
        proxy_ssl_server_name on;
        proxy_ssl_verify on;
        proxy_ssl_trusted_certificate /etc/ssl/certs/ca-certificates.crt;
        proxy_set_header Host $proxy_host;
    }}
"""
        site = f"""
    listen {public} ssl;
    ssl_certificate "{cert}";
    ssl_certificate_key "{key}";
    server_name {host};
    ssl_protocols TLSv1.2 TLSv1.3;
    location = {path} {{
        {lock}
        {peer_log}
        if ($http_upgrade != "websocket") {{ return 404; }}
        if ($http_x_edge_key != "{edge_key}") {{ return 404; }}
        rewrite ^ /~!frp break;
        proxy_pass http://127.0.0.1:{internal};
        {connection}
    }}
    {cover}
"""
    else:
        site = f"""
    listen 127.0.0.1:{internal};
    location = /~!frp {{
        rewrite ^ {path} break;
        proxy_pass https://{remote}:{public};
        proxy_ssl_server_name on;
        proxy_ssl_name {host};
        proxy_ssl_verify on;
        proxy_ssl_verify_depth 3;
        proxy_ssl_trusted_certificate "{cert}";
        proxy_set_header Host {host};
        proxy_set_header X-Edge-Key "{edge_key}";
        {connection}
    }}
    location / {{ return 404; }}
"""
    if fragment:
        return "server {" + site + "}\n"
    return f"""daemon off;
master_process off;
error_log stderr warn;
pid "{directory / 'nginx.pid'}";
events {{ worker_connections 16384; }}
http {{
    access_log off;
    log_format kerov_peer '$status $remote_addr';
    map $status $kerov_upgrade {{ 101 1; default 0; }}
    server_tokens off;
    client_body_temp_path "{directory / 'client-body'}";
    proxy_temp_path "{directory / 'proxy'}";
    fastcgi_temp_path "{directory / 'fastcgi'}";
    uwsgi_temp_path "{directory / 'uwsgi'}";
    scgi_temp_path "{directory / 'scgi'}";
    server {{{site}}}
}}
"""


def plan(cfg, side, directory, *, metrics=False):
    import kerov
    from kerov_balance import write_atomic
    seed, endpoints, domain, mux, (pool, maximum), cipher, auth = options(cfg)
    peers = allowed_peers(cfg)
    shield_settings(cfg)
    decoy = cfg.get("overal_decoy", "")
    if not isinstance(decoy, str) or (decoy and not re.fullmatch(
            r"https://[A-Za-z0-9][A-Za-z0-9.-]{0,252}(?::[0-9]{1,5})?(?:/[A-Za-z0-9/._~-]*)?", decoy)):
        raise ValueError("The cover URL must use HTTPS and a valid host.")
    transport = cfg["transport"]
    if side not in ("iran", "foreign"):
        raise ValueError("Choose the Iran or Foreign server.")
    missing = problem(transport)
    if missing:
        raise FileNotFoundError(missing)
    server = side == "iran"
    port, peer = cfg["tunnel_port"], kerov._added_ipv4(cfg["iran_ip"])
    token = derive(seed, "frp-token").hex()
    raw_mode = RAW.get(transport)
    wrapped = bool(raw_mode or transport == "stealth")
    bind = "127.0.0.1" if wrapped else "0.0.0.0"
    public = "127.0.0.1" if cfg.get("balance_local") or cfg.get("group_member") else "0.0.0.0"
    host, cert, key = paired_certificate(seed, directory, server) if not domain else (
        domain, Path("/etc/letsencrypt/live") / domain / "fullchain.pem" if server else Path("/etc/ssl/certs/ca-certificates.crt"),
        Path("/etc/letsencrypt/live") / domain / "privkey.pem")
    if domain and server and not (cert.is_file() and key.is_file()):
        raise FileNotFoundError(f"Issue or install the certificate for {domain} on Iran.")
    internal = (local_port({port, *(value for _, value in endpoints)},
                           socket.SOCK_DGRAM if raw_mode else socket.SOCK_STREAM)
                if wrapped else port)
    protocol = "quic" if raw_mode else {"tls":"tcp", "wss":"websocket", "stealth":"websocket"}.get(transport, transport)
    common = [
        f'auth.token = "{token}"',
        f'transport.tcpMux = {str(mux).lower()}',
        'transport.heartbeatTimeout = 120',
        'transport.quic.keepalivePeriod = 10',
        'transport.quic.maxIdleTimeout = 60',
        'log.to = "console"',
        'log.disablePrintColor = true',
    ]
    tls = str(transport != "stealth").lower()
    helpers = []
    if server:
        ports = ", ".join(f"{{ single = {p} }}" for p in sorted({p for _, p in endpoints}))
        lines = [
            f'bindAddr = "{bind}"', f'bindPort = {internal}', f'proxyBindAddr = "{public}"',
            f'allowPorts = [{ports}]', f'transport.maxPoolCount = {maximum}',
            f'transport.tls.force = {tls}',
        ]
        if transport != "stealth":
            lines += [f'transport.tls.certFile = {json.dumps(str(cert))}',
                      f'transport.tls.keyFile = {json.dumps(str(key))}']
        if protocol in ("quic", "kcp"):
            lines.append(f'{protocol}BindPort = {internal}')
        if protocol == "quic":
            lines.append("transport.quic.maxIncomingStreams = 100000")
    else:
        address = "127.0.0.1" if wrapped else peer
        client_id = cfg.get("overal_client")
        if client_id is None:
            machine = Path("/etc/machine-id")
            client_id = machine.read_text().strip() if machine.is_file() else socket.gethostname()
        user = hmac.digest(seed, ("client/" + client_id).encode(), "sha256").hex()[:20]
        lines = [
            f'serverAddr = "{address}"', f'serverPort = {internal}', 'loginFailExit = false',
            f'user = "k{user}"', f'transport.protocol = "{protocol}"',
            f'transport.poolCount = {pool}', f'transport.tls.enable = {tls}',
            'transport.dialServerTimeout = 5', 'transport.dialServerKeepalive = 60',
        ]
        if transport != "stealth":
            lines += [f'transport.tls.serverName = "{host}"',
                      f'transport.tls.trustedCaFile = {json.dumps(str(cert))}']
        if protocol == "tcp":
            lines.append("transport.tls.disableCustomTLSFirstByte = true")
    lines += common
    if metrics:
        dashboard = local_port({internal, port, *(value for _, value in endpoints)})
        password = secrets.token_hex(24)
        lines += ['webServer.addr = "127.0.0.1"', f'webServer.port = {dashboard}',
                  'webServer.user = "kerov"', f'webServer.password = "{password}"']
        write_atomic(directory / "dashboard.json", json.dumps({"port":dashboard, "password":password}).encode())
    if not server:
        for row in cfg["ports"]:
            for kind in ("tcp","udp") if row["proto"] == "both" else (row["proto"],):
                remote, target = int(row["bind"]), int(row["target"])
                lines += ["", "[[proxies]]", f'name = "{kind}-{remote}"', f'type = "{kind}"',
                          'localIP = "127.0.0.1"', f'localPort = {target}', f'remotePort = {remote}']
                if kind == "tcp":
                    lines += [f'loadBalancer.group = "g{remote}"', f'loadBalancer.groupKey = "{token}"']
    if transport == "stealth":
        shared = server and shared_stealth(cfg)
        nginx = directory / ("gateway.site" if shared else "nginx.conf")
        write_atomic(nginx, nginx_config(server, directory, port, peer, internal, host, cert, key,
                                        "/api/v2/edge/" + derive(seed, "edge-path").hex()[:20],
                                        derive(seed, "edge-header").hex()[:32], peers, decoy, fragment=shared,
                                        access_path=(directory / "gateway.peers") if metrics and server else None).encode())
        if not shared:
            helpers.append([shutil.which("nginx"), "-p", str(directory), "-c", str(nginx)])
    if raw_mode:
        raw = directory / "udp2raw.conf"
        addresses = (f"0.0.0.0:{port}", f"127.0.0.1:{internal}") if server else (
            f"127.0.0.1:{internal}", f"{peer}:{port}")
        raw_seed = bytes.fromhex(cfg["overal_raw_secret"]) if cfg.get("overal_raw_secret") else seed
        args = ["-s" if server else "-c", f"-l {addresses[0]}", f"-r {addresses[1]}",
                "-k " + derive(raw_seed, "raw-key").hex()[:24], f"--raw-mode {raw_mode}",
                f"--cipher-mode {cipher}", f"--auth-mode {auth}", "-a", "--fix-gro", "--log-level 3"]
        if raw_mode == "faketcp":
            args.append("--seq-mode 4")
        write_atomic(raw, ("\n".join(args) + "\n").encode())
        helpers.append([kerov.BINS["udp2raw"], "--conf-file", str(raw)])
    config = directory / "frp.toml"
    write_atomic(config, ("\n".join(lines) + "\n").encode())
    binary = binaries()[0 if server else 1]
    check = subprocess.run([binary, "verify", "-c", str(config)], capture_output=True, text=True, timeout=8)
    if check.returncode:
        raise ValueError("Overal-Tun configuration rejected: " + kerov._bench_log_excerpt(check.stderr or check.stdout, cfg))
    return [[binary, "-c", str(config)], *helpers]


def _stop(process, raw):
    if process.poll() is None:
        process.send_signal(signal.SIGINT if raw else signal.SIGTERM)
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


@contextmanager
def endpoint(cfg, side, parent, *, log=None, metrics=False, archive=None, with_directory=False):
    from kerov_overal_ops import PROFILES, tail_process
    with tempfile.TemporaryDirectory(prefix="overal-", dir=parent) as tmp, ExitStack() as cleanup:
        children = []
        env = dict(os.environ)
        env.pop("http_proxy", None)  # FRP must dial the configured peer directly.
        env["GOGC"] = str(PROFILES[cfg.get("overal_mode", "advanced")]["gc"])
        commands = plan(cfg, side, Path(tmp), metrics=metrics)
        firewall(cfg, side, cleanup)
        if shield := start_shield(cfg, side, Path(tmp), cleanup, env, log):
            children.append(shield)
        for number, args in enumerate(commands):
            capture = archive is not None and number == 0
            process = subprocess.Popen(args, stdout=subprocess.PIPE if capture else log,
                                       stderr=subprocess.STDOUT if capture or log is not None else None,
                                       env=env, text=capture, errors="replace" if capture else None)
            if capture:
                reader = threading.Thread(target=tail_process, args=(process, archive), daemon=True)
                reader.start()
                cleanup.callback(reader.join, 2)
            cleanup.callback(_stop, process, "--conf-file" in args)
            children.append(process)
        time.sleep(.45)
        if any(child.poll() is not None for child in children):
            raise RuntimeError(f"Overal-Tun {cfg['transport']} exited during startup.")
        if side == "iran" and shared_stealth(cfg):
            from kerov_overal_gateway import register
            cleanup.enter_context(register(Path(tmp), cfg["overal_domain"].lower(), cfg["tunnel_port"]))
        yield (children, Path(tmp)) if with_directory else children


@contextmanager
def trial(cfg, side, parent):
    import kerov
    with tempfile.TemporaryDirectory(prefix="overal-log-", dir=parent) as tmp:
        log_path = Path(tmp) / "core.log"
        with log_path.open("wb") as log:
            try:
                with endpoint(cfg, side, parent, log=log):
                    yield lambda: kerov._bench_core_log(log_path, cfg)
            except RuntimeError as error:
                raise RuntimeError(f"{error} {kerov._bench_core_log(log_path, cfg)}".strip()) from error


def deploy(cfg, side, link=None, *, update=False):
    import kerov
    from kerov_balance import write_atomic
    _, endpoints, *_ = options(cfg)
    allowed_peers(cfg)
    shield_settings(cfg)
    name = cfg["name"]
    service = f"kerov-overal-{name}"
    path = kerov.KEROV_ETC / ENGINE / f"{name}.json"
    meta = kerov.META_DIR / f"{name}.json"
    unit = kerov.SYSTEMD_DIR / f"{service}.service"
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (path.parent / ".deploy.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if any(item.is_symlink() for item in (path, meta, unit)):
            raise ValueError("Invalid Overal-Tun instance paths.")
        present = (path.exists(), meta.exists(), unit.exists())
        if any(present) and not (update and all(present)):
            raise ValueError("This name already has a managed instance or partial installation.")
        if update:
            previous_meta = json.loads(meta.read_text())
            if previous_meta.get("engine") != ENGINE or previous_meta.get("role") != side:
                raise ValueError("This name belongs to another instance.")
            if not kerov.run_cmd(["systemctl", "is-active", "--quiet", service]).returncode:
                raise ValueError("Stop the Overal-Tun service before replacing its configuration.")
        if side == "iran" and cfg.get("overal_acme", "manual") != "manual":
            from kerov_overal_ops import certificate
            certificate(cfg)
        if side == "iran":
            control = {"tls":"tcp", "wss":"tcp", "quic":"udp", "kcp":"udp",
                       "stealth":"tcp", "faketcp":"tcp", "raw-udp":"udp"}
            if (carrier := control.get(cfg["transport"])) and not shared_stealth(cfg):
                endpoints.add((carrier, cfg["tunnel_port"]))
                if carrier == "udp" and cfg["transport"] in ("quic", "kcp"):
                    endpoints.add(("tcp", cfg["tunnel_port"]))
            kerov._check_added_listeners(endpoints)
        with tempfile.TemporaryDirectory(prefix="kerov-overal-check-") as directory:
            plan(cfg, side, Path(directory))
        previous = path.read_bytes() if update else None
        try:
            write_atomic(path, json.dumps(cfg).encode())
            if update:
                kerov.run_cmd(["systemctl", "start", service], check=True)
            else:
                command = f'/usr/bin/python3 "{Path(__file__).resolve()}" "{path}" {side}'
                kerov.write_systemd(service, f"Overal-Tun ({name}/{cfg['transport']})", command, check=True,
                                    service_lines=("Type=notify", "NotifyAccess=main", "TimeoutStartSec=30",
                                                   "TimeoutStopSec=15", "KillMode=mixed", "UMask=0077",
                                                   f"RuntimeDirectory={service}", "RuntimeDirectoryMode=0700",
                                                   "IPAccounting=yes", "Environment=GOGC=400"))
            kerov.save_meta(dict(name=name, engine=ENGINE, direction="reverse", transport=cfg["transport"],
                                 role=side, service=service, config=str(path),
                                 endpoint=f'{cfg["iran_ip"]}:{cfg["tunnel_port"]}',
                                 sync_link=link or kerov.encode_link("kerov", cfg)))
        except BaseException:
            if update:
                kerov.run_cmd(["systemctl", "stop", service], check=True)
                write_atomic(path, previous)
            else:
                if unit.exists():
                    stopped = kerov.run_cmd(["systemctl", "disable", "--now", service])
                    if stopped.returncode and not kerov.run_cmd(["systemctl", "is-active", "--quiet", service]).returncode:
                        raise RuntimeError("Could not stop Overal-Tun. Retained instance for recovery.")
                path.unlink(missing_ok=True)
                meta.unlink(missing_ok=True)
                unit.unlink(missing_ok=True)
                kerov.run_cmd(["systemctl", "daemon-reload"])
            raise
    return service




def read_dashboard(directory, api):
    local = json.loads((directory / "dashboard.json").read_text())
    password = local["password"]
    if not re.fullmatch(r"[a-f0-9]{48}", password) or not 1 <= int(local["port"]) <= 65535:
        raise ValueError("Invalid local FRP dashboard credentials.")
    auth = base64.b64encode(f"kerov:{password}".encode()).decode()
    connection = http.client.HTTPConnection("127.0.0.1", local["port"], timeout=2)
    try:
        connection.request("GET", api, headers={"Authorization": f"Basic {auth}"})
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"FRP dashboard returned HTTP {response.status}.")
        return json.loads(response.read(1048576))
    finally:
        connection.close()


def dashboard_usage(directory):
    rows = {}
    for kind in ("tcp", "udp"):
        doc = read_dashboard(directory, f"/api/proxy/{kind}")
        for proxy in doc.get("proxies", []):
            match = re.fullmatch(rf"k[a-f0-9]{{20}}\.{kind}-(\d{{1,5}})", proxy["name"])
            if match is None:
                continue
            port = int(match[1])
            row = rows.setdefault((port, kind), dict(port=port, protocol=kind, received=0, sent=0, connections=0))
            row["received"] += max(0, int(proxy["todayTrafficIn"]))
            row["sent"] += max(0, int(proxy["todayTrafficOut"]))
            row["connections"] += max(0, int(proxy["curConns"]))
    return [rows[key] for key in sorted(rows)]


def usage(tunnel):
    if tunnel["engine"] != ENGINE or tunnel["role"] != "iran":
        raise ValueError("Overal-Tun port usage is collected on Iran.")
    runtime = Path("/run") / f'kerov-overal-{tunnel["name"]}'
    try:
        directory = next(runtime.glob("overal-*/dashboard.json")).parent
        return dashboard_usage(directory)
    except (StopIteration, OSError, http.client.HTTPException, RuntimeError, ValueError, KeyError, TypeError):
        return []

def ssh_target(host, port):
    if not host:
        return None
    try:
        address = ipaddress.IPv4Address(host)
        port = int(port)
    except (TypeError, ValueError) as error:
        raise ValueError("Enter the Foreign SSH IPv4 address and port.") from error
    if address.is_unspecified or address.is_loopback or address.is_multicast or not 1 <= port <= 65535:
        raise ValueError("Enter a reachable Foreign SSH IPv4 address and port.")
    return str(address), port


def pair_ssh(cfg, target, bundle=""):
    """Install the selected release when supplied, then apply the pairing payload."""
    import kerov
    from kerov_overal_ssh import ensure_release, release_source, ssh_command
    address, _ = target
    if address == cfg["iran_ip"]:
        raise ValueError("The SSH target must be the Foreign server.")
    if bundle:
        ensure_release(target, release_source(bundle))
    request = json.dumps({**cfg, "foreign_ip": address})
    command = [*ssh_command(target), "/usr/local/bin/kerov --overal-apply"]
    result = subprocess.run(command, input=request, capture_output=True, text=True, timeout=50)
    if result.returncode:
        raise RuntimeError("Foreign SSH setup failed: " + kerov._bench_log_excerpt(
            result.stderr or result.stdout, cfg, limit=320))
    return f"Overal-Tun started on Foreign ({address})."


def receive_ssh():
    import kerov
    raw = sys.stdin.buffer.read(16385)
    if len(raw) > 16384:
        raise ValueError("Overal-Tun SSH pairing payload is too large.")
    cfg = json.loads(raw)
    if not isinstance(cfg, dict) or cfg.get("balance_local"):
        raise ValueError("Use the automatic balancing workflow for group routes.")
    if not isinstance(cfg.get("name"), str):
        raise ValueError("Invalid Overal-Tun name.")
    path = kerov.KEROV_ETC / ENGINE / f'{cfg["name"]}.json'
    if kerov.SAFE_NAME_RE.fullmatch(cfg["name"]) and not path.is_symlink() and path.is_file():
        saved = json.loads(path.read_text())
        meta = kerov.META_DIR / f'{cfg["name"]}.json'
        if defaults(saved) == defaults(cfg) and meta.is_file() and json.loads(meta.read_text()).get("role") == "foreign":
            service = f'kerov-overal-{cfg["name"]}'
            kerov.run_cmd(["systemctl", "start", service], check=True, timeout=35)
            print(service)
            return
    kerov._protect_instance_name(cfg["name"])
    print(deploy(cfg, "foreign"))

def supervise(path, side):
    from kerov_balance import write_atomic
    from kerov_overal_ops import UsageArchive, cert_revision
    cfg = json.loads(Path(path).read_text())
    running = True
    is_entry = side == "iran"
    address = os.environ.get("NOTIFY_SOCKET")
    parent = os.environ.get("RUNTIME_DIRECTORY")
    alternate = {"tls":"wss", "wss":"tls"}.get(cfg["transport"]) if cfg.get("overal_failover") else None
    active = cfg
    switches = 0

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while running:
        archive = UsageArchive(cfg) if is_entry else None
        cert = cert_revision(cfg) if is_entry else None
        failed_checks = 0
        with endpoint(active, side, parent, metrics=True, archive=archive, with_directory=True) as (children, directory):
            if address:
                if address.startswith("@"):
                    address = "\0" + address[1:]
                with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as notify:
                    notify.sendto(b"READY=1", address)
                address = None
            next_check = time.monotonic() + 6
            while running and all(child.poll() is None for child in children):
                time.sleep(.2)
                if running and time.monotonic() < next_check:
                    continue
                try:
                    if is_entry:
                        archive.observe(dashboard_usage(directory))
                        if cert != cert_revision(cfg):
                            print("Overal-Tun reloading its renewed certificate.", flush=True)
                            break
                    elif running:
                        response = read_dashboard(directory, "/api/status")
                        healthy = any(proxy.get("status") == "running" for proxies in response.values() for proxy in proxies)
                        failed_checks = 0 if healthy else failed_checks + 1
                        write_atomic(directory / "watchdog.json", json.dumps({
                            "carrier":active["transport"], "healthy":healthy, "consecutiveFailures":failed_checks,
                            "switches":switches}).encode())
                except (OSError, sqlite3.Error, http.client.HTTPException, RuntimeError, ValueError, KeyError, TypeError) as error:
                    if not is_entry:
                        failed_checks += 1
                    else:
                        print(f"Overal-Tun usage sample: {error}", flush=True)
                if alternate and failed_checks >= 4:
                    target = alternate if active["transport"] == cfg["transport"] else cfg["transport"]
                    print(f"Overal-Tun watchdog switching to {target} after four failed checks.", flush=True)
                    active = {**cfg, "transport":target}
                    switches += 1
                    break
                next_check = time.monotonic() + (20 if is_entry else 8)
            else:
                return int(running)
    return 0


if __name__ == "__main__":
    sys.exit(supervise(*sys.argv[1:]))
