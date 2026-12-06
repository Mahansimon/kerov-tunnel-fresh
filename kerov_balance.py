"""Optional adaptive TCP balancing over existing Kerov port forwards."""
import asyncio
from collections import deque
import fcntl
import hmac
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import statistics
import subprocess
import sys
import tempfile
import time

ETC = Path("/etc/kerov")
UNITS = Path("/etc/systemd/system")
STATUS = Path("/run/kerov-balance/status.json")
MODES = {"entry": "kerov-balance", "probe": "kerov-balance-probe"}
LOOPBACK = "127.0.0.1"
SAMPLE = 256 * 1024
MAX_ROUTES = 8
CHECK_INTERVAL = 5
SPEED_INTERVAL = 180
DEFAULT_POLICY = dict(strategy="balanced", checkInterval=CHECK_INTERVAL, speedInterval=SPEED_INTERVAL,
                      switchMargin=15, switchChecks=3, rotationGB=10)
POLICY_LIMITS = dict(checkInterval=(2, 60), speedInterval=(30, 1800),
                     switchMargin=(0, 100), switchChecks=(1, 10), rotationGB=(1, 100000))


def policy_settings(values, previous=None):
    if not isinstance(values, dict) or values.keys() - DEFAULT_POLICY.keys():
        raise ValueError("Invalid load balancing policy.")
    policy = {**DEFAULT_POLICY, **(previous or {}), **values}
    if policy["strategy"] not in ("balanced", "best", "rotation"):
        raise ValueError("Select Weighted Balance, Best Path or Rotate by traffic.")
    for key, (low, high) in POLICY_LIMITS.items():
        value = policy[key]
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{key} must be between {low} and {high}.")
    return policy


def config_path(mode):
    return ETC / f"balance-{mode}.json"


def write_atomic(path, data, mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        pending = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fchmod(file.fileno(), mode)
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)


def systemctl(*args, check=True):
    result = subprocess.run(["systemctl", *args], text=True, capture_output=True, timeout=40)
    if check and result.returncode:
        raise RuntimeError(result.stderr.strip() or "systemd operation failed.")
    return not result.returncode


def running(mode):
    return systemctl("is-active", "--quiet", MODES[mode], check=False)


def port(value):
    if type(value) is not int or not 1 <= value <= 65535:
        raise ValueError("Enter a TCP port from 1 to 65535.")
    return value


def catalog():
    """Only show tunnel instances that forward TCP on this host."""
    import kerov
    options = []
    for path in sorted(kerov.META_DIR.glob("*.json")):
        try:
            meta = json.loads(path.read_text())
            engine, direction, role = (meta[key] for key in ("engine", "direction", "role"))
            mapped = (
                (engine in {"backhaul", "brokennode", "dagger"} and direction == "reverse" and role == "server")
                or (engine == "paqet" and role == "client")
                or (engine == "gretap-ipsec" and role == "client" and kerov.is_balance_route(meta))
                or (engine == "ctunnel" and role == "iran" and meta["transport"] in kerov.CTUNNEL_L4)
            )
            if not mapped or meta["transport"] in {"tun", "spoof"}:
                continue
            cfg = kerov._validate_cfg(kerov.decode_link(meta["sync_link"], "kerov"))
            ports = [dict(bind=m["bind"], target=m["target"]) for m in cfg.get("ports", [])
                     if m["proto"] in {"tcp", "both"}]
            if len({m["bind"] for m in ports}) >= 2:
                options.append(dict(name=meta["name"], engine=engine, transport=meta["transport"], ports=ports))
        except (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError, kerov.zlib.error):
            continue
    return options


def settings(mode):
    try:
        return json.loads(config_path(mode).read_text())
    except FileNotFoundError:
        return {}


def describe_routes(routes):
    import kerov
    described = []
    for row in routes:
        name = row["name"]
        details = {}
        if kerov.SAFE_NAME_RE.fullmatch(name):
            try:
                metadata = json.loads((kerov.META_DIR / f"{name}.json").read_text())
                details = {key: metadata[key] for key in ("engine", "transport", "direction")
                           if isinstance(metadata.get(key), str)}
            except (OSError, ValueError, AttributeError):
                pass
        described.append({**row, **details})
    return described


