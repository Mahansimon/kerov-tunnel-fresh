"""Pair the servers and provision a Kerov balancing group."""
from contextlib import contextmanager, ExitStack, suppress
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import ssl
import struct
import subprocess
import threading
import tempfile
import time
import yaml

import kerov
import kerov_balance as balance
import kerov_balance_gre as gre

ENGINE_TRANSPORTS = {
    "dagger": tuple(name for name, _ in kerov.DAGGER_TRANSPORTS if name not in ("tun", "dc6")),
    "backhaul": tuple(name for name, _ in kerov.BACKHAUL_TRANSPORTS if name != "tun"),
    "brokennode": tuple(name for name, _ in kerov.BROKENNODE_TRANSPORTS if name != "spoof"),
    "paqet": tuple(transport for engine, transport, _ in kerov.BASE_BENCH_CASES if engine == "paqet"),
    "ctunnel": kerov.CTUNNEL_L4,
    gre.ENGINE: (gre.TRANSPORT,),
}
CASE_DIRECTIONS = {"dagger":"reverse", "backhaul":"reverse", "brokennode":"reverse",
                   "paqet":"direct", "ctunnel":"reverse", gre.ENGINE:"direct"}
CASES = [(engine, transport, CASE_DIRECTIONS[engine])
         for engine, transports in ENGINE_TRANSPORTS.items() for transport in transports]
CASES += [("ctunnel", transport, "direct") for transport in kerov.CTUNNEL_L4]
UNIT_PREFIXES = {"dagger":("dc", "json"), "backhaul":("bh", "toml"),
                 "brokennode":("bn", "json"), "paqet":("pq", "yaml"), "ctunnel":("ct", "env"), gre.ENGINE:("l2", "json")}
PROTOCOL_VERSION = 7
AUTO_PATHS = 5
PORT_LIMIT = 65535
LINK = "kerov-balance"
CONTROL_TIMEOUT = 300
TRIAL_PORTS = range(49200, 49264)
LOCAL = "127.0.0.1"
ANY = "0.0.0.0"


def send(conn, **message):
    raw = json.dumps(message, separators=(",", ":")).encode()
    conn.sendall(struct.pack("!I", len(raw)) + raw)


def receive(conn):
    size, = struct.unpack("!I", kerov._bench_read_exact(conn, 4))
    if not 0 < size <= 16384:
        raise ValueError("Invalid group control message length.")
    message = json.loads(kerov._bench_read_exact(conn, size))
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
                    conn.settimeout(CONTROL_TIMEOUT)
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
            conn.settimeout(CONTROL_TIMEOUT)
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


UDP_ENGINES = {"dagger", "brokennode", "paqet", "ctunnel"}


def route_config(carrier, name, entry, exit_ip, carrier_port, traffic, target, probe, echo, key, *,
                 engine="dagger", direction=None, protocol="tcp"):
    direction = direction or CASE_DIRECTIONS.get(engine)
    if (engine, carrier, direction) not in CASES or not isinstance(name, str) or not re.fullmatch(r"kb-[a-f0-9]{12}-[1-9][0-9]?", name):
        raise ValueError("Unknown carrier or invalid group route name.")
    if protocol not in ("tcp", "udp", "both") or (protocol != "tcp" and engine not in UDP_ENGINES):
        raise ValueError("This carrier does not expose a supported UDP forward.")
    key = kerov._added_secret(key, 64)
    ports = [dict(bind=balance.port(traffic), target=balance.port(target), proto=protocol)]
    if probe is not None:
        ports.append(dict(bind=balance.port(probe), target=balance.port(echo), proto=protocol))
    cfg = dict(name=name, direction=direction, engine=engine, transport=carrier,
        iran_ip=str(ipaddress.IPv4Address(entry)), foreign_ip=str(ipaddress.IPv4Address(exit_ip)),
        balance_local=True, psk=key, profile_id=name,
        extra=dict(pool=4), ports=ports)
    if engine != gre.ENGINE:
        cfg["tunnel_port"] = balance.port(carrier_port)
    else:
        _, cfg["iran_tun_ip"], cfg["foreign_tun_ip"], *_ = gre.settings(cfg, "iran")
    if engine in ("brokennode", "backhaul"):
        cfg.update(token=key[:24], preset=(10, "fast", 10, 3))
    if engine == "backhaul":
        cfg["extra"].update(connection_pool=4)
    if engine == "paqet":
        cfg.update(key=key, kcp_mode=carrier, conn=4)
    if any(p["bind"] == cfg.get("tunnel_port") for p in ports) or len({p["bind"] for p in ports}) != len(ports):
        raise ValueError("Group carrier and mapping ports must be different.")
    return kerov._validate_cfg(cfg)


