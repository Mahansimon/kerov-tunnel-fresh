"""One-shot, explicitly paired setup for a Kerov TCP balancing group."""
from contextlib import contextmanager, ExitStack, suppress
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import ssl
import statistics
import struct
import subprocess
import tempfile
import time

import kerov
import kerov_balance as balance

CARRIERS = ("tcp", "ws", "wss")
PORT_LIMIT = 65535
LINK = "kerov-balance"
CONTROL_TIMEOUT = 300
TRIAL_PORTS = range(49200, 49216)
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
    context.minimum_version = ssl.TLSVersion.TLSv1_2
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
                except (OSError, EOFError, ValueError):
                    if conn is not None:
                        conn.close()
                    continue
                listener.close()
                with conn:
                    conn.settimeout(CONTROL_TIMEOUT)
                    send(conn, action="paired")
                    yield conn, peer[0]
                    return
    raise ValueError("Pairing expired.")


@contextmanager
def peer_connection(config):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE  # The one-use capability pins this exact certificate below.
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.create_connection((config["entry"], config["port"]), timeout=15) as raw:
        with context.wrap_socket(raw, server_hostname="kerov-balance.local") as conn:
            digest = hashlib.sha256(conn.getpeercert(binary_form=True)).hexdigest()
            if not hmac.compare_digest(digest, config["pin"]):
                raise ValueError("The balance pairing certificate does not match the link.")
            send(conn, action="pair", token=config["token"])
            expect(conn, "paired")
            conn.settimeout(CONTROL_TIMEOUT)
            yield conn


def available(port=0, host=LOCAL):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((host, port))
        listener.listen(1)
        return listener.getsockname()[1]


def free_port(reserved, host=LOCAL):
    for _ in range(32):
        port = available(host=host)
        if port not in reserved:
            reserved.add(port)
            return port
    raise ValueError("Unable to allocate a unique internal port.")


def route_config(carrier, name, entry, exit_ip, carrier_port, traffic, target, probe, echo, key):
    if carrier not in CARRIERS or not isinstance(name, str) or not re.fullmatch(r"kb-[a-f0-9]{12}-[1-3]", name):
        raise ValueError("Unknown carrier or invalid group route name.")
    key = kerov._added_secret(key, 64)
    ports = [dict(bind=balance.port(traffic), target=balance.port(target), proto="tcp")]
    if probe is not None:
        ports.append(dict(bind=balance.port(probe), target=balance.port(echo), proto="tcp"))
    return kerov._validate_cfg(dict(name=name, direction="reverse", engine="dagger", transport=carrier,
        iran_ip=str(ipaddress.IPv4Address(entry)), foreign_ip=str(ipaddress.IPv4Address(exit_ip)),
        tunnel_port=balance.port(carrier_port), balance_local=True, psk=key, profile_id=name,
        extra=dict(pool=4), ports=ports))


def check_core():
    if not os.access(kerov.BINS["dagger"], os.X_OK):
        raise ValueError("Install the DaggerConnect core on both servers before pairing.")


@contextmanager
def temporary_route(cfg, side, path):
    with tempfile.TemporaryDirectory(prefix="trial-", dir=path) as temp:
        directory = Path(temp)
        _, config = kerov._dagger_config(cfg, side, cert_directory=directory)
        config_file = directory / "dagger.json"
        kerov._write_private(config_file, json.dumps(config))
        env = dict(os.environ, DC_CHANNEL="offline", DC_VERSION="v4.3.1")
        if side == "iran":
            env["DC_SERVER_PUBLIC_IP"] = cfg["iran_ip"]
        with (directory / "dagger.log").open("w+b") as output:
            process = subprocess.Popen([kerov.BINS["dagger"], "-c", str(config_file)], env=env,
                                       stdout=output, stderr=subprocess.STDOUT)
            try:
                time.sleep(0.35)
                if process.poll() is not None:
                    output.seek(0)
                    detail = output.read(1500).decode(errors="replace").strip().splitlines()
                    raise RuntimeError(f"Dagger {cfg['transport']} could not start"
                                       + (f": {detail[-1]}" if detail else "."))
                yield
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