def member_targets(members, options):
    catalogued = {row["name"]: row for row in options}
    anchor = next((row for row in members if row["name"] in catalogued), None)
    if anchor is None:
        return {}
    pins = {port["bind"]: port["target"] for port in catalogued[anchor["name"]]["ports"]}
    targets = {key:pins.get(anchor[key]) for key in ("traffic", "probe")}
    return targets if all(targets.values()) else {}


def compatible_members(config, options):
    members = config.get("routes", [])
    targets = member_targets(members, options)
    if not targets or len(members) >= MAX_ROUTES:
        return []
    occupied = {config["port"], *(row[key] for row in members for key in ("traffic", "probe"))}
    choices = []
    present = {row["name"] for row in members}
    for tunnel in options:
        if tunnel["name"] in present:
            continue
        ports = [port for port in tunnel["ports"] if port["bind"] not in occupied]
        traffic = next((p["bind"] for p in ports if p["target"] == targets["traffic"]), None)
        probe = next((p["bind"] for p in ports if p["target"] == targets["probe"] and p["bind"] != traffic), None)
        if traffic is not None and probe is not None:
            choices.append({key: tunnel[key] for key in ("name", "engine", "transport")} |
                           {"traffic": traffic, "probe": probe})
    return choices


def overview(include_catalog=True):
    entry = settings("entry")
    probe = settings("probe")
    active = running("entry")
    state = {}
    if active:
        try:
            state = json.loads(STATUS.read_text())
        except (FileNotFoundError, ValueError):
            pass
    view = {"active": active, "probeActive": running("probe"), "probePort": probe.get("port"),
            "listenPort": entry.get("port"), "listenAddress": entry.get("address"),
            "configured": entry.get("routes", []), "routes": describe_routes(state.get("routes", [])),
            "policy": {**DEFAULT_POLICY, **entry.get("policy", {})}, "appliedStrategy": state.get("strategy"),
            "destinationPort": entry.get("destinationPort"),
            "preferred": state.get("preferred"), "lastAssigned": state.get("lastAssigned"),
            "rotationBytes": state.get("rotationBytes"),
            "rejected": state.get("rejected", 0)}
    if include_catalog:
        view["catalog"] = catalog()
        view["compatibleMembers"] = compatible_members(entry, view["catalog"]) if active else []
        view["memberTargets"] = member_targets(view["configured"], view["catalog"]) if active else {}
    return view


def validate_entry(data, key):
    if not isinstance(data.get("address"), str):
        raise ValueError("Enter an IPv4 bind address.")
    address = str(ipaddress.IPv4Address(data["address"]))
    listen = port(data.get("port"))
    selected = data.get("routes")
    if not isinstance(selected, list) or not 2 <= len(selected) <= MAX_ROUTES:
        raise ValueError(f"Select between 2 and {MAX_ROUTES} different tunnels.")
    known = {row["name"]: {m["bind"]: m["target"] for m in row["ports"]} for row in catalog()}
    used, names, targets, routes = {listen}, set(), set(), []
    for row in selected:
        if not isinstance(row, dict):
            raise ValueError("Invalid tunnel selection.")
        name, traffic, probe = row.get("name"), port(row.get("traffic")), port(row.get("probe"))
        if not isinstance(name, str) or name in names or name not in known:
            raise ValueError("Select distinct managed tunnels with TCP forwards.")
        ports = known[name]
        if traffic == probe or traffic in used or probe in used or traffic not in ports or probe not in ports:
            raise ValueError("Every tunnel needs two distinct TCP forwards, separate from the public listener.")
        if ports[traffic] == ports[probe]:
            raise ValueError("The test mapping must lead to the remote probe port, separate from the user service.")
        used.update((traffic, probe))
        names.add(name)
        targets.add((ports[traffic], ports[probe]))
        routes.append(dict(name=name, traffic=traffic, probe=probe))
    if len(targets) != 1:
        raise ValueError("Map each selected tunnel to the same destination service port and the same remote probe port.")
    check_destination = data.get("checkDestination") is True
    return dict(address=address, port=listen, key=key, routes=routes,
                checkDestination=check_destination, destinationPort=next(iter(targets))[0] if check_destination else None,
                policy=policy_settings(data.get("policy", {})))