def core_inventory():
    return {engine for engine in ENGINE_TRANSPORTS
            if (gre.available() if engine == gre.ENGINE else os.access(core_binary(engine), os.X_OK))}


def core_binary(engine):
    return kerov.BINS["ctunnel-engine" if engine == "ctunnel" else engine]


def check_core():
    if not core_inventory():
        raise ValueError("Install at least one supported balancing core before pairing.")


def firewall_rules(cfg, side):
    engine, port = cfg["engine"], cfg.get("tunnel_port")
    if engine in ("backhaul", "brokennode", "ctunnel") and side == "iran":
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
    kerov._write_private(path, ctunnel_env(cfg, side))
    unit = f"kerov-ct-{name}"
    lines.append(f"RuntimeDirectory=ctunnel/l4/ct-{name}")
    kerov.write_systemd(unit, f'C-Tunnel L4 ({name}/{cfg["transport"]})',
                        f'{core_binary("ctunnel")} -config {path}', service_lines=lines, check=True)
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
    with tempfile.TemporaryDirectory(prefix="trial-", dir=path) as temp, ExitStack() as cleanup:
        directory = Path(temp)
        command = [sys.executable, str(Path(gre.__file__).resolve())] if engine == gre.ENGINE else [core_binary(engine)]
        config_flag = "-c"
        env = None
        if engine == gre.ENGINE:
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
            args = [str(config_file), side] if engine == gre.ENGINE else [config_flag, str(config_file)]
            process = subprocess.Popen([*command, *args], env=env,
                                       stdout=output, stderr=subprocess.STDOUT)
            try:
                if engine == gre.ENGINE:
                    deadline = time.monotonic() + 40
                    while process.poll() is None and "GRE/IPsec relay ready." not in log_path.read_text(errors="replace"):
                        if time.monotonic() >= deadline:
                            raise RuntimeError("GRE/IPsec relay startup timed out.")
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
                        process.wait(25 if engine == gre.ENGINE else 2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


def measure(port, key, *, seconds=25, progress=None, on_error=None):
    def dial(timeout):
        return socket.create_connection((LOCAL, port), timeout=timeout)

    if not kerov._await_benchmark_echo(dial, key, seconds, on_error):
        return None
    return kerov._probe_local_port(port, dial=dial, key=key, on_progress=progress, on_echo_error=on_error)


@contextmanager
def udp_trial_echo(port, key):
    # Same fixed-size authenticated exchange as the production responder.
    stop = threading.Event()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((LOCAL, port))
        sock.settimeout(0.15)
        responder = balance.DatagramProbe(key)
        responder.connection_made(sock)
        def loop():
            while not stop.is_set():
                try:
                    data, peer = sock.recvfrom(128)
                    responder.datagram_received(data, peer)
                except socket.timeout:
                    continue
                except OSError:
                    return
        worker = threading.Thread(target=loop, daemon=True)
        worker.start()
        try:
            yield
        finally:
            stop.set()
            worker.join(1)


def udp_trial(port, key, timeout=8):
    samples = []
    deadline = time.monotonic() + timeout
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((LOCAL, port))
        for _ in range(12):
            if time.monotonic() >= deadline:
                break
            start = time.monotonic()
            marker = balance.UDP_PROBE + secrets.token_bytes(16)
            request = marker + balance.signature(key, b"Q" + marker)
            try:
                sock.settimeout(min(.65, max(.01, deadline - start)))
                sock.send(request)
                if hmac.compare_digest(sock.recv(64), balance.signature(key, b"R" + marker)):
                    samples.append((time.monotonic() - start) * 1000)
            except OSError:
                time.sleep(.07)
            time.sleep(.06)
    if not samples:
        return None
    import statistics
    return dict(rtt=statistics.median(samples), loss=100 * (1 - len(samples) / 12),
                jitter=statistics.pstdev(samples), authenticated=len(samples))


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
        recorded = data["manifest"]
        if recorded.get("version") == 6 and manifest.get("version") == 7:
            # Protocol 7 adds native C-Tunnel UDP candidates. Old measurements
            # remain valid for the same cores, transports and server pair.
            recorded["version"] = 7
            for side in ("local", "remote"):
                if recorded[side].get(gre.ENGINE) == 6:
                    recorded[side][gre.ENGINE] = 7
        if recorded != manifest or not isinstance(data["rows"], list):
            return []
        return [row for row in data["rows"] if isinstance(row, dict)
                and (row.get("engine"), row.get("transport"), row.get("direction")) in CASES
                and all(type(row.get(field)) in (int, float) for field in ("mbps", "ul_mbps"))]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def trial_measure(conn, path, index, engine, carrier, direction, name, entry, peer, carrier_port, bind, key, board,
                  protocol="tcp"):
    send(conn, action="trial", name=name, engine=engine, direction=direction, carrier=carrier,
         carrier_port=carrier_port, bind=bind, key=key, protocol=protocol)
    remote = expect(conn, "trial-ready")
    if remote.get("ready") is not True:
        return "START FAIL", None, str(remote.get("reason", ""))[:240]

    cfg = route_config(carrier, name, entry, peer, carrier_port, bind, remote["echo"], None, None, key,
                       engine=engine, direction=direction, protocol=protocol)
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
                                      seconds=35 if engine in ("paqet", gre.ENGINE) else 25,
                                      progress=lambda phase, echoes, down=None: board.probe(index, phase, echoes, down),
                                      on_error=lambda error: last_errors.append(str(error)))
                if protocol != "tcp":
                    datagrams = udp_trial(bind, bytes.fromhex(key))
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
    import math
    if row.get("udp") and not row["mbps"]:
        return (1 - row["loss"] / 100) ** 3 / (1 + row["rtt"] / 50)
    speed = min(row["mbps"], row["ul_mbps"])
    return (1 - row["loss"] / 100) ** 3 * (1 + math.log1p(speed)) / (1 + (row["rtt"] + row["jitter"]) / 50)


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
        else:
            deploy = {"dagger":kerov.deploy_dagger, "backhaul":kerov.deploy_backhaul,
                      "brokennode":kerov.deploy_brokennode, "paqet":kerov.deploy_paqet}[engine]
            options = {"service_lines":lines} if lines else {}
            service = deploy(cfg, side, checked=True, **options)
        if not balance.systemctl("is-active", "--quiet", service, check=False):
            raise RuntimeError(f"Could not start {service}.")