def measure(port, key):
    rtts = []
    time.sleep(0.65)
    for _ in range(5):
        started = time.monotonic()
        try:
            with socket.create_connection((LOCAL, port), timeout=1.8) as conn:
                kerov._bench_request(conn, b"PING", key)
                if kerov._bench_read_exact(conn, 4) == b"PONG":
                    rtts.append((time.monotonic() - started) * 1000)
        except (OSError, EOFError):
            pass
    if len(rtts) < 3:
        return None
    rates = []
    for action in (b"BULK", b"UPLD"):
        started = time.monotonic()
        with socket.create_connection((LOCAL, port), timeout=2) as conn:
            deadline = started + 5
            kerov._bench_request(conn, action, key)
            for _ in range(kerov.BENCH_PAYLOAD_SIZE // kerov.BENCH_CHUNK):
                kerov._bench_transfer_timeout(conn, deadline)
                if action == b"BULK":
                    kerov._bench_read_exact(conn, kerov.BENCH_CHUNK)
                else:
                    conn.sendall(b"U" * kerov.BENCH_CHUNK)
            if action == b"UPLD":
                kerov._bench_transfer_timeout(conn, deadline)
                if kerov._bench_read_exact(conn, 4) != b"DONE":
                    return None
        rates.append(kerov.BENCH_PAYLOAD_SIZE * 8e-6 / max(0.001, time.monotonic() - started))
    return dict(rtt=statistics.median(rtts), jitter=statistics.stdev(rtts), loss=(5-len(rtts))*20,
                mbps=rates[0], ul_mbps=rates[1])


def rank(row):
    import math
    speed = min(row["mbps"], row["ul_mbps"])
    return (1 - row["loss"] / 100) ** 3 * (1 + math.log1p(speed)) / (1 + (row["rtt"] + row["jitter"]) / 50)


def remove_route(cfg):
    name = cfg["name"]
    kerov._cleanup_tunnel(dict(name=name, engine="dagger", service=f"kerov-dc-{name}",
                               config=str(kerov.KEROV_ETC / "dagger" / f"{name}.json")))
    for suffix in ("crt", "key"):
        (kerov.TLS_DIR / f"dc-{name}.{suffix}").unlink(missing_ok=True)
    balance.systemctl("daemon-reload", check=False)


def install_routes(configs, side, pending):
    for cfg in configs:
        name = cfg["name"]
        if ((kerov.META_DIR / f"{name}.json").exists()
                or (kerov.SYSTEMD_DIR / f"kerov-dc-{name}.service").exists()
                or (kerov.KEROV_ETC / "dagger" / f"{name}.json").exists()):
            raise ValueError(f"Group route {name} already exists.")
        pending.callback(remove_route, cfg)
        service = kerov.deploy_dagger(cfg, side, checked=True)
        if not balance.systemctl("is-active", "--quiet", service, check=False):
            raise RuntimeError(f"Could not start {service}.")


def announce_link(value):
    kerov.print_copyable_link("LOAD BALANCING PAIRING LINK", value,
                              "Open option 11 → Join automatic group on the exit server and paste this link. "
                              "The entry must accept the pairing port and TCP 49200–49215 during testing.")


def choose_group():
    check_core()
    if balance.running("entry"):
        raise ValueError("Stop the existing balancing group before creating a new one.")
    entry = str(ipaddress.IPv4Address(kerov.Prompt.ask("Entry server public IPv4", default=kerov.get_public_ip())))
    control_port = balance.port(kerov.IntPrompt.ask("Temporary pairing TCP port", default=49150))
    token = secrets.token_hex(32)
    group = secrets.token_hex(6)
    with tempfile.TemporaryDirectory(prefix="kerov-balance-") as directory:
        path = Path(directory)
        with coordinator(entry, control_port, path, token, announce_link) as (conn, peer):
            rows = []
            cases = [("dagger", transport, "reverse") for transport in CARRIERS]
            reserved = {control_port}
            with kerov.BenchmarkBoard("LOAD BALANCING · TESTING ROUTES", cases) as board:
                for index, (_, carrier, direction) in enumerate(cases, 1):
                    name = f"kb-{group}-{index}"
                    carrier_port = next((p for p in TRIAL_PORTS if p not in reserved and _available(p)), None)
                    if carrier_port is None:
                        raise ValueError("No testing TCP port is free in the range 49200–49215.")
                    reserved.add(carrier_port)
                    bind = free_port(reserved)
                    trial_key = secrets.token_hex(32)
                    board.mark(index-1, "SETUP")
                    send(conn, action="trial", name=name, carrier=carrier, carrier_port=carrier_port,
                         bind=bind, key=trial_key)
                    remote = expect(conn, "trial-ready")
                    if remote.get("ready") is not True:
                        board.mark(index-1, "START FAIL", reason=str(remote.get("reason", ""))[:200])
                        continue
                    metrics, note = None, ""
                    try:
                        cfg = route_config(carrier, name, entry, peer, carrier_port, bind,
                                           remote["echo"], None, None, trial_key)
                        with temporary_route(cfg, "iran", path):
                            metrics = measure(bind, bytes.fromhex(trial_key))
                    except (OSError, EOFError, ValueError, RuntimeError) as error:
                        note = str(error)[:180]
                    finally:
                        send(conn, action="end-trial")
                        expect(conn, "trial-ended")
                    if metrics is None:
                        board.mark(index-1, "NO ECHO", reason=note)
                    else:
                        board.mark(index-1, "OK", **metrics)
                        rows.append(dict(engine="dagger", transport=carrier, direction=direction,
                                         display_status="OK", score=rank(metrics), **metrics))
            rows.sort(key=lambda row: row["score"], reverse=True)
            if len(rows) < 2:
                raise ValueError("Fewer than two paths passed. No balancing group was created.")
            kerov._render_bench_results(rows, title="LOAD BALANCING PATH RANKING")
            selected = rows[:2]
            base = balance.port(kerov.IntPrompt.ask("First tunnel carrier TCP port", default=2330))
            inbound = balance.port(kerov.IntPrompt.ask("Public inbound TCP port", default=2053))
            target = balance.port(kerov.IntPrompt.ask("Destination service TCP port", default=inbound))
            strategy = kerov.Prompt.ask("Balancing strategy (best or balanced)", choices=["best", "balanced"], default="best")
            if len({base, inbound, control_port}) != 3:
                raise ValueError("The carrier, public inbound and pairing ports must be different.")
            available(base, ANY)
            available(inbound, ANY)
            used = {base, inbound, control_port}
            second = next((p for p in range(base + 1, min(base + 65, PORT_LIMIT + 1))
                           if p not in used and _available(p)), None)
            if second is None:
                raise ValueError("No second carrier TCP port is available near the first one.")
            used.add(second)
            before = balance.config_path("entry")
            original = before.read_bytes() if before.exists() else None
            probe_key = secrets.token_hex(32)
            send(conn, action="prepare", target=target, key=probe_key)
            remote_probe = expect(conn, "prepared")["port"]
            configs = [route_config(row["transport"],f"kb-{group}-{i}",entry,peer,carrier_port,
                                    free_port(used),target,free_port(used),remote_probe,secrets.token_hex(32))
                       for i,(row,carrier_port) in enumerate(zip(selected,(base,second)),1)]
            with ExitStack() as pending:
                send(conn, action="install", routes=configs)
                expect(conn, "installed")
                install_routes(configs, "iran", pending)
                request = dict(mode="entry", action="start", address=ANY, port=inbound, key=probe_key,
                               policy={"strategy":strategy},
                               routes=[dict(name=cfg["name"],traffic=cfg["ports"][0]["bind"],probe=cfg["ports"][1]["bind"])
                                       for cfg in configs])
                deadline = time.monotonic() + 10
                while True:
                    preflight = balance.preview(request)
                    if sum(route["healthy"] for route in preflight["routes"]) >= 2:
                        break
                    if time.monotonic() >= deadline:
                        raise ValueError("The permanent routes did not pass the final test. Changes were rolled back.")
                    time.sleep(0.5)
                balance.change(request)
                pending.callback(restore_group, original)
                send(conn, action="commit")
                expect(conn, "committed")
                pending.pop_all()
            kerov.console.print(kerov.Text(f"Load balancing active: TCP {inbound} → peer TCP {target}; "
                                           f"carriers TCP {base}, {second}."))


def _available(port):
    try:
        available(port, ANY)
        return True
    except OSError:
        return False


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
    while True:
        task = receive(conn)
        if task.get("action") == "prepare":
            break
        if task.get("action") != "trial":
            raise ValueError("Unexpected group setup step.")
        echo = available()
        cfg = route_config(task["carrier"],task["name"],entry,peer,task["carrier_port"],
                           task["bind"],echo,None,None,task["key"])
        with ExitStack() as trial:
            try:
                trial.enter_context(kerov._bench_echo_listener(LOCAL,echo,bytes.fromhex(task["key"])))
                trial.enter_context(temporary_route(cfg,"foreign",directory))
            except (OSError, RuntimeError) as error:
                send(conn, action="trial-ready", ready=False, reason=str(error)[:220])
                continue
            send(conn, action="trial-ready", ready=True, echo=echo)
            expect(conn, "end-trial")
        send(conn, action="trial-ended")
    target = balance.port(task["target"])
    exit_key = kerov._added_secret(task["key"],64)
    with socket.create_connection((LOCAL,target), timeout=3):
        pass
    echo = available()
    previous_path = balance.config_path("probe")
    previous = previous_path.read_bytes() if previous_path.exists() else None
    with ExitStack() as pending:
        balance.change(dict(mode="probe", action="start", port=echo, key=exit_key))
        pending.callback(restore_probe, previous)
        send(conn, action="prepared", port=echo)
        values = expect(conn, "install")["routes"]
        if not isinstance(values,list) or len(values) != 2:
            raise ValueError("Exactly two validated group routes are required.")
        configs = []
        for raw in values:
            traffic, probe = raw["ports"]
            cfg = route_config(raw["transport"],raw["name"],entry,peer,raw["tunnel_port"],
                               traffic["bind"],target,probe["bind"],echo,raw["psk"])
            configs.append(cfg)
        if (len({cfg["name"] for cfg in configs}) != 2
                or len({cfg["transport"] for cfg in configs}) != 2
                or len({cfg["tunnel_port"] for cfg in configs}) != 2):
            raise ValueError("Duplicate group routes are not allowed.")
        install_routes(configs,"foreign",pending)
        send(conn, action="installed")
        expect(conn, "commit")
        send(conn, action="committed")
        pending.pop_all()
        kerov.console.print("Exit routes and probe are running.")