def preview(data):
    key = data.get("key")
    if not isinstance(key, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", key):
        raise ValueError("Provide the same 64-character hexadecimal probe key on both servers.")
    config = validate_entry(data, key)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind((config["address"], config["port"]))
        except OSError as error:
            raise ValueError(f"Public listener is unavailable: {error.strerror or error}.") from error

    async def verify():
        routes = [Route(row, config["checkDestination"]) for row in config["routes"]]
        secret = bytes.fromhex(config["key"])
        for speed in (False, True, False):
            await asyncio.gather(*(route.check(secret, speed) for route in routes))
        eligible = [route for route in routes if route.healthy]
        preferred = max(eligible, key=Route.score, default=None)
        return {"routes": [route.report(0, route is preferred) for route in routes]}

    return asyncio.run(verify())


def change(data):
    mode, action = data.get("mode"), data.get("action")
    live_actions = ("policy", "drain", "activate", "add-member")
    if not isinstance(mode, str) or mode not in MODES or action not in ("start", "stop", *live_actions):
        raise ValueError("Unknown load balancing action.")
    ETC.mkdir(exist_ok=True)
    with (ETC / ".balance.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Another load balancing change is in progress.") from error
        unit = MODES[mode]
        unit_path = UNITS / f"{unit}.service"
        if action == "stop":
            if unit_path.exists():
                systemctl("disable", "--now", unit)
            return
        if action in live_actions:
            if mode != "entry" or not running(mode):
                raise ValueError("Start a balancing group first.")
            config = settings(mode)
            if action == "policy":
                config["policy"] = policy_settings(data.get("policy", {}), config.get("policy"))
            elif action == "activate":
                route = next((r for r in config["routes"] if r["name"] == data.get("route") and not r.get("draining")), None)
                if route is None:
                    raise ValueError("Select an enabled route in the current group.")
                config["policy"] = policy_settings({"strategy":"rotation"}, config.get("policy"))
                config["rotationSelection"] = {"name":route["name"], "id":secrets.token_hex(8)}
            elif action == "add-member":
                pick = next((row for row in compatible_members(config, catalog()) if row["name"] == data.get("route")), None)
                if pick is None:
                    raise ValueError("Select a compatible tunnel that is not already in the group.")
                new_route = {key: pick[key] for key in ("name", "traffic", "probe")}
                validate_entry({**config, "routes":[*config["routes"], new_route]}, config["key"])
                config["routes"].append(new_route)
            else:
                if type(data.get("drain")) is not bool:
                    raise ValueError("Invalid maintenance state.")
                route = next((row for row in config["routes"] if row["name"] == data.get("route")), None)
                if route is None:
                    raise ValueError("Select a tunnel in the current group.")
                if data["drain"] and all(row is route or row.get("draining") for row in config["routes"]):
                    raise ValueError("Keep at least one path available for new connections.")
                route["draining"] = data["drain"]
            write_atomic(config_path(mode), json.dumps(config).encode())
            return
        if running(mode):
            raise ValueError("Stop the service before changing its configuration.")
        key = data.get("key")
        if not isinstance(key, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", key):
            raise ValueError("Provide the same 64-character hexadecimal probe key on both servers.")
        if mode == "entry":
            config = validate_entry(data, key)
        else:
            target = data.get("target")
            config = dict(port=port(data.get("port")), key=key, target=port(target) if target is not None else None)
            if config["target"] == config["port"]:
                raise ValueError("The destination and probe ports must be different.")
        runtime = "RuntimeDirectory=kerov-balance\nRuntimeDirectoryMode=0700" if mode == "entry" else ""
        unit_contents = f"""[Unit]
Description=Kerov TCP load balancing ({mode})
After=network-online.target
Wants=network-online.target
[Service]
Type=notify
ExecStart=/usr/bin/python3 /opt/kerov/kerov_balance.py {mode}
{runtime}
NoNewPrivileges=yes
ProtectSystem=full
ProtectHome=yes
PrivateTmp=yes
UMask=0077
Restart=on-failure
RestartSec=5
TimeoutStartSec=30
[Install]
WantedBy=multi-user.target
""".encode()
        path = config_path(mode)
        previous = path.read_bytes() if path.exists() else None
        previous_unit = unit_path.read_bytes() if unit_path.exists() else None
        write_atomic(path, json.dumps(config).encode())
        try:
            write_atomic(unit_path, unit_contents, 0o644)
            systemctl("daemon-reload")
            systemctl("start", unit)
            systemctl("enable", unit)
        except (OSError, RuntimeError, subprocess.TimeoutExpired):
            try:
                systemctl("stop", unit, check=False)
            finally:
                if previous is None:
                    path.unlink(missing_ok=True)
                else:
                    write_atomic(path, previous)
                if previous_unit is None:
                    unit_path.unlink(missing_ok=True)
                else:
                    write_atomic(unit_path, previous_unit, 0o644)
                systemctl("daemon-reload", check=False)
            raise


def remove_services():
    for unit in MODES.values():
        path = UNITS / f"{unit}.service"
        if path.exists():
            systemctl("disable", "--now", unit)
            path.unlink()


def ready():
    address = os.environ.get("NOTIFY_SOCKET")
    if address:
        if address.startswith("@"):
            address = "\0" + address[1:]
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.sendto(b"READY=1", address)


async def close(writer):
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), 1)
    except (OSError, asyncio.TimeoutError):
        writer.transport.abort()