def install_group_routes(configs, side, pending):
    failures = {}
    for cfg in configs:
        try:
            with ExitStack() as route:
                install_routes([cfg], side, route)
                pending.callback(route.pop_all().close)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            failures[cfg["name"]] = str(error)[:220]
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
    tcp = row["mbps"] > 0 and row["ul_mbps"] > 0
    udp = (row.get("udp") or {}).get("authenticated", 0) >= 3
    return (protocol == "udp" or tcp) and (protocol == "tcp" or udp)


def choose_members(rows, protocol="tcp"):
    replying = [row for row in rows if usable_row(row, protocol)]
    if len(replying) < 2:
        raise ValueError("Fewer than two paths completed both directions. No balancing group was created.")
    modes = [("auto","Automatic · best five","Choose the top five paths that passed in both directions"),
             ("manual","Manual · choose paths","Select two to eight responding paths")]
    kerov._print_cli_options("BALANCING · SELECT PATHS", modes)
    mode = kerov.Prompt.ask("Select balancing members", choices=["auto","manual"], default="auto")
    if mode == "auto":
        return replying[:AUTO_PATHS]
    choices = [(index, f"{row['engine']} / {row['transport']} · {row['direction']}",
                ("" if protocol == "udp" else f"↓ {row['mbps']:.1f} ↑ {row['ul_mbps']:.1f} Mbps · ") +
                f"RTT {row['rtt']:.1f} ms · loss {row['loss']:.0f}%")
               for index, row in enumerate(replying)]
    picked = kerov.choose_many("Select responding paths", choices, defaults=range(min(AUTO_PATHS,len(replying))),
                             minimum=2, maximum=min(balance.MAX_ROUTES,len(replying)))
    return [replying[index] for index in picked]


