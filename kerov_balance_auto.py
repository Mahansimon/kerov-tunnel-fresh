"""Pair the servers and provision a Kerov balancing group."""
from contextlib import contextmanager, ExitStack, suppress
import hashlib
from kerov_health import echo_stats, delay_cost, combine_runs
import hmac
import ipaddress
import json
import math
import os
import platform
from pathlib import Path
import re
import secrets
import shutil
import socket
import ssl
import sys
import struct
import subprocess
import threading
import tempfile
import time
import yaml

import kerov
import kerov_balance as balance
import kerov_balance_gre as gre
import kerov_rakhsh as rakhsh
import kerov_overal as overal

ENGINE_TRANSPORTS = {
    "dagger": tuple(name for name, _ in kerov.DAGGER_TRANSPORTS if name not in ("tun", "dc6")),
    "backhaul": tuple(name for name, _ in kerov.BACKHAUL_TRANSPORTS if name != "tun"),
    "brokennode": tuple(name for name, _ in kerov.BROKENNODE_TRANSPORTS if name != "spoof"),
    "paqet": tuple(transport for engine, transport, _ in kerov.BASE_BENCH_CASES if engine == "paqet"),
    "ctunnel": kerov.CTUNNEL_L4 + kerov.CTUNNEL_BALANCE_FRP,
    "rakhsh": tuple(dict(kerov.RAKHSH_TRANSPORTS)),
    "overal": tuple(dict(overal.TRANSPORTS)),
    gre.ENGINE: (gre.TRANSPORT,),
}
CASE_DIRECTIONS = {"dagger":"reverse", "backhaul":"reverse", "brokennode":"reverse",
                   "paqet":"direct", "ctunnel":"reverse", "rakhsh":"reverse", "overal":"reverse", gre.ENGINE:"direct"}
CASES = [(engine, transport, CASE_DIRECTIONS[engine])
         for engine, transports in ENGINE_TRANSPORTS.items() for transport in transports]
CASES += [("ctunnel", transport, "direct") for transport in kerov.CTUNNEL_L4]
CASES += [case for case in kerov.RAKHSH_BENCH_CASES if case[2] == "direct"]
UNIT_PREFIXES = {"dagger":("dc", "json"), "backhaul":("bh", "toml"),
                 "rakhsh":("rakhsh", "toml"), "overal":("overal", "json"), "brokennode":("bn", "json"), "paqet":("pq", "yaml"), "ctunnel":("ct", "env"), gre.ENGINE:("l2", "json")}
PROTOCOL_VERSION = 12
MAX_CONTROL_BYTES = 131072
AUTO_PATHS = 5
PORT_LIMIT = 65535
LINK = "kerov-balance"
CONTROL_TIMEOUT = 300
WORKFLOW_TIMEOUT = 900
TRIAL_PORTS = range(49200, 49264)
LOCAL = "127.0.0.1"
ANY = "0.0.0.0"


def send(conn, **message):
    raw = json.dumps(message, separators=(",", ":")).encode()
    conn.sendall(struct.pack("!I", len(raw)) + raw)


def receive(conn):
    try:
        size, = struct.unpack("!I", kerov._bench_read_exact(conn, 4))
        if not 0 < size <= MAX_CONTROL_BYTES:
            raise ValueError("Invalid group control message length.")
        message = json.loads(kerov._bench_read_exact(conn, size))
    except EOFError as error:
        raise ConnectionError("The paired server disconnected. Check its Load Balancing workflow and pair again.") from error
    except socket.timeout as error:
        raise TimeoutError("The paired server stopped responding. Open its Load Balancing workflow and check the last step.") from error
    if not isinstance(message, dict):
        raise ValueError("Invalid group control message.")
    if message.get("error"):
        raise ValueError(f"Peer: {str(message['error'])[:250]}")
    return message


def expect(conn, action):
    message = receive(conn)
    if message.get("action") != action:
        raise ValueError(f"Unexpected peer response. Expected {action}.")
    return message


def control_link(value):
    prefix = LINK + "://"
    value = value.strip()
    if not value.startswith(prefix) or not re.fullmatch(r"[A-Za-z0-9_-]{1,2048}", value.removeprefix(prefix)):
        raise ValueError("Paste the Kerov Balance pairing link from option 11.")
    import base64
    import zlib
    encoded = value.removeprefix(prefix)
    decoder = zlib.decompressobj()
    raw = decoder.decompress(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)), 2048)
    if not decoder.eof or decoder.unused_data:
        raise ValueError("Invalid balance pairing link.")
    config = json.loads(raw)
    if not isinstance(config, dict):
        raise ValueError("Invalid balance pairing link.")
    config["entry"] = str(ipaddress.IPv4Address(config["entry"]))
    config["port"] = balance.port(config["port"])
    for field in ("token", "pin"):
        if not isinstance(config.get(field), str) or not re.fullmatch(r"[a-f0-9]{64}", config[field]):
            raise ValueError("Invalid balance pairing credential.")
    return config


@contextmanager
def coordinator(entry, port, path, token, publish):
    cert, key = kerov.gen_self_signed_cert("balance-pair", "kerov-balance.local", directory=path)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(cert, key)
    pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(Path(cert).read_text())).hexdigest()
    with socket.create_server((ANY, port), backlog=4) as listener:
        publish(kerov.encode_link(LINK, dict(entry=entry, port=port, token=token, pin=pin)))
        deadline = time.monotonic() + CONTROL_TIMEOUT
        while (remaining := deadline - time.monotonic()) > 0:
            listener.settimeout(remaining)
            try:
                raw, peer = listener.accept()
            except socket.timeout as error:
                raise ValueError("Timed out waiting for the exit server in option 11.") from error
            with raw:
                raw.settimeout(4)
                conn = None
                try:
                    conn = context.wrap_socket(raw, server_side=True)
                    conn.settimeout(4)
                    auth = expect(conn, "pair")
                    if not hmac.compare_digest(str(auth.get("token", "")), token):
                        raise ValueError("Invalid pairing credential.")
                    if auth.get("version") != PROTOCOL_VERSION:
                        send(conn, error="Install the same Kerov version on both servers.")
                        raise ValueError("Incompatible pairing version.")
                except (OSError, EOFError, ValueError):
                    if conn is not None:
                        conn.close()
                    continue
                listener.close()
                with conn:
                    conn.settimeout(WORKFLOW_TIMEOUT)
                    send(conn, action="paired", version=PROTOCOL_VERSION)
                    yield conn, peer[0]
                    return
    raise ValueError("Pairing expired.")


@contextmanager
def peer_connection(config):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # The one-use capability pins this exact certificate below.
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    with socket.create_connection((config["entry"], config["port"]), timeout=15) as raw:
        with context.wrap_socket(raw, server_hostname="kerov-balance.local") as conn:
            digest = hashlib.sha256(conn.getpeercert(binary_form=True)).hexdigest()
            if not hmac.compare_digest(digest, config["pin"]):
                raise ValueError("The balance pairing certificate does not match the link.")
            send(conn, action="pair", token=config["token"], version=PROTOCOL_VERSION)
            if expect(conn, "paired").get("version") != PROTOCOL_VERSION:
                raise ValueError("Install the same Kerov version on both servers.")
            conn.settimeout(WORKFLOW_TIMEOUT)
            yield conn


def available(port=0, host=LOCAL):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((host, port))
        listener.listen(1)
        return listener.getsockname()[1]


def free_port(reserved, host=LOCAL, *, guarded=False):
    for _ in range(32):
        port = available(host=host)
        if port not in reserved and (not guarded or has_carrier_port(port)):
            reserved.add(port)
            return port
    raise ValueError("Unable to allocate a unique internal port.")


UDP_ENGINES = {"dagger", "brokennode", "paqet", "ctunnel", "rakhsh", "overal"}


def supports_udp(engine, carrier):
    return ((engine in UDP_ENGINES and carrier not in kerov.CTUNNEL_BALANCE_FRP)
            or (engine, carrier) == ("backhaul", "tcp"))


def trial_protocol(engine, carrier, requested):
    if engine == "rakhsh" and carrier in rakhsh.DATAGRAMS:
        return "udp"
    return requested if requested == "tcp" or supports_udp(engine, carrier) else "tcp"