def signature(key, message):
    return hmac.digest(key, message, "sha256")


class Responder:
    def __init__(self, key, target=None):
        self.key = key
        self.target = target
        self.pending = 0
        self.target_lock = asyncio.Lock()
        self.target_sample = None
        self.checked_target = 0

    async def check_target(self):
        if self.target is None:
            return b"0"
        async with self.target_lock:
            if self.target_sample is None or time.monotonic() - self.checked_target >= 2:
                try:
                    _, writer = await asyncio.wait_for(asyncio.open_connection(LOOPBACK, self.target), 1)
                except (OSError, asyncio.TimeoutError):
                    self.target_sample = b"0"
                else:
                    await close(writer)
                    self.target_sample = b"1"
                self.checked_target = time.monotonic()
            return self.target_sample

    async def accept(self, reader, writer):
        if self.pending >= 32:
            writer.close()
            return
        self.pending += 1
        try:
            await asyncio.wait_for(self.exchange(reader, writer), 4)
        except (OSError, EOFError, asyncio.TimeoutError):
            pass
        finally:
            self.pending -= 1
            await close(writer)

    async def exchange(self, reader, writer):
        # The random challenge and one-time authenticated response prove this
        # exact TCP path can reach the expected responder behind the tunnel.
        nonce = secrets.token_bytes(16)
        writer.write(nonce)
        await writer.drain()
        request = await reader.readexactly(33)
        mode = request[:1]
        if mode not in (b"P", b"S", b"D") or not hmac.compare_digest(request[1:], signature(self.key, nonce + mode)):
            return
        payload = (secrets.token_bytes(SAMPLE) if mode == b"S" else
                   await self.check_target() if mode == b"D" else b"")
        writer.write(payload + signature(self.key, nonce + b"R" + mode + payload))
        await writer.drain()


class ForwardRefused(ConnectionRefusedError):
    def __init__(self, stage):
        self.stage = stage