def carrier_allocation(conn, selected, base, reserved):
    send(conn, action="port-check", base=base)
    remote = set(expect(conn, "ports")["available"])
    port_numbers = []
    for row in selected:
        if row["engine"] == gre.ENGINE:
            continue
        def usable(port):
            return port in remote if row["direction"] == "direct" else has_carrier_port(port)
        start = min(base, PORT_LIMIT - 64)
        candidates = [base, *range(start, min(start + 65, PORT_LIMIT + 1))]
        port = next((p for p in candidates if p not in reserved and usable(p)), None)
        if port is None:
            raise ValueError(f"No available carrier port for {row['engine']}/{row['transport']} near {base}.")
        reserved.add(port)
        port_numbers.append(port)
    return iter(port_numbers)


def select_destination(conn, inbound, probe_key):
    target = balance.port(kerov.IntPrompt.ask("Destination service port", default=inbound))
    send(conn, action="prepare", target=target, key=probe_key)
    try:
        return target, balance.port(expect(conn, "prepared")["port"])
    except (OSError, EOFError, ValueError, KeyError) as error:
        raise ValueError(f"Exit probe setup failed: {error}") from error


def choose_group():
    check_core()
    if balance.running("entry"):
        raise ValueError("Stop the existing balancing group before creating a new one.")
    entry = str(ipaddress.IPv4Address(kerov.Prompt.ask("Entry server public IPv4", default=kerov.get_public_ip())))
    control_port = balance.port(kerov.IntPrompt.ask("Temporary pairing TCP port", default=49150))
    protocol = kerov.Prompt.ask("Public traffic protocol", choices=["tcp", "udp", "both"], default="tcp")
    token = secrets.token_hex(32)
    group = secrets.token_hex(6)
    with tempfile.TemporaryDirectory(prefix="kerov-balance-") as directory:
        path = Path(directory)
        with coordinator(entry, control_port, path, token, announce_link) as (conn, peer):
            rows = []
            local = core_inventory()
            info = expect(conn, "cores")
            reported = info.get("engines")
            if not isinstance(reported, list):
                raise ValueError("Invalid exit core list.")
            exit_engines = {engine for engine in ENGINE_TRANSPORTS if engine in reported}
            signature_data = dict(version=PROTOCOL_VERSION, local=core_revision(local), remote=info.get("revision"),
                                  cases=[list(case) for case in CASES])
            results_path = cache_path(entry, peer, protocol)
            cached = cached_results(results_path, signature_data)
            have_cache = sum(usable_row(row, protocol) for row in cached) >= 2
            if have_cache and protocol != "tcp" and "ctunnel" in local & exit_engines and not any(
                    row["engine"] == "ctunnel" and row["display_status"] != "SKIPPED" for row in cached):
                kerov.console.print("Choose retest to include the new C-Tunnel UDP routes.")
            if have_cache and kerov.Prompt.ask("Route test source", choices=["saved", "retest"], default="saved") == "saved":
                rows = cached
                kerov.console.print("Using saved results for this server pair. New tunnels will still get a short health check.")
            else:
                reserved = {control_port, 7777}
                with kerov.BenchmarkBoard("LOAD BALANCING · TESTING ROUTES", CASES) as board:
                    for index, (engine, carrier, direction) in enumerate(CASES, 1):
                        name = f"kb-{group}-{index}"
                        if protocol != "tcp" and engine not in UDP_ENGINES:
                            reason = "This core is only available for TCP forwards in automatic groups."
                            board.mark(index-1, "SKIPPED", reason=reason)
                            rows.append(result_row(engine, carrier, direction, "SKIPPED", reason))
                            continue
                        if engine not in local or engine not in exit_engines:
                            side = "both servers" if engine not in local and engine not in exit_engines else "entry" if engine not in local else "exit"
                            reason = (f"GRE/IPsec requires StrongSwan VICI, iproute2 and iptables on {side}."
                                      if engine == gre.ENGINE else f"{engine} core unavailable on {side}.")
                            board.mark(index-1, "SKIPPED", reason=reason)
                            rows.append(result_row(engine, carrier, direction, "SKIPPED", reason))
                            continue
                        carrier_port = next((p for p in TRIAL_PORTS if p not in reserved
                                             and (direction == "direct" or has_carrier_port(p))), None)
                        if carrier_port is None:
                            reason = "No carrier port available in 49200–49263."
                            board.mark(index-1, "SKIPPED", reason=reason)
                            rows.append(result_row(engine, carrier, direction, "SKIPPED", reason))
                            continue
                        reserved.add(carrier_port)
                        bind = free_port(reserved, guarded=True)
                        trial_key = secrets.token_hex(32)
                        board.mark(index-1, "SETUP")
                        outcome, metrics, note = trial_measure(conn, path, index - 1, engine, carrier, direction, name,
                                                               entry, peer, carrier_port, bind, trial_key, board, protocol)
                        board.mark(index-1, outcome, reason=note, **(metrics or {}))
                        scores = dict(metrics or {})
                        if metrics:
                            scores["score"] = rank(metrics)
                        rows.append(result_row(engine, carrier, direction, outcome, note, **scores))
                rows.sort(key=lambda row: row.get("score", -1), reverse=True)
                if sum(usable_row(row, protocol) for row in rows) >= 2:
                    results_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    balance.write_atomic(results_path, json.dumps(dict(manifest=signature_data, rows=rows)).encode())
            kerov._render_bench_results(rows, title=f"LOAD BALANCING PATH RANKING · {protocol.upper()}")
            selected = choose_members(rows, protocol)
            base = balance.port(kerov.IntPrompt.ask("Preferred carrier port (additional carriers use nearby free ports)", default=2330))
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
            target, remote_probe = select_destination(conn, inbound, probe_key)
            strategy = kerov.Prompt.ask("Balancing strategy (balanced, best, or rotation)",
                                        choices=["balanced","best","rotation"], default="balanced")
            policy = {"strategy":strategy}
            if strategy == "rotation":
                policy["rotationGB"] = kerov.IntPrompt.ask("Rotate after traffic in GB", default=10)
                policy["rotationSeconds"] = kerov.IntPrompt.ask("Maximum seconds before rotation (0 = off)", default=0)
            policy = balance.policy_settings(policy)
            configs = [route_config(row["transport"],f"kb-{group}-{i}",entry,peer,
                                    None if row["engine"] == gre.ENGINE else next(carrier_ports),
                                    free_port(used, guarded=True),target,free_port(used, guarded=True),remote_probe,secrets.token_hex(32),
                                    engine=row["engine"], direction=row["direction"], protocol=protocol)
                       for i,row in enumerate(selected,1)]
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

                def qualified(row):
                    return (protocol == "udp" or row["healthy"]) and (protocol == "tcp" or row["udpHealthy"])

                deadline = time.monotonic() + 35
                while True:
                    preflight = balance.preview({**request, "sampleSpeed": False})
                    verified = {row["name"] for row in preflight["routes"] if qualified(row)}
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
                    raise ValueError("Fewer than two permanent routes passed health checks. Changes were rolled back. Retest if using saved results.")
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
            carriers = [f'{cfg["engine"]}/{cfg["transport"]}:' +
                        (str(cfg["tunnel_port"]) if "tunnel_port" in cfg else "IKE UDP 500/4500")
                        for cfg in configs]
            destination_ready = protocol == "udp" or any(row.get("destinationReady") is True for row in preflight["routes"])
            state = "Load balancing active" if destination_ready else "Tunnel group installed"
            kerov.console.print(kerov.Text(f"{state}: {protocol.upper()} {inbound} → peer {target}; "
                                           f"carriers {', '.join(carriers)}."))
            if not destination_ready:
                kerov.console.print(kerov.Text(
                    f"Tunnels are installed. Waiting for the exit service on 127.0.0.1:{target}.",
                    style=kerov.WARN_C))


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
        raise ValueError("A balancing probe is already in use on this exit server.")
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
    peer = conn.getsockname()[0]
    engines = core_inventory()
    send(conn, action="cores", engines=sorted(engines), revision=core_revision(engines))
    available_ports = set()
    while True:
        task = receive(conn)
        if task.get("action") == "prepare":
            target = balance.port(task["target"])
            exit_key = kerov._added_secret(task["key"],64)
            break
        if task.get("action") == "port-check":
            base = balance.port(task["base"])
            start = min(base, PORT_LIMIT - 64)
            available_ports = {p for p in range(start, min(start + 65, PORT_LIMIT + 1)) if has_carrier_port(p)}
            send(conn, action="ports", available=sorted(available_ports))
            continue
        if task.get("action") != "trial":
            raise ValueError("Unexpected group setup step.")
        engine = task["engine"]
        if engine not in engines or balance.port(task["carrier_port"]) not in TRIAL_PORTS:
            raise ValueError("Invalid trial engine or port.")
        if task["direction"] == "direct" and engine != gre.ENGINE and not has_carrier_port(task["carrier_port"]):
            send(conn, action="trial-ready", ready=False, reason="Trial carrier port is in use on the exit server.")
            continue
        echo = free_port({task["carrier_port"], 7777}, guarded=True)
        cfg = route_config(task["carrier"],task["name"],entry,peer,task["carrier_port"],
                           task["bind"],echo,None,None,task["key"],engine=engine,direction=task["direction"],
                           protocol=task.get("protocol", "tcp"))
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
        if not isinstance(values,list) or not 2 <= len(values) <= balance.MAX_ROUTES:
            raise ValueError(f"Choose between 2 and {balance.MAX_ROUTES} validated group routes.")
        configs = []
        for raw in values:
            traffic, probe = raw["ports"]
            cfg = route_config(raw["transport"],raw["name"],entry,peer,raw.get("tunnel_port"),
                               traffic["bind"],target,probe["bind"],echo,raw["psk"],
                               engine=raw["engine"],direction=raw["direction"], protocol=traffic["proto"])
            if cfg["engine"] not in engines or (cfg["direction"] == "direct" and "tunnel_port" in cfg and cfg["tunnel_port"] not in available_ports):
                raise ValueError("The chosen carrier is unavailable on the exit server.")
            configs.append(cfg)
        ports = [port["bind"] for cfg in configs for port in cfg["ports"]]
        ports.extend(cfg["tunnel_port"] for cfg in configs if "tunnel_port" in cfg)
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
        kerov.console.print("Exit routes and probe are running.")