def route_config(carrier, name, entry, exit_ip, carrier_port, traffic, target, probe, echo, key, *,
                 engine="dagger", direction=None, protocol="tcp", ipv6=None, probe_carrier=None):
    direction = direction or CASE_DIRECTIONS.get(engine)
    if (engine, carrier, direction) not in CASES or not isinstance(name, str) or not re.fullmatch(r"kb-[a-f0-9]{12}-[1-9][0-9]{0,2}", name):
        raise ValueError("Unknown carrier or invalid group route name.")
    if protocol not in ("tcp", "udp", "both") or (protocol != "tcp" and not supports_udp(engine, carrier)):
        raise ValueError("This carrier does not expose a supported UDP forward.")
    datagram = engine == "rakhsh" and carrier in rakhsh.DATAGRAMS
    if datagram and protocol != "udp":
        raise ValueError("Shabdiz can carry UDP only.")
    if engine == "rakhsh" and carrier == "shabdiz-gre6":
        entry, exit_ip = (rakhsh.peer_ip((ipv6 or (None,None))[i], carrier) for i in (0,1))
    else:
        entry, exit_ip = str(ipaddress.IPv4Address(entry)), str(ipaddress.IPv4Address(exit_ip))
    key = kerov._added_secret(key, 64)
    ports = [dict(bind=balance.port(traffic), target=balance.port(target), proto=protocol)]
    if probe is not None:
        ports.append(dict(bind=balance.port(probe), target=balance.port(echo), proto=protocol))
    cfg = dict(name=name, direction=direction, engine=engine, transport=carrier,
        iran_ip=entry, foreign_ip=exit_ip,
        balance_local=True, psk=key, profile_id=name,
        extra=dict(pool=4), ports=ports)
    if engine != gre.ENGINE:
        cfg["tunnel_port"] = balance.port(carrier_port)
    else:
        _, cfg["iran_tun_ip"], cfg["foreign_tun_ip"], *_ = gre.settings(cfg, "iran")
    if datagram and probe is not None:
        cfg["rakhsh_probe_carrier"] = balance.port(probe_carrier)
        rakhsh.variants(cfg)
    if engine in ("brokennode", "backhaul"):
        cfg.update(token=key[:24], preset=(10, "fast", 10, 3))
    if engine == "backhaul":
        cfg["extra"].update(connection_pool=4, accept_udp=protocol in ("udp", "both"))
    if engine == "paqet":
        cfg.update(key=key, kcp_mode=carrier, conn=4)
    if any(p["bind"] == cfg.get("tunnel_port") for p in ports) or len({p["bind"] for p in ports}) != len(ports):
        raise ValueError("Group carrier and mapping ports must be different.")
    return kerov._validate_cfg(cfg)


def core_binary(engine):
    return kerov.core_executable("ctunnel-engine" if engine == "ctunnel" else engine)


def core_problem(engine):
    if engine == gre.ENGINE:
        return gre.problem()
    if engine == "overal" and (issue := overal.problem()):
        return issue
    path = Path(core_binary(engine))
    machine = platform.machine().lower()
    try:
        if not path.is_file():
            if engine in ("backhaul", "brokennode") and machine in ("aarch64", "arm64"):
                return "The bundled core is amd64. Install a compatible arm64 executable on this server."
            return f"Core executable is missing at {path}."
        if not os.access(path, os.X_OK):
            return f"Core exists but is not executable at {path}."
        with path.open("rb") as binary:
            header = binary.read(20)
        expected = {"x86_64":62,"amd64":62,"aarch64":183,"arm64":183,"armv7l":40}.get(machine)
        if expected and len(header) >= 20 and header.startswith(b"\x7fELF") and header[5] in (1, 2):
            byteorder = "little" if header[5] == 1 else "big"
            if int.from_bytes(header[18:20], byteorder) != expected:
                return f"Core executable architecture does not match server {machine}."
    except OSError as error:
        return f"Could not inspect core: {error.strerror or type(error).__name__}."
    return ""


def core_inventory():
    return {engine for engine in ENGINE_TRANSPORTS if not core_problem(engine)}


def check_core():
    if not core_inventory():
        raise ValueError("Install at least one supported balancing core before pairing.")


def firewall_rules(cfg, side):
    engine, port = cfg["engine"], cfg.get("tunnel_port")
    if engine in ("backhaul", "brokennode", "ctunnel") and side == "iran" and not frp_case(cfg):
        for program in ("iptables", "ip6tables"):
            for protocol in ("tcp", "udp"):
                rule = ["INPUT", "!", "-i", "lo", "-p", protocol, "-m", "multiport", "--dports",
                        ",".join(str(p["bind"]) for p in cfg["ports"]), "-j", "DROP"]
                yield program, "filter", rule
    elif engine == "paqet" and side == "foreign":
        peer = cfg["iran_ip"] + "/32"
        yield "iptables", "raw", ["PREROUTING", "-p", "tcp", "-s", peer, "--dport", str(port), "-j", "NOTRACK"]
        yield "iptables", "raw", ["OUTPUT", "-p", "tcp", "-d", peer, "--sport", str(port), "-j", "NOTRACK"]
        yield "iptables", "mangle", ["OUTPUT", "-p", "tcp", "-d", peer, "--sport", str(port),
                                      "--tcp-flags", "RST", "RST", "-j", "DROP"]


def firewall_commands(cfg, side):
    for program, table, rule in firewall_rules(cfg, side):
        tool = shutil.which(program)
        if not tool:
            raise RuntimeError(f"{program} is required for {cfg['engine']} balancing on this server.")
        command = [tool, "-w", "5", "-t", table]
        rule[-2:-2] = ["-m", "comment", "--comment", cfg["name"]]
        yield [*command, "-I", *rule], [*command, "-D", *rule]


def service_firewall(cfg, side):
    lines = []
    for install, remove in firewall_commands(cfg, side):
        deletion = "-" + " ".join(remove)
        lines += ["ExecStartPre=" + deletion, "ExecStartPre=" + " ".join(install), "ExecStopPost=" + deletion]
    return lines


def frp_case(cfg):
    return cfg["engine"] == "ctunnel" and cfg["transport"] in kerov.CTUNNEL_BALANCE_FRP


def frp_problem():
    if not os.access(kerov.CTUNNEL_HELPER, os.X_OK):
        return "C-Tunnel kernel helper is missing."
    if not os.access("/dev/net/tun", os.R_OK | os.W_OK):
        return "C-Tunnel FRP needs an accessible /dev/net/tun."
    if not shutil.which("ip") or not shutil.which("iptables"):
        return "C-Tunnel FRP requires iproute2 and iptables."
    return ""


def ctunnel_env(cfg, side, *, trial=False):
    name = cfg["name"]
    peer = "foreign" if side == "iran" else "iran"
    values = dict(NAME=name, DEV=f"ct-{name}", KIND=cfg["transport"],
                  ROLE="iran" if side == "iran" else "kharej", REMOTE_IP=cfg[f"{peer}_ip"],
                  LOCAL_IP=ANY, PORT=cfg["tunnel_port"], SECRET=cfg["psk"],
                  REVERSE=int(cfg["direction"] == "reverse"), DIRECT_L4=int(cfg["direction"] == "direct"),
                  FORWARDS=" ".join(f"{p['bind']}={p['target']}" for p in cfg["ports"]) if side == "iran" else "")
    if trial:
        values["NAME"] = f"trial/{name}"
    return "".join(f'{key}="{value}"\n' for key, value in values.items())


def deploy_ctunnel_route(cfg, side, lines):
    name = cfg["name"]
    path = kerov.KEROV_ETC / "ctunnel" / f"{name}.env"
    path.parent.mkdir(parents=True, exist_ok=True)
    unit = f"kerov-ct-{name}"
    if frp_case(cfg):
        kerov._write_private(path, json.dumps(cfg))
        command = f'{sys.executable} {Path(gre.__file__).resolve()} {path} {side}'
        lines.extend(("Type=notify", "NotifyAccess=main", "TimeoutStartSec=75", "TimeoutStopSec=45"))
    else:
        kerov._write_private(path, ctunnel_env(cfg, side))
        command = f'{core_binary("ctunnel")} -config {path}'
        lines.append(f"RuntimeDirectory=ctunnel/l4/ct-{name}")
    kerov.write_systemd(unit, f'C-Tunnel ({name}/{cfg["transport"]})', command, service_lines=lines, check=True)
    listening = "iran" if cfg["direction"] == "reverse" else "foreign"
    kerov.save_meta(dict(name=name, engine="ctunnel", direction=cfg["direction"], transport=cfg["transport"],
                        role=side, service=unit, config=str(path),
                        endpoint=f'{cfg[f"{listening}_ip"]}:{cfg["tunnel_port"]}',
                        sync_link=kerov.encode_link("kerov", cfg)))
    return unit