async def connect_forward(port, stage):
    try:
        return await asyncio.open_connection(LOOPBACK, port)
    except ConnectionRefusedError as error:
        raise ForwardRefused(stage) from error


async def probe_path(route, key, speed):
    started = time.monotonic()
    reader, writer = await connect_forward(route.probe_port, "probe_refused")
    try:
        nonce = await reader.readexactly(16)
        rtt = (time.monotonic() - started) * 1000
        mode = b"S" if speed else b"D" if route.check_destination else b"P"
        writer.write(mode + signature(key, nonce + mode))
        await writer.drain()
        before = time.monotonic()
        payload = await reader.readexactly(SAMPLE if speed else 1 if mode == b"D" else 0)
        proof = await reader.readexactly(32)
        if not hmac.compare_digest(proof, signature(key, nonce + b"R" + mode + payload)):
            raise OSError("Unverified probe response")
        mbps = len(payload) * 8 / (1e6 * max(time.monotonic() - before, 0.001)) if speed else None
    finally:
        await close(writer)
    if not speed:
        _, service = await connect_forward(route.traffic, "traffic_refused")
        await close(service)
    return rtt, mbps, payload == b"1" if mode == b"D" else None


class Route:
    def __init__(self, config, check_destination=False):
        self.name = config["name"]
        self.traffic = config["traffic"]
        self.probe_port = config["probe"]
        self.draining = bool(config.get("draining", False))
        self.results = deque(maxlen=12)
        self.rtts = deque(maxlen=5)
        self.speed = None
        self.checked_speed = 0
        self.successes = self.failures = self.in_use = self.total = self.credit = 0
        self.uploaded = self.downloaded = self.dial_failures = self.dial_streak = 0
        self.healthy = False
        self.check_destination = check_destination
        self.destination_ready = None
        self.reason = "pending"

    async def check(self, key, speed=False):
        try:
            rtt, mbps, destination_ready = await asyncio.wait_for(probe_path(self, key, speed), 4)
        except (OSError, EOFError, asyncio.TimeoutError) as error:
            if speed:
                self.speed = None
                return
            self.destination_ready = None
            self.results.append(False)
            self.successes = 0
            self.failures += 1
            if isinstance(error, asyncio.TimeoutError):
                self.reason = "timeout"
            elif isinstance(error, ForwardRefused):
                self.reason = error.stage
            else:
                self.reason = "incomplete"
            if self.failures >= 2:
                self.healthy = False
                self.credit = 0
            return
        if speed:
            self.speed = round(mbps, 2)
            self.checked_speed = time.time()
            return
        self.results.append(True)
        self.destination_ready = destination_ready
        self.rtts.append(rtt)
        self.failures = self.dial_streak = 0
        self.successes += 1
        self.healthy = self.successes >= 2 or self.healthy
        self.reason = "ready" if self.healthy else "recovering"

    def record_dial_failure(self):
        self.dial_failures += 1
        self.dial_streak += 1
        if self.dial_streak >= 2:
            self.healthy = False
            self.successes = self.credit = 0
            self.reason = "dial"

    def score(self):
        if not self.healthy:
            return 0
        reliability = sum(self.results) / len(self.results)
        latency = statistics.median(self.rtts)
        speed = self.speed or 0
        return reliability ** 3 * (1 + math.log1p(speed)) / (1 + latency / 50)

    def report(self, weight, preferred):
        return dict(name=self.name, healthy=self.healthy, destinationReady=self.destination_ready,
                    active=self.in_use, total=self.total,
                    latency=round(statistics.median(self.rtts), 1) if self.rtts else None, speed=self.speed,
                    success=round(100 * sum(self.results) / len(self.results)) if self.results else None,
                    draining=self.draining, reason=self.reason, score=round(self.score(), 3),
                    weight=weight, preferred=preferred, dialFailures=self.dial_failures,
                    uploaded=self.uploaded, downloaded=self.downloaded,
                    checkedSpeed=self.checked_speed if self.speed is not None else None)


class Balancer:
    def __init__(self, config):
        self.key = bytes.fromhex(config["key"])
        self.routes = [Route(row, config.get("checkDestination", False)) for row in config["routes"]]
        self.policy = {**DEFAULT_POLICY, **config.get("policy", {})}
        self.clients = self.rejected = self.challenger_checks = 0
        self.primary = self.challenger = None
        self.last_assigned = None
        self.rotation_route = None
        self.rotation_base = 0
        self.rotation_selection = None

    def apply_controls(self, config):
        policy = {**DEFAULT_POLICY, **config.get("policy", {})}
        if self.policy != policy:
            if self.policy["strategy"] != policy["strategy"]:
                self.primary = None
                self.rotation_route = None
            self.challenger = None
            self.challenger_checks = 0
            self.policy = policy
        configured = config.get("routes", [])
        names = {route.name for route in self.routes}
        self.routes.extend(Route(row, config.get("checkDestination", False))
                           for row in configured if row["name"] not in names)
        draining = {row["name"] for row in configured if row.get("draining")}
        for route in self.routes:
            if route.draining != (route.name in draining):
                route.credit = 0
                route.draining = route.name in draining
        self.select_primary(count=False)
        selection = config.get("rotationSelection", {})
        if selection.get("id") != self.rotation_selection:
            requested = next((route for route in self.candidates() if route.name == selection.get("name")), None)
            if requested is not None:
                self.rotation_selection = selection.get("id")
                self.begin_rotation(requested)

    def begin_rotation(self, route):
        self.rotation_route = route
        self.rotation_base = route.uploaded + route.downloaded

    def rotation_bytes(self):
        route = self.rotation_route
        return route.uploaded + route.downloaded - self.rotation_base if route is not None else 0

    def rotation_path(self, candidates):
        if not candidates:
            return None
        current = self.rotation_route
        if current in candidates and (len(candidates) == 1 or self.rotation_bytes() < self.policy["rotationGB"] * 10**9):
            return current
        index = self.routes.index(current) + 1 if current in self.routes else 0
        order = self.routes[index:] + self.routes[:index]
        selected = next(route for route in order if route in candidates)
        self.begin_rotation(selected)
        return selected

    def candidates(self, exclude=()):
        return [route for route in self.routes if route.healthy and not route.draining and route not in exclude
                and (not route.check_destination or route.destination_ready is True)]

    def select_primary(self, count):
        candidates = self.candidates()
        best = max(candidates, key=Route.score, default=None)
        if self.primary not in candidates:
            self.primary = best
        if best is self.primary or best.score() <= self.primary.score() * (1 + self.policy["switchMargin"] / 100):
            self.challenger = None
            self.challenger_checks = 0
        elif count:
            if self.challenger is not best:
                self.challenger = best
                self.challenger_checks = 0
            self.challenger_checks += 1
            if self.challenger_checks >= self.policy["switchChecks"]:
                self.primary = best
                self.challenger = None
                self.challenger_checks = 0

    def weights(self, candidates):
        scores = {route: route.score() for route in candidates}
        top = max(scores.values(), default=1)
        return {route: max(1, round(4 * score / top)) for route, score in scores.items()}

    def publish(self):
        strategy = self.policy["strategy"]
        candidates = self.candidates()
        weights = self.weights(candidates) if strategy == "balanced" else {}
        if strategy == "rotation":
            preferred = self.rotation_path(candidates)
        else:
            preferred = self.primary if strategy == "best" else max(weights, key=Route.score, default=None)
        state = dict(strategy=strategy, preferred=preferred.name if preferred else None,
                     lastAssigned=self.last_assigned, rejected=self.rejected,
                     rotationBytes=self.rotation_bytes() if strategy == "rotation" else None,
                     routes=[route.report(weights.get(route, 0), route is preferred) for route in self.routes])
        write_atomic(STATUS, json.dumps(state).encode())

    async def check_all(self, speed=False):
        await asyncio.gather(*(route.check(self.key, speed) for route in self.routes))
        if not speed:
            self.select_primary(count=True)
        self.publish()

    def choose(self, tried):
        candidates = self.candidates(tried)
        if self.policy["strategy"] == "rotation":
            preferred = self.rotation_path(self.candidates())
            return preferred if preferred in candidates else next(iter(candidates), None)
        if self.policy["strategy"] == "best":
            if self.primary in candidates:
                return self.primary
            return max(candidates, key=Route.score, default=None)
        weights = self.weights(candidates)
        if not weights:
            return None
        for route, weight in weights.items():
            route.credit += weight
        selected = max(weights, key=lambda route: route.credit)
        selected.credit -= sum(weights.values())
        return selected

    async def accept(self, reader, writer):
        if self.clients >= 1024:
            self.rejected += 1
            writer.close()
            return
        self.clients += 1
        upstream = None
        active_route = None
        try:
            tried = set()
            deadline = time.monotonic() + 4
            while (remaining := deadline - time.monotonic()) > 0 and (route := self.choose(tried)):
                tried.add(route)
                try:
                    upstream_reader, upstream = await asyncio.wait_for(
                        asyncio.open_connection(LOOPBACK, route.traffic), min(remaining, 1.5))
                except (OSError, asyncio.TimeoutError):
                    route.record_dial_failure()
                    self.select_primary(count=False)
                    continue
                route.dial_streak = 0
                route.total += 1
                route.in_use += 1
                self.last_assigned = route.name
                active_route = route
                await relay(reader, writer, upstream_reader, upstream, route)
                break
            if active_route is None:
                self.rejected += 1
        except OSError:
            pass
        finally:
            if active_route is not None:
                active_route.in_use -= 1
            self.clients -= 1
            if upstream is not None:
                await close(upstream)
            await close(writer)

    async def monitor(self):
        checked = time.monotonic()
        sampled = checked
        probe_job = speed_job = None
        try:
            while True:
                self.apply_controls(settings("entry"))
                now = time.monotonic()
                if now - checked >= self.policy["checkInterval"] and probe_job is None:
                    checked = now
                    probe_job = asyncio.create_task(self.check_all())
                if now - sampled >= self.policy["speedInterval"] and speed_job is None:
                    sampled = now
                    speed_job = asyncio.create_task(self.check_all(speed=True))
                if probe_job is not None and probe_job.done():
                    await probe_job
                    probe_job = None
                if speed_job is not None and speed_job.done():
                    await speed_job
                    speed_job = None
                self.publish()
                await asyncio.sleep(1)
        finally:
            pending = [job for job in (probe_job, speed_job) if job is not None]
            for job in pending:
                job.cancel()
            await asyncio.gather(*pending, return_exceptions=True)