def deploy_gre_route(cfg, side):
    name = cfg["name"]
    path = kerov.KEROV_ETC / gre.ENGINE / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    kerov._write_private(path, json.dumps(cfg))
    unit = f"kerov-l2-{name}"
    command = [sys.executable, str(Path(gre.__file__).resolve()), str(path), side]
    kerov.write_systemd(unit, f"GRE/IPsec balancing path ({name})", " ".join(command), check=True,
                        service_lines=("Type=notify", "NotifyAccess=main", "TimeoutStartSec=45", "TimeoutStopSec=30"))
    _, local, peer, _, public, _, _, device, _ = gre.settings(cfg, side)
    kerov.save_meta(dict(name=name, engine=gre.ENGINE, direction="direct", transport=gre.TRANSPORT,
                        role="client" if side == "iran" else "server", service=unit, config=str(path),
                        interface=device, endpoint=f"{public} ({local}<->{peer})",
                        sync_link=kerov.encode_link("kerov", cfg)))
    return unit


@contextmanager
def temporary_route(cfg, side, path):
    engine, carrier = cfg["engine"], cfg["transport"]
    if engine == "overal":
        with overal.trial(cfg, side, path) as details:
            yield details
        return
    with tempfile.TemporaryDirectory(prefix="trial-", dir=path) as temp, ExitStack() as cleanup:
        directory = Path(temp)
        adapter = engine == gre.ENGINE or frp_case(cfg)
        command = [sys.executable, str(Path(gre.__file__).resolve())] if adapter else [core_binary(engine)]
        config_flag = "-c"
        env = None
        if adapter:
            contents = json.dumps(cfg)
        elif engine == "dagger":
            _, doc = kerov._dagger_config(cfg, side, cert_directory=directory)
            contents = json.dumps(doc)
            env = dict(os.environ, DC_CHANNEL="offline", DC_VERSION="v4.3.1")
            if side == "iran":
                env["DC_SERVER_PUBLIC_IP"] = cfg["iran_ip"]
        elif engine == "brokennode":
            _, doc = kerov._brokennode_config(cfg, side)
            contents = json.dumps(doc)
        elif engine == "backhaul":
            _, contents = kerov._backhaul_config(cfg, side, tls_directory=directory)
        elif engine == "rakhsh":
            if problem := rakhsh.raw_problem(carrier):
                raise RuntimeError(problem)
            _, _, contents, _ = rakhsh.config(cfg, side, local=True, status_socket=directory / "control.sock")
            command.append("run")
        elif engine == "ctunnel":
            config_flag = "-config"
            contents = ctunnel_env(cfg, side, trial=True)
            cleanup.callback(shutil.rmtree, Path("/run/ctunnel/l4") / f'ct-{cfg["name"]}', ignore_errors=True)
        else:
            _, doc = kerov._paqet_config(cfg, side)
            contents = yaml.safe_dump(doc)
            command.append("run")
        for install, remove in firewall_commands(cfg, side):
            result = subprocess.run(install, capture_output=True, text=True, timeout=7)
            if result.returncode:
                raise RuntimeError(f"Unable to isolate {engine} trial ports: {result.stderr.strip()[:160]}")
            cleanup.callback(subprocess.run, remove, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=7)
        config_file = directory / f"core.{UNIT_PREFIXES[engine][1]}"
        kerov._write_private(config_file, contents)
        log_path = directory / "core.log"
        with log_path.open("w+b") as output:
            args = [str(config_file), side] if adapter else [config_flag, str(config_file)]
            process = subprocess.Popen([*command, *args], env=env,
                                       stdout=output, stderr=subprocess.STDOUT)
            try:
                if adapter:
                    deadline = time.monotonic() + 60
                    while process.poll() is None and "relay ready." not in log_path.read_text(errors="replace"):
                        if time.monotonic() >= deadline:
                            raise RuntimeError(f"{engine}/{carrier} relay startup timed out.")
                        time.sleep(.15)
                else:
                    time.sleep(0.35)
                if process.poll() is not None:
                    detail = kerov._bench_core_log(log_path, cfg)
                    raise RuntimeError(f"{engine} {carrier} could not start: {detail or process.returncode}")
                yield lambda: kerov._bench_core_log(log_path, cfg)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(40 if adapter else 2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


def measure(port, key, *, seconds=25, progress=None, on_error=None):
    def dial(timeout):
        return socket.create_connection((LOCAL, port), timeout=timeout)

    if progress:
        progress("WAITING ECHO", 0)
    if not kerov._await_benchmark_echo(dial, key, seconds, on_error):
        return None
    return kerov._probe_local_port(port, dial=dial, key=key, on_progress=progress, on_echo_error=on_error)


@contextmanager
def udp_trial_echo(port, key, *, allow_finish=False, sample=False):
    # The production health protocol never permits remote shutdown.
    stop = threading.Event()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((LOCAL, port))
        sock.settimeout(0.15)
        responder = balance.DatagramProbe(key)
        responder.connection_made(sock)
        from kerov_health import sample_response
        received = set()
        def loop():
            while not stop.is_set():
                try:
                    data, peer = sock.recvfrom(1001 if sample else 128)
                    if sample and data.startswith(b"KS1Q"):
                        reply = sample_response(data,key,received)
                        if reply:
                            sock.sendto(reply,peer)
                        continue
                    if allow_finish and hmac.compare_digest(data, hmac.digest(key, b"kerov/udp-test/done", "sha256")):
                        stop.set()
                    else:
                        responder.datagram_received(data, peer)
                except socket.timeout:
                    continue
                except OSError:
                    return
        worker = threading.Thread(target=loop, daemon=True)
        worker.start()
        try:
            yield stop
        finally:
            stop.set()
            worker.join(1)


def udp_echo_sample(sock, key, deadline):
    started = time.monotonic()
    marker = balance.UDP_PROBE + secrets.token_bytes(16)
    expected = balance.signature(key, b"R" + marker)
    try:
        sock.send(marker + balance.signature(key, b"Q" + marker))
        while (remaining := deadline - time.monotonic()) > 0:
            sock.settimeout(remaining)
            if hmac.compare_digest(sock.recv(64), expected):
                return (time.monotonic() - started) * 1000
    except OSError:
        pass
    return None


def udp_trial(port, key, timeout=8):
    samples = []
    attempts = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((LOCAL, port))
        warming = time.monotonic() + min(3, timeout / 2)
        while time.monotonic() < warming:
            if udp_echo_sample(sock, key, min(warming, time.monotonic() + 0.4)) is not None:
                break
            time.sleep(.06)
        deadline = time.monotonic() + timeout
        for _ in range(12):
            if time.monotonic() >= deadline:
                break
            attempts += 1
            rtt = udp_echo_sample(sock, key, min(deadline, time.monotonic() + .6))
            if rtt is not None:
                samples.append(rtt)
            time.sleep(.04)
    if not samples:
        return None
    return dict(**echo_stats(samples, attempts-len(samples)), authenticated=len(samples))


def cache_path(entry, peer, protocol):
    identity = hashlib.sha256(f"{entry}|{peer}|{protocol}".encode()).hexdigest()
    return balance.ETC / "balance-results" / f"{identity}.json"


def core_revision(engines):
    inventory = {}
    for engine in engines:
        if engine == gre.ENGINE:
            inventory[engine] = PROTOCOL_VERSION
        else:
            try:
                stat = Path(core_binary(engine)).stat()
                inventory[engine] = [stat.st_size, stat.st_mtime_ns]
            except OSError:
                inventory[engine] = None
    return inventory


def cached_results(path, manifest):
    try:
        data = json.loads(path.read_text())
        if not 0 <= time.time() - data.get("testedAt", 0) <= 3600:
            return []
        recorded = data["manifest"]
        if recorded.get("version") == 8 and manifest["version"] == 9:
            recorded["version"] = 9
            for side in ("local", "remote"):
                if recorded[side].get(gre.ENGINE) == 8:
                    recorded[side][gre.ENGINE] = 9
        if recorded != manifest or not isinstance(data["rows"], list):
            return []
        return [row for row in data["rows"] if isinstance(row, dict)
                and (row.get("engine"), row.get("transport"), row.get("direction")) in CASES
                and row.get("display_status") in kerov.BENCH_TERMINAL_STATES
                and all(type(row.get(field)) in (int, float) and math.isfinite(row[field]) and row[field] >= 0
                        for field in ("mbps", "ul_mbps", "loss"))
                and (row.get("display_status") not in ("OK", "UNSTABLE")
                     or all(type(row.get(field)) in (int, float) and math.isfinite(row[field]) and row[field] >= 0
                            for field in ("rtt", "jitter")))
                and (row.get("udp") is None or isinstance(row["udp"], dict)
                     and type(row["udp"].get("authenticated")) is int)]
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return []


def trial_measure(conn, path, index, engine, carrier, direction, name, entry, peer, carrier_port, bind, key, board,
                  protocol="tcp", *, retry=False, ipv6=None):
    send(conn, action="trial", name=name, engine=engine, direction=direction, carrier=carrier,
         carrier_port=carrier_port, bind=bind, key=key, protocol=protocol, ipv6=ipv6)
    remote = expect(conn, "trial-ready")
    if remote.get("ready") is not True:
        return ("PORT BUSY" if remote.get("portBusy") else "START FAIL"), None, str(remote.get("reason", ""))[:240]

    cfg = route_config(carrier, name, entry, peer, carrier_port, bind, remote["echo"], None, None, key,
                       engine=engine, direction=direction, protocol=protocol, ipv6=ipv6)
    metrics, detail, start_error = None, "", False
    last_errors = []
    with ExitStack() as trial:
        describe = None
        try:
            if direction == "reverse":
                describe = trial.enter_context(temporary_route(cfg, "iran", path))
            send(conn, action="start-trial")
            remote = expect(conn, "trial-started")
            if remote.get("ready") is not True:
                start_error = True
                detail = str(remote.get("reason", ""))[:240]
            else:
                if direction == "direct":
                    describe = trial.enter_context(temporary_route(cfg, "iran", path))
                if protocol != "udp":
                    metrics = measure(bind, bytes.fromhex(key),
                                      seconds=12 if retry else (35 if engine in ("paqet", gre.ENGINE) else 25),
                                      progress=lambda phase, echoes, down=None: board.probe(index, phase, echoes, down),
                                      on_error=lambda error: last_errors.append(str(error)))
                if protocol != "tcp":
                    board.mark(index, "UDP ECHO")
                    datagrams = udp_trial(bind, bytes.fromhex(key), timeout=5 if retry else 8)
                    if protocol == "udp":
                        metrics = {**datagrams, "mbps":0, "ul_mbps":0} if datagrams else None
                    if metrics is not None:
                        metrics["udp"] = datagrams
        except (OSError, EOFError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            start_error, detail = True, str(error)[:200]
        finally:
            send(conn, action="end-trial", detail=not metrics or kerov._bench_outcome(metrics) != "OK")
            remote = expect(conn, "trial-ended")
        if not metrics or kerov._bench_outcome(metrics) != "OK":
            if last_errors:
                detail = detail or last_errors[-1]
            if describe:
                local_log = describe()
                if local_log:
                    detail += f" | Entry: {local_log}"
            if remote.get("detail"):
                detail += f" | Exit: {str(remote['detail'])[:180]}"
    if start_error:
        return "START FAIL", None, detail.strip(" |")
    if not metrics:
        protocol_name = "UDP" if protocol == "udp" else "TCP"
        return "NO ECHO", None, detail.strip(" |") or f"No authenticated {protocol_name} reply after the readiness window."
    if protocol == "udp":
        return ("OK" if metrics["loss"] == 0 else "UNSTABLE"), metrics, "Authenticated UDP echo; median RTT and loss."
    if protocol == "both" and not metrics.get("udp"):
        return "NO ECHO", metrics, "TCP replied; UDP did not return an authenticated echo."
    if protocol == "both" and metrics["udp"]["loss"] and kerov._bench_outcome(metrics) == "OK":
        return "UNSTABLE", metrics, f"UDP echo loss {metrics['udp']['loss']:.1f}%."
    outcome = kerov._bench_outcome(metrics)
    if outcome == "UNSTABLE":
        phases = []
        if not metrics["mbps"]:
            phases.append("download")
        if not metrics["ul_mbps"]:
            phases.append("upload")
        if phases:
            detail = f"Transfer incomplete ({', '.join(phases)}). {detail}"
        elif not detail:
            detail = f"{metrics['loss']:.0f}% echo loss."
    return outcome, metrics, detail.strip(" |")


def rank(row):
    def quality(sample):
        confidence = min(1, sample.get("replies", 12)/12)
        return confidence * (1 - sample["loss"]/100)**3 / (1 + delay_cost(sample)/50)
    udp = row.get("udp")
    if udp and not row["mbps"]:
        return quality(udp)
    speed = min(row["mbps"], row["ul_mbps"])
    score = quality(row) * (1 + math.log1p(speed)) / (1 + row.get("spread", 0))
    return score * quality(udp) if udp else score


def remove_route(cfg):
    name, engine = cfg["name"], cfg["engine"]
    prefix, ext = UNIT_PREFIXES[engine]
    kerov._cleanup_tunnel(dict(name=name, engine=engine, service=f"kerov-{prefix}-{name}",
                               config=str(kerov.KEROV_ETC / engine / f"{name}.{ext}")))
    for suffix in ("crt", "key"):
        (kerov.TLS_DIR / f"{prefix}-{name}.{suffix}").unlink(missing_ok=True)
    balance.systemctl("daemon-reload", check=False)


def install_routes(configs, side, pending):
    for cfg in configs:
        name, engine = cfg["name"], cfg["engine"]
        prefix, ext = UNIT_PREFIXES[engine]
        if ((kerov.META_DIR / f"{name}.json").exists()
                or (kerov.SYSTEMD_DIR / f"kerov-{prefix}-{name}.service").exists()
                or (kerov.KEROV_ETC / engine / f"{name}.{ext}").exists()):
            raise ValueError(f"Group route {name} already exists.")
        lines = service_firewall(cfg, side)
        pending.callback(remove_route, cfg)
        if engine == gre.ENGINE:
            service = deploy_gre_route(cfg, side)
        elif engine == "ctunnel":
            service = deploy_ctunnel_route(cfg, side, lines)
        elif engine == "rakhsh":
            from kerov_rakhsh import deploy
            service = deploy(cfg, side)
        elif engine == "overal":
            service = overal.deploy(cfg, side)
        else:
            deploy = {"dagger":kerov.deploy_dagger, "backhaul":kerov.deploy_backhaul,
                      "brokennode":kerov.deploy_brokennode, "paqet":kerov.deploy_paqet}[engine]
            options = {"service_lines":lines} if lines else {}
            service = deploy(cfg, side, checked=True, **options)
        if not balance.systemctl("is-active", "--quiet", service, check=False):
            raise RuntimeError(f"Could not start {service}.")


def route_label(cfg):
    port = cfg.get("tunnel_port", "UDP 500/4500")
    return f"{cfg['engine']}/{cfg['transport']} ({cfg['direction']}, {port})"


def route_error(cfg, error):
    prefix = UNIT_PREFIXES[cfg["engine"]][0]
    text = str(error)
    if isinstance(error, subprocess.CalledProcessError):
        text = (error.stderr or error.stdout or text).strip()
    try:
        result = subprocess.run(["journalctl", "-u", f"kerov-{prefix}-{cfg['name']}",
                                 "-n", "7", "--no-pager", "-o", "cat"],
                                capture_output=True, text=True, timeout=3)
        if result.returncode == 0:
            text += " | " + result.stdout
    except (OSError, subprocess.SubprocessError):
        pass
    return kerov._bench_log_excerpt(text, cfg, limit=460)


def install_group_routes(configs, side, pending):
    failures = {}
    for cfg in configs:
        try:
            with ExitStack() as route:
                install_routes([cfg], side, route)
                pending.callback(route.pop_all().close)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            failures[cfg["name"]] = f"{side}: {route_error(cfg, error)}"
    return failures


def announce_link(value):
    kerov.print_copyable_link("LOAD BALANCING PAIRING LINK", value,
                              "Open option 11 → Join automatic group on the exit server and paste this link. "
                              "Allow the pairing TCP port on entry and temporary TCP/UDP 49200–49263 on both servers.")


def has_carrier_port(port):
    try:
        available(port, ANY)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as listener:
            listener.bind((ANY, port))
        return True
    except OSError:
        return False


def result_row(engine, carrier, direction, status, reason="", **metrics):
    return dict(engine=engine, transport=carrier, direction=direction, display_status=status,
                reason=reason, **({"rtt":None,"jitter":None,"loss":100,"mbps":0,"ul_mbps":0} | metrics))


def usable_row(row, protocol):
    if row["display_status"] not in ("OK", "UNSTABLE"):
        return False
    if row.get("verificationFailed"):
        return False
    tcp = row["mbps"] > 0 and row["ul_mbps"] > 0 and row["loss"] <= 20 and row.get("replies",0) >= 8
    sample = row.get("udp") or {}
    udp = sample.get("authenticated", 0) >= 8 and type(sample.get("loss")) in (int,float) and 0 <= sample["loss"] <= 20
    udp_only = row["engine"] == "rakhsh" and row["transport"] in rakhsh.DATAGRAMS
    return (protocol == "udp" or tcp or protocol == "both" and udp_only) and (protocol == "tcp" or udp)


def choose_members(rows, protocol="tcp"):
    replying = [row for row in rows if usable_row(row, protocol)]
    if len(replying) < 2:
        raise ValueError(f"Fewer than two paths passed the {protocol.upper()} tests. Review the reasons next to each result.")
    modes = [("auto","Automatic · best five","Choose the top five paths that passed in both directions"),
             ("manual","Manual · choose paths","Select two to eight responding paths")]
    kerov._print_cli_options("BALANCING · SELECT PATHS", modes)
    mode = kerov.Prompt.ask("Select balancing members", choices=["auto","manual"], default="auto")
    if mode == "auto":
        verified = [row for row in replying if row.get("rounds")==3]
        if len(verified)<2 or protocol=="both" and not any(r["mbps"] for r in verified):
            kerov.workflow_note("Automatic selection needs more verified paths.",
                                ["Choose manually from the responding paths or cancel and retest."])
        else:
            return verified[:AUTO_PATHS]

    choices = [(index, f"{row['engine']} / {row['transport']} · {row['direction']}",
                ("UDP · " if not row["mbps"] and row.get("udp") else f"↓ {row['mbps']:.1f} ↑ {row['ul_mbps']:.1f} Mbps · ") +
                f"RTT {row['rtt']:.1f} ms · loss {row['loss']:.0f}% · ×{row.get('rounds',1)}")
               for index, row in enumerate(replying)]
    picked = kerov.choose_many("Select responding paths", choices, defaults=range(min(AUTO_PATHS,len(replying))),
                             minimum=2, maximum=min(balance.MAX_ROUTES,len(replying)))
    selected = [replying[index] for index in picked]
    if protocol == "both" and not any(row["mbps"] > 0 for row in selected):
        raise ValueError("Select at least one path with passing TCP and UDP tests.")
    return selected


def carrier_allocation(conn, selected, base, reserved):
    send(conn, action="port-check", base=base)
    remote = set(expect(conn, "ports")["available"])
    start = min(base, PORT_LIMIT - 64) if base else TRIAL_PORTS.start
    nearby = range(start, start + (65 if base else len(TRIAL_PORTS)))
    seen = set(reserved)
    ports = {}
    members = []
    for row in selected:
        if row["engine"] == gre.ENGINE:
            continue
        members.append(row)
        if row["engine"] == "rakhsh" and row["transport"] in rakhsh.DATAGRAMS:
            members.append({**row, "probe":True, "carrierPort":None})
    # Give each member first claim on its own tested port before allocating substitutes.
    for reuse in (True, False):
        for row in members:
            identity = (row["engine"], row["transport"], row["direction"], row.get("probe", False))
            if identity in ports:
                continue
            tested = row.get("carrierPort")
            if reuse:
                candidates = (tested,) if not base and tested in TRIAL_PORTS else ()
            else:
                candidates = (base, *nearby) if base else nearby
            for value in candidates:
                if value in seen or value == 7777:
                    continue
                if (value in remote if row["direction"] == "direct" else has_carrier_port(value)):
                    ports[identity] = value
                    seen.add(value)
                    break
            if not reuse and identity not in ports:
                raise ValueError(f"No free carrier port for {row['engine']}/{row['transport']} in {nearby.start}–{nearby.stop - 1}.")
    reserved.update(seen)
    return iter(ports[(row["engine"], row["transport"], row["direction"], row.get("probe", False))] for row in members)


def select_destination(conn, inbound, probe_key, protocol):
    while True:
        target = balance.port(kerov.IntPrompt.ask("Destination service port on the exit server", default=inbound))
        send(conn, action="check-target", target=target, tcp=protocol != "udp")
        state = expect(conn, "target-checked")
        if state.get("ready") is True:
            break
        kerov.console.print(kerov.Text(f"Exit TCP service 127.0.0.1:{target} is unavailable: {state.get('reason', 'no connection')}.",
                                       style=kerov.WARN_C))
        choice = kerov.Prompt.ask("Destination unavailable", choices=["retry", "wait", "cancel"], default="retry")
        if choice == "wait":
            break
        if choice == "cancel":
            raise ValueError("Group creation cancelled before installing any tunnel.")
    send(conn, action="prepare", target=target, key=probe_key)
    try:
        return target, balance.port(expect(conn, "prepared")["port"])
    except (OSError, EOFError, ValueError, KeyError) as error:
        raise ValueError(f"Exit probe setup failed: {error}") from error


def trial_port_order(cursor):
    ports = tuple(TRIAL_PORTS)
    offset = cursor % len(ports)
    return ports[offset:] + ports[:offset]


def try_carriers(conn, path, index, engine, carrier, direction, name, entry, peer, protocol, board, remote_ports,
                 *, ipv6=None):
    listening_here = direction == "reverse"
    port_list = trial_port_order(index)
    if engine == gre.ENGINE:
        port_list = (TRIAL_PORTS.start,)
    last_note = ""
    first_timeout = None
    for carrier_port in port_list:
        if engine != gre.ENGINE:
            if listening_here and not has_carrier_port(carrier_port):
                continue
            if not listening_here and carrier_port not in remote_ports:
                continue
        try:
            bind = free_port({*TRIAL_PORTS, 7777}, guarded=True)
        except (OSError, ValueError):
            return "START FAIL", None, "Could not reserve a temporary local forwarding port.", None
        board.mark(index, "RETRY" if first_timeout else "SETUP", carrierPort=carrier_port)
        status, metrics, note = trial_measure(conn, path, index, engine, carrier, direction, name,
                                              entry, peer, carrier_port, bind, secrets.token_hex(32), board, protocol,
                                              retry=first_timeout is not None, ipv6=ipv6)
        if status == "PORT BUSY":
            last_note = note
            continue
        if status == "NO ECHO" and engine in ("ctunnel", "backhaul", "brokennode") and first_timeout is None:
            first_timeout = (status, metrics, note, carrier_port)
            continue
        if first_timeout is not None:
            note = (f"Retried on carrier {carrier_port} after no reply on {first_timeout[3]}. " + note).strip()
        return status, metrics, note, carrier_port
    if first_timeout is not None:
        return first_timeout
    side = "entry" if listening_here else "exit"
    return "SKIPPED", None, last_note or f"No trial carrier port is available on {side} in 49200–49263.", None


def run_trial_matrix(conn, path, entry, peer, group, protocol, local, exit_engines, info, *, cases=None):
    cases = CASES if cases is None else cases
    rows = []
    send(conn, action="trial-ports")
    reported_ports = expect(conn, "trial-ports").get("available")
    if not isinstance(reported_ports, list) or not all(type(value) is int for value in reported_ports):
        raise ValueError("Invalid trial port list from the exit server.")
    remote_ports = set(reported_ports) & set(TRIAL_PORTS)
    entry_frp_problem = frp_problem() if "ctunnel" in local else ""
    exit_frp_problem = info.get("frpProblem", "The exit did not report FRP capabilities.")
    ipv6 = (info.get("entryIpv6"), info.get("rakhshIpv6"))
    with kerov.BenchmarkBoard("LOAD BALANCING · TESTING ROUTES", cases) as board:
        for index, (engine, carrier, direction) in enumerate(cases):
            name = f"kb-{group}-{index + 1}"
            if engine not in local or engine not in exit_engines:
                details = []
                if engine not in local:
                    details.append(f"Entry: {core_problem(engine) or 'core unavailable'}")
                if engine not in exit_engines:
                    problems = info.get("problems", {})
                    reason = problems.get(engine, "core unavailable") if isinstance(problems, dict) else "core unavailable"
                    details.append(f"Exit: {str(reason)[:160]}")
                note = "; ".join(details)
                outcome, metrics, carrier_port = "SKIPPED", None, None
            elif carrier in kerov.CTUNNEL_BALANCE_FRP and (entry_frp_problem or exit_frp_problem):
                note = " · ".join(f"{side}: {problem}" for side, problem in
                                  (("Entry", entry_frp_problem), ("Exit", exit_frp_problem)) if problem)
                outcome, metrics, carrier_port = "SKIPPED", None, None
            elif engine == "rakhsh" and carrier == "shabdiz-gre6" and not all(ipv6):
                outcome, metrics, carrier_port = "SKIPPED", None, None
                note = "IPv6 GRE needs global IPv6 on both servers."
            elif engine == "rakhsh" and carrier in rakhsh.RAW_CARRIERS and (
                    raw_note := rakhsh.raw_problem(carrier) or info.get("rakhshRawProblem")):
                outcome, metrics, carrier_port = "SKIPPED", None, None
                note = str(raw_note)
            else:
                measurement = trial_protocol(engine, carrier, protocol)
                outcome, metrics, note, carrier_port = try_carriers(conn, path, index, engine, carrier, direction,
                                                      name, entry, peer, measurement, board, remote_ports,
                                                      ipv6=ipv6 if carrier == "shabdiz-gre6" else None)
                if measurement != protocol:
                    if measurement == "udp":
                        note = "UDP-only carrier. " + note
                        if protocol == "tcp" and outcome in ("OK", "UNSTABLE"):
                            outcome = "UDP ONLY"
                    else:
                        note = "TCP diagnostic; this transport has no supported UDP forward in this group. " + note
                        if outcome in ("OK", "UNSTABLE"):
                            outcome = "TCP ONLY"
            board.mark(index, outcome, reason=note, **(metrics or {}))
            scores = dict(metrics or {}, carrierPort=carrier_port if engine != gre.ENGINE else None)
            if metrics:
                scores["score"] = rank(metrics)
            rows.append(result_row(engine, carrier, direction, outcome, note.strip(), **scores))
        finalists = sorted((i for i,r in enumerate(rows) if usable_row(r,protocol)),
                           key=lambda i: rows[i]["score"], reverse=True)[:AUTO_PATHS]
        if protocol == "both" and not any(rows[i]["mbps"] for i in finalists):
            shared = max((i for i,r in enumerate(rows) if usable_row(r,protocol) and r["mbps"]),
                         key=lambda i:rows[i]["score"], default=None)
            if shared is not None:
                finalists[-1] = shared
        samples = {i:[rows[i]] for i in finalists}
        for repeat in (2,3):
            board.title = f"VERIFY BALANCING PATHS · ROUND {repeat}/3"
            for i in finalists:
                row = rows[i]
                if row.get("verificationFailed"):
                    continue
                engine, carrier, direction = cases[i]
                port = row["carrierPort"] or TRIAL_PORTS.start
                board.mark(i,"RETRY",carrierPort=port,round=repeat)
                try:
                    bind = free_port({*TRIAL_PORTS,7777}, guarded=True)
                except (OSError,ValueError):
                    status, metrics, note = "START FAIL", None, "No local trial port."
                else:
                    status, metrics, note = trial_measure(conn,path,i,engine,carrier,direction,
                        f"kb-{group}-{i+1}",entry,peer,port,bind,secrets.token_hex(32),board,
                        trial_protocol(engine,carrier,protocol),
                        ipv6=ipv6 if carrier=="shabdiz-gre6" else None)
                test = result_row(engine,carrier,direction,status,note,**(metrics or {}))
                if not usable_row(test,protocol):
                    row.update(verificationFailed=True, display_status="UNSTABLE", rounds=repeat-1,
                               reason=f"Verification {repeat}/3 failed: {note or status}",score=-1)
                else:
                    samples[i].append(test)
                    row = rows[i] = combine_runs(samples[i])
                    row["score"] = rank(row)
                    if row["loss"] or (row.get("udp") or {}).get("loss"):
                        row.update(display_status="UNSTABLE",reason="Echo loss during verification.")
                board.mark(i,row["display_status"],reason=row["reason"])
    rows.sort(key=lambda row: (usable_row(row, protocol), row.get("rounds")==3, row.get("score", -1)), reverse=True)
    return rows


def ctunnel_diagnostics(conn, entry):
    def peer_test(control, link):
        previous_timeout = control.gettimeout()
        control.settimeout(570)
        try:
            send(control, action="ctunnel-diagnostics", link=link)
            return str(expect(control, "ctunnel-diagnostic-result").get("report", ""))[:48000]
        finally:
            control.settimeout(previous_timeout)

    report = kerov._run_ctunnel_benchmark(conn, entry, peer_test=peer_test)
    kerov.workflow_diagnostics(report)


def choose_group():
    check_core()
    if balance.running("entry"):
        raise ValueError("Stop the existing balancing group before creating a new one.")
    entry = str(ipaddress.IPv4Address(kerov.Prompt.ask("Entry server public IPv4", default=kerov.get_public_ip())))
    control_port = balance.port(kerov.IntPrompt.ask("Temporary pairing TCP port", default=49150))
    protocol = kerov.Prompt.ask("Public traffic protocol", choices=["tcp", "udp", "both"], default="tcp")
    scope = kerov.Prompt.ask("Transports to analyze", choices=["all", "Overal-Tun"], default="all")
    cases = overal.CASES if scope == "Overal-Tun" else CASES
    token = secrets.token_hex(32)
    group = secrets.token_hex(6)
    with tempfile.TemporaryDirectory(prefix="kerov-balance-") as directory:
        path = Path(directory)
        kerov.workflow_stage("balancePair")
        with coordinator(entry, control_port, path, token, announce_link) as (conn, peer):
            local = core_inventory()
            info = expect(conn, "cores")
            reported = info.get("engines")
            if not isinstance(reported, list):
                raise ValueError("Invalid exit core list.")
            exit_engines = {engine for engine in ENGINE_TRANSPORTS if engine in reported}
            if scope == "Overal-Tun":
                local &= {"overal"}
                exit_engines &= {"overal"}
            if "rakhsh" in local and "rakhsh" in exit_engines:
                info["entryIpv6"] = rakhsh.global_ipv6()
            signature_data = dict(scoring=2, version=PROTOCOL_VERSION, protocol=protocol, local=core_revision(local), remote=info.get("revision"),
                                  cases=[list(case) for case in cases],
                                  rakhshIpv6=[info.get("entryIpv6"), info.get("rakhshIpv6")],
                                  rakhshRaw=[rakhsh.raw_problem("icmp") if "rakhsh" in local else None, info.get("rakhshRawProblem")],
                                  frp=[frp_problem() if "ctunnel" in local else None, info.get("frpProblem")])
            results_path = cache_path(entry, peer, protocol)
            if scope == "Overal-Tun":
                results_path = results_path.with_name("overal-" + results_path.name)
            cached = cached_results(results_path, signature_data)
            have_cache = sum(usable_row(row, protocol) for row in cached) >= 2
            kerov.workflow_stage("testMeasure")
            reuse_results = have_cache and kerov.Prompt.ask(
                "Route test source", choices=["saved", "retest"], default="retest") == "saved"
            if reuse_results:
                rows = cached
                kerov.workflow_note("Using saved results for this server pair.", ["Each permanent route will be verified before activation."])
            else:
                rows = run_trial_matrix(conn, path, entry, peer, group, protocol, local, exit_engines, info, cases=cases)
                if sum(usable_row(row, protocol) for row in rows) >= 2:
                    results_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    balance.write_atomic(results_path, json.dumps(dict(manifest=signature_data, rows=rows, testedAt=time.time())).encode())
            rows = [{**row, "eligible":usable_row(row, protocol)} for row in rows]
            kerov._render_bench_results(rows, title=f"LOAD BALANCING PATH RANKING · {protocol.upper()}")
            if "ctunnel" in local and "ctunnel" in exit_engines:
                if kerov.Confirm.ask("Run the full C-Tunnel diagnostic suite (includes raw and FRP transports)?",
                                     default=not reuse_results):
                    kerov.workflow_stage("balanceDiagnostics")
                    ctunnel_diagnostics(conn, entry)
            kerov.workflow_stage("balanceMembers")
            selected = choose_members(rows, protocol)
            kerov.workflow_stage("balanceEntry")
            base = kerov.IntPrompt.ask("Carrier port base (0 reuses tested ports)", default=0)
            if base != 0:
                base = balance.port(base)
            inbound = balance.port(kerov.IntPrompt.ask("Shared public inbound port", default=2053))
            if inbound in (control_port, 7777):
                raise ValueError("Choose a public inbound port different from the pairing and panel ports.")
            balance.check_listener({"address":ANY, "port":inbound,
                                    "protocols":["tcp","udp"] if protocol == "both" else [protocol]})
            used = {inbound, control_port, 7777}
            carrier_ports = carrier_allocation(conn, selected, base, used)
            before = balance.config_path("entry")
            original = before.read_bytes() if before.exists() else None
            probe_key = secrets.token_hex(32)
            target, remote_probe = select_destination(conn, inbound, probe_key, protocol)
            strategy = kerov.Prompt.ask("Balancing strategy (balanced, best, or rotation)",
                                        choices=["balanced","best","rotation"], default="balanced")
            policy = {"strategy":strategy}
            if strategy == "rotation":
                policy["rotationGB"] = kerov.IntPrompt.ask("Rotate after traffic in GB", default=10)
                policy["rotationSeconds"] = kerov.IntPrompt.ask("Maximum seconds before rotation (0 = off)", default=0)
            policy = balance.policy_settings(policy)
            configs = []
            for index, row in enumerate(selected, 1):
                engine, carrier = row["engine"], row["transport"]
                datagram = engine == "rakhsh" and carrier in rakhsh.DATAGRAMS
                configs.append(route_config(
                    carrier, f"kb-{group}-{index}", entry, peer,
                    None if engine == gre.ENGINE else next(carrier_ports),
                    free_port(used, guarded=True), target, free_port(used, guarded=True), remote_probe,
                    secrets.token_hex(32), engine=engine, direction=row["direction"],
                    protocol="udp" if datagram else protocol,
                    ipv6=(info.get("entryIpv6"), info.get("rakhshIpv6")) if carrier == "shabdiz-gre6" else None,
                    probe_carrier=next(carrier_ports) if datagram else None))
            kerov.workflow_stage("balanceInstall")
            kerov.workflow_note("Installing selected routes on both servers.", [route_label(cfg) for cfg in configs])
            with ExitStack() as pending:
                send(conn, action="install", routes=configs)
                errors = expect(conn, "exit-listeners").get("failed", {})
                entry_routes = [cfg for cfg in configs if cfg["name"] not in errors]
                errors.update(install_group_routes(sorted(entry_routes, key=lambda cfg: cfg["direction"] != "reverse"), "iran", pending))
                send(conn, action="install-exit-clients", failed=list(errors))
                errors.update(expect(conn, "installed").get("failed", {}))
                installed = [cfg for cfg in configs if cfg["name"] not in errors]
                if len(installed) < 2:
                    detail = "; ".join(f'{cfg["engine"]}/{cfg["transport"]}: {errors.get(cfg["name"], "only installed path")}' for cfg in configs)
                    raise ValueError("Fewer than two routes installed. Changes were rolled back. " + detail)
                request = dict(mode="entry", action="start", address=ANY, port=inbound, key=probe_key,
                               checkDestination=protocol != "udp", protocol=protocol, policy=policy,
                               routes=[dict(name=cfg["name"], traffic=cfg["ports"][0]["bind"], probe=cfg["ports"][1]["bind"])
                                       for cfg in installed])

                expected_protocols = {cfg["name"]: (("tcp","udp") if cfg["ports"][0]["proto"] == "both"
                                      else (cfg["ports"][0]["proto"],)) for cfg in installed}

                def qualified(row):
                    transports = expected_protocols[row["name"]]
                    return ("tcp" not in transports or row["healthy"]) and ("udp" not in transports or row["udpHealthy"])

                kerov.workflow_stage("balanceVerify")
                deadline = time.monotonic() + 40
                last_health = []
                while True:
                    preflight = balance.preview({**request, "sampleSpeed": False})
                    verified = {row["name"] for row in preflight["routes"] if qualified(row)}
                    health = [f"{route_label(cfg)} · " +
                              ("Ready" if row["name"] in verified else
                               f"TCP {row['reason']} · UDP {row.get('udpReason', '—')}")
                              for cfg, row in zip(installed, preflight["routes"])]
                    if health != last_health:
                        kerov.workflow_note("Checking the permanent routes.", health)
                        last_health = health
                    if len(verified) == len(installed) or time.monotonic() >= deadline:
                        break
                    time.sleep(0.5)
                for row in preflight["routes"]:
                    if row["name"] not in verified:
                        errors[row["name"]] = f'TCP {row["reason"]}; UDP {row.get("udpReason", "—")}'
                if errors:
                    for cfg in configs:
                        if cfg["name"] in errors:
                            kerov.console.print(kerov.Text(
                                f'{cfg["engine"]}/{cfg["transport"]}: {errors[cfg["name"]]}', style=kerov.WARN_C))
                if len(verified) < 2:
                    details = " | ".join(f"{route_label(cfg)}: {errors.get(cfg['name'], 'passed')}" for cfg in configs)
                    raise ValueError("Fewer than two routes passed verification. Changes were rolled back. "
                                     "Check the listed carrier ports and run a fresh test. " + details)
                wanted = {"tcp","udp"} if protocol == "both" else {protocol}
                if wanted - {kind for member in verified for kind in expected_protocols[member]}:
                    raise ValueError("Verified group paths do not cover all selected protocols. Changes were rolled back.")
                if len(verified) != len(configs):
                    kerov.workflow_note("Some selected routes failed.", [
                        f"{route_label(cfg)}: {errors.get(cfg['name'], 'verification failed')}"
                        for cfg in configs if cfg["name"] not in verified])
                    if not kerov.Confirm.ask("Start with only the verified routes?", default=False):
                        raise ValueError("Group creation cancelled. Changes were rolled back.")
                # Keep only authenticated healthy paths. Discard unsuccessful
                # members on both sides before final commit.
                for cfg in installed:
                    if cfg["name"] not in verified:
                        remove_route(cfg)
                # An exit client failure can have an entry-side unit.
                for cfg in entry_routes:
                    if cfg["name"] in errors and cfg not in installed:
                        metadata = kerov.META_DIR / f'{cfg["name"]}.json'
                        if metadata.exists():
                            remove_route(cfg)
                configs = [cfg for cfg in configs if cfg["name"] in verified]
                request["routes"] = [row for row in request["routes"] if row["name"] in verified]
                balance.change(request)
                pending.callback(restore_group, original)
                send(conn, action="commit", keep=sorted(verified))
                expect(conn, "committed")
                pending.pop_all()
            kerov.workflow_stage("results")
            destination_ready = protocol == "udp" or any(
                row["name"] in verified and row.get("destinationReady") is True for row in preflight["routes"])
            state = "Load balancing active." if destination_ready else "Group installed. Waiting for the exit TCP service."
            kerov.workflow_note(state, [f"{protocol.upper()} {inbound} → {peer} · 127.0.0.1:{target}",
                                       *[f"{cfg['name']} · {route_label(cfg)}" for cfg in configs]])


def restore_group(previous):
    balance.change({"mode":"entry", "action":"stop"})
    path = balance.config_path("entry")
    if previous is None:
        path.unlink(missing_ok=True)
    else:
        balance.write_atomic(path, previous)


def restore_probe(previous):
    balance.change({"mode":"probe", "action":"stop"})
    path = balance.config_path("probe")
    if previous is None:
        path.unlink(missing_ok=True)
    else:
        balance.write_atomic(path, previous)


def join_group():
    check_core()
    if balance.running("probe"):
        raise ValueError("A balancing probe is already running on this exit server. Restart the existing group or stop its exit responder before creating a replacement.")
    link = control_link(kerov.read_sync_link("Paste the kerov-balance:// pairing link:"))
    with tempfile.TemporaryDirectory(prefix="kerov-balance-peer-") as directory:
        with peer_connection(link) as conn:
            try:
                _join(conn, link["entry"], Path(directory))
            except (ValueError, KeyError, TypeError, OSError, EOFError, RuntimeError, subprocess.SubprocessError) as error:
                with suppress(OSError):
                    send(conn, error=str(error)[:240])
                raise


def _join(conn, entry, directory):
    kerov.workflow_stage("balancePair")
    peer = conn.getsockname()[0]
    engines = core_inventory()
    problems = {engine:core_problem(engine) for engine in ENGINE_TRANSPORTS if engine not in engines}
    ipv6 = rakhsh.global_ipv6() if "rakhsh" in engines else ""
    send(conn, action="cores", engines=sorted(engines), revision=core_revision(engines), problems=problems,
         rakhshIpv6=ipv6, rakhshRawProblem=rakhsh.raw_problem("icmp") if "rakhsh" in engines else "",
         frpProblem=frp_problem() if "ctunnel" in engines else "C-Tunnel core unavailable.")
    available_ports = set()
    while True:
        task = receive(conn)
        if task.get("action") == "check-target":
            target = balance.port(task["target"])
            try:
                if task.get("tcp") is True:
                    with socket.create_connection((LOCAL, target), timeout=1):
                        pass
            except OSError as error:
                send(conn, action="target-checked", ready=False, reason=error.strerror or str(error))
            else:
                send(conn, action="target-checked", ready=True)
            continue
        if task.get("action") == "prepare":
            target = balance.port(task["target"])
            exit_key = kerov._added_secret(task["key"],64)
            break
        if task.get("action") == "ctunnel-diagnostics":
            kerov.workflow_stage("balanceDiagnostics")
            send(conn, action="ctunnel-diagnostic-result", report=kerov._run_ctunnel_peer_test(task.get("link", "")))
            continue
        if task.get("action") == "trial-ports":
            kerov.workflow_stage("testMeasure")
            send(conn, action="trial-ports", available=[p for p in TRIAL_PORTS if has_carrier_port(p)])
            continue
        if task.get("action") == "port-check":
            base = task["base"]
            if type(base) is not int or not 0 <= base <= PORT_LIMIT:
                raise ValueError("Invalid carrier port base.")
            start = min(base, PORT_LIMIT - 64)
            allowed_ports = range(start, start + 65) if base else TRIAL_PORTS
            available_ports = {p for p in allowed_ports if has_carrier_port(p)}
            send(conn, action="ports", available=sorted(available_ports))
            continue
        if task.get("action") != "trial":
            raise ValueError("Unexpected group setup step.")
        engine = task["engine"]
        if engine not in engines or balance.port(task["carrier_port"]) not in TRIAL_PORTS:
            raise ValueError("Invalid trial engine or port.")
        if task["direction"] == "direct" and engine != gre.ENGINE and not has_carrier_port(task["carrier_port"]):
            send(conn, action="trial-ready", ready=False, portBusy=True, reason="Trial carrier port is in use on the exit server.")
            continue
        try:
            echo = free_port({task["carrier_port"], 7777}, guarded=True)
        except (OSError, ValueError):
            send(conn, action="trial-ready", ready=False, reason="Could not reserve a temporary exit probe port.")
            continue
        cfg = route_config(task["carrier"],task["name"],entry,peer,task["carrier_port"],
                           task["bind"],echo,None,None,task["key"],engine=engine,direction=task["direction"],
                           protocol=task.get("protocol", "tcp"),
                           ipv6=(task["ipv6"][0],ipv6) if task["carrier"] == "shabdiz-gre6" else None)
        with ExitStack() as trial:
            try:
                protocol = task.get("protocol", "tcp")
                if protocol != "udp":
                    trial.enter_context(kerov._bench_echo_listener(LOCAL,echo,bytes.fromhex(task["key"])))
                if protocol != "tcp":
                    trial.enter_context(udp_trial_echo(echo, bytes.fromhex(task["key"])))
            except (OSError, ValueError) as error:
                send(conn, action="trial-ready", ready=False, reason=f"Exit probe could not listen: {error}")
                continue
            send(conn, action="trial-ready", ready=True, echo=echo)
            command = receive(conn)
            describe = None
            if command.get("action") == "start-trial":
                try:
                    describe = trial.enter_context(temporary_route(cfg,"foreign",directory))
                    send(conn, action="trial-started", ready=True)
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                    send(conn, action="trial-started", ready=False, reason=str(error)[:240])
                command = expect(conn, "end-trial")
            elif command.get("action") != "end-trial":
                raise ValueError("Unexpected trial step.")
            detail = describe() if describe and command.get("detail") else ""
        send(conn, action="trial-ended", detail=detail)
    echo = free_port({target, 7777, *available_ports}, guarded=True)
    previous_path = balance.config_path("probe")
    previous = previous_path.read_bytes() if previous_path.exists() else None
    with ExitStack() as pending:
        balance.change(dict(mode="probe", action="start", port=echo, key=exit_key, target=target))
        pending.callback(restore_probe, previous)
        send(conn, action="prepared", ready=True, port=echo)
        values = expect(conn, "install")["routes"]
        kerov.workflow_stage("balanceInstall")
        if not isinstance(values,list) or not 2 <= len(values) <= balance.MAX_ROUTES:
            raise ValueError(f"Choose between 2 and {balance.MAX_ROUTES} validated group routes.")
        configs = []
        for raw in values:
            traffic, probe = raw["ports"]
            cfg = route_config(raw["transport"],raw["name"],entry,peer,raw.get("tunnel_port"),
                               traffic["bind"],target,probe["bind"],echo,raw["psk"],
                               engine=raw["engine"],direction=raw["direction"], protocol=traffic["proto"],
                               ipv6=(raw["iran_ip"], ipv6) if raw["transport"] == "shabdiz-gre6" else None,
                               probe_carrier=raw.get("rakhsh_probe_carrier"))
            carrier_ports = [cfg[key] for key in ("tunnel_port", "rakhsh_probe_carrier") if key in cfg]
            if cfg["engine"] not in engines or (cfg["direction"] == "direct" and set(carrier_ports) - available_ports):
                raise ValueError("The chosen carrier is unavailable on the exit server.")
            configs.append(cfg)
        ports = [port["bind"] for cfg in configs for port in cfg["ports"]]
        ports.extend(cfg[key] for cfg in configs for key in ("tunnel_port","rakhsh_probe_carrier") if key in cfg)
        if (len({cfg["name"] for cfg in configs}) != len(configs)
                or len({(cfg["engine"], cfg["transport"], cfg["direction"]) for cfg in configs}) != len(configs)
                or len(set(ports)) != len(ports)):
            raise ValueError("Duplicate group routes are not allowed.")
        failures = install_group_routes([cfg for cfg in configs if cfg["direction"] == "direct"], "foreign", pending)
        send(conn, action="exit-listeners", failed=failures)
        skipped = expect(conn, "install-exit-clients").get("failed", [])
        if not isinstance(skipped, list) or any(not isinstance(name, str) for name in skipped):
            raise ValueError("Invalid carrier failure list.")
        failures.update(install_group_routes(
            [cfg for cfg in configs if cfg["direction"] == "reverse" and cfg["name"] not in skipped], "foreign", pending))
        send(conn, action="installed", failed=failures)
        kerov.workflow_stage("balanceVerify")
        commit = expect(conn, "commit")
        keep = commit.get("keep", [cfg["name"] for cfg in configs])
        if (not isinstance(keep,list) or any(not isinstance(name,str) for name in keep)
                or len(set(keep)) < 2 or set(keep) - {cfg["name"] for cfg in configs} or set(keep) & failures.keys()):
            raise ValueError("Invalid installed route confirmation.")
        for cfg in configs:
            if cfg["name"] not in keep and cfg["name"] not in failures and (cfg["direction"] == "direct" or cfg["name"] not in skipped):
                remove_route(cfg)
        # Save exactly the local members this exit owns for later group restarts.
        if previous_path.is_file():
            config = balance.settings("probe")
            config["groupMembers"] = sorted(keep)
            balance.write_atomic(previous_path, json.dumps(config).encode())
        send(conn, action="committed")
        pending.pop_all()
        kerov.workflow_stage("results")
        kerov.workflow_note("Exit routes and probe are running.", [route_label(cfg) for cfg in configs if cfg["name"] in keep])