async def copy_stream(reader, writer, route, counter):
    while chunk := await reader.read(65536):
        writer.write(chunk)
        await writer.drain()
        setattr(route, counter, getattr(route, counter) + len(chunk))
    writer.write_eof()


async def relay(reader, writer, upstream_reader, upstream, route):
    tasks = (asyncio.create_task(copy_stream(reader, upstream, route, "uploaded")),
             asyncio.create_task(copy_stream(upstream_reader, writer, route, "downloaded")))
    try:
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def serve(mode):
    config = settings(mode)
    if mode == "probe":
        receiver = Responder(bytes.fromhex(config["key"]), config.get("target"))
        async with await asyncio.start_server(receiver.accept, LOOPBACK, config["port"]) as server:
            ready()
            await server.serve_forever()
    else:
        balancer = Balancer(config)
        # Bind first to check for conflicts, but only accept after preflight.
        async with await asyncio.start_server(balancer.accept, config["address"], config["port"],
                                             start_serving=False) as server:
            await balancer.check_all()
            await asyncio.gather(balancer.check_all(), balancer.check_all(speed=True))
            balancer.primary = None
            await balancer.check_all()
            await server.start_serving()
            ready()
            await balancer.monitor()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in MODES:
        raise SystemExit("Expected entry or probe.")
    asyncio.run(serve(sys.argv[1]))
