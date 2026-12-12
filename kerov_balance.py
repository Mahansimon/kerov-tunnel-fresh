"""Adaptive TCP and UDP balancing over Kerov port forwards."""
import asyncio
from collections import deque
import fcntl
import hmac
import ipaddress
import json
import logging
import math
import os
from pathlib import Path
import re
import secrets
import socket
import statistics
from kerov_health import echo_stats, delay_cost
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
UDP_IDLE = 60
UDP_LIMIT = 1024
TCP_LIMIT = 1024
LISTEN_BACKLOG = 512
UDP_PROBE = b"KEROV-UDP1"
LOG = logging.getLogger("kerov.balance")
CHECK_INTERVAL = 3
SPEED_INTERVAL = 180
DEFAULT_POLICY = dict(strategy="balanced", checkInterval=CHECK_INTERVAL, speedInterval=SPEED_INTERVAL,
                      switchMargin=15, switchChecks=3, rotationGB=10, rotationSeconds=0)
POLICY_LIMITS = dict(checkInterval=(2, 60), speedInterval=(30, 1800),
                     switchMargin=(0, 100), switchChecks=(1, 10), rotationGB=(1, 100000), rotationSeconds=(0, 86400))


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
        raise ValueError("Enter a port from 1 to 65535.")
    return value


def mapping_protocols(mapping):
    proto = mapping.get("proto", "tcp")
    return ("tcp", "udp") if proto == "both" else (proto,)


def local_forward_side(meta, cfg):
    engine = meta.get("engine") or cfg.get("engine")
    role = meta.get("role") or cfg.get("role")
    direction = cfg.get("direction") or meta.get("direction")
    transport = cfg.get("transport") or meta.get("transport")
    if engine == "brokennode" and transport == "spoof":
        return False
    if engine in ("backhaul", "brokennode", "dagger"):
        return direction in (None, "reverse") and role in ("server", "iran", "entry")
    if engine in ("paqet", "tailscale"):
        return role in ("client", "iran", "entry")
    if engine == "gretap-ipsec":
        return role in ("client", "iran", "entry") and cfg.get("balance_local")
    return engine in ("ctunnel", "rakhsh", "overal") and role in ("iran", "entry")


def tunnel_forwards(meta, cfg):
    """Return forwards accessible from the entry host; the carrier is independent."""
    if not local_forward_side(meta, cfg):
        return []
    import kerov
    native_dual = meta.get("engine") == "ctunnel" and cfg.get("transport", meta.get("transport")) in kerov.CTUNNEL_L4
    forwards = {}
    for mapping in cfg.get("ports", []) or []:
        try:
            bind, target = (port(int(mapping[field])) for field in ("bind", "target"))
            protocols = ("tcp", "udp") if native_dual else mapping_protocols(mapping)
            if set(protocols) <= {"tcp", "udp"}:
                forwards.setdefault((bind, target), set()).update(protocols)
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return [dict(bind=bind, target=target, proto="both" if len(protocols) == 2 else next(iter(protocols)))
            for (bind, target), protocols in forwards.items()]


def endpoint_port(value, *, local=False):
    if not isinstance(value, str):
        raise ValueError("Invalid forward endpoint.")
    host, sep, number = value.rpartition(":")
    if not sep or (local and host.strip("[]") not in ("", "0.0.0.0", "127.0.0.1", "::", "localhost")):
        raise ValueError("The forward does not bind to loopback or a wildcard address.")
    return port(int(number))


def configured_forwards(kerov, meta):
    """Read the installed core config for edits and pre-sync-link installations."""
    path = Path(meta.get("config") or "").resolve()
    if not path.is_relative_to(kerov.KEROV_ETC.resolve()) or path.stat().st_size > 512 * 1024:
        return None
    raw = path.read_text()
    engine = meta["engine"]
    if engine == "ctunnel" and path.suffix == ".json":
        return json.loads(raw).get("ports")
    if engine == "rakhsh" and path.suffix == ".toml":
        return kerov.decode_link(meta["sync_link"], "kerov").get("ports")
    if engine in ("gretap-ipsec", "tailscale", "overal") and path.suffix == ".json":
        return json.loads(raw).get("ports")
    if engine == "ctunnel" and path.suffix == ".env":
        if meta.get("transport") in kerov.CTUNNEL_BALANCE_FRP:
            return json.loads(raw)["ports"]
        match = re.search(r'^FORWARDS="([0-9= ]*)"$', raw, re.MULTILINE)
        specs = match[1].split() if match else []
    elif engine == "brokennode" and path.suffix == ".json":
        specs = json.loads(raw).get("ports", [])
    elif engine == "backhaul" and path.suffix == ".toml":
        section = re.search(r"^\[ports\][^\S\n]*\n((?:[^\n]*\n?)*)", raw, re.MULTILINE)
        match = re.search(r"^\s*mapping\s*=\s*\[([^\]]*)\]", section[1], re.MULTILINE) if section else None
        specs = re.findall(r'"([0-9=]+)"', match[1]) if match else []
        if not specs:
            return None
        # The TOML mapping itself has no protocol tag. Where possible keep
        # the protocol recorded by the wizard rather than inferring UDP.
        synced = None
        try:
            synced = kerov.decode_link(meta.get("sync_link", ""), "kerov")
        except (TypeError, ValueError, kerov.zlib.error):
            pass
        recorded = {(int(row["bind"]), int(row["target"])): row.get("proto", "tcp")
                    for row in (synced or {}).get("ports", [])}
        values = number_forwards(specs)
        return [{**row, "proto": recorded.get((row["bind"], row["target"]), "tcp")} for row in values]
    elif engine == "dagger" and path.suffix == ".json":
        doc = json.loads(raw)
        maps = [item for listener in doc.get("listeners", []) for item in listener.get("maps", [])]
        fields = ("bind", "target", "type")
        return address_forwards(maps, fields)
    elif engine == "paqet" and path.suffix in (".yaml", ".yml"):
        doc = kerov.yaml.safe_load(raw)
        return address_forwards(doc.get("forward", []), ("listen", "target", "protocol"))
    else:
        return None
    return number_forwards(specs)


def number_forwards(specs):
    values = []
    for spec in specs:
        match = re.fullmatch(r"([0-9]{1,5})(?:=([0-9]{1,5}))?(?:/(tcp|udp|both))?", spec)
        if match:
            source, target, protocol = match.groups()
            values.append(dict(bind=int(source), target=int(target or source), proto=protocol or "tcp"))
    return values


def address_forwards(rows, fields):
    values = []
    for row in rows:
        try:
            listen, target, proto = (row[key] for key in fields)
            values.append(dict(bind=endpoint_port(listen, local=True), target=endpoint_port(target), proto=proto))
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
    return values


def scan_catalog():
    import kerov
    choices, skipped = [], []
    errors = (ValueError, KeyError, TypeError, OSError, AttributeError, IndexError, kerov.zlib.error, kerov.yaml.YAMLError)
    for path in sorted(kerov.META_DIR.glob("*.json")):
        try:
            meta = json.loads(path.read_text())
            label = {key: meta[key] for key in ("name", "engine", "transport")}
            if not all(isinstance(value, str) for value in label.values()):
                continue
        except errors:
            continue
        cfg = meta.copy()
        try:
            sync = kerov.decode_link(meta.get("sync_link", ""), "kerov")
            if isinstance(sync, dict):
                cfg.update(sync)
        except errors:
            pass
        if not local_forward_side(meta, cfg):
            skipped.append({**label, "reason":"remote"})
            continue
        if (meta["engine"] == "ctunnel" and meta.get("native_name")
                and meta["transport"] not in kerov.CTUNNEL_L4):
            skipped.append({**label, "reason":"nativeLayer3"})
            continue
        try:
            installed = configured_forwards(kerov, meta)
        except errors:
            installed = None
        if installed is not None:
            cfg["ports"] = installed
        if ports := tunnel_forwards(meta, cfg):
            entry = {**label, "ports":ports}
            if meta["engine"] == "tailscale":
                from kerov_tailscale import address
                try:
                    entry["tailnetPeer"] = address(meta.get("endpoint"))
                except ValueError:
                    continue
            choices.append(entry)
        else:
            skipped.append({**label, "reason":"noForward"})
    return choices, skipped


def catalog():
    return scan_catalog()[0]


def settings(mode):
    try:
        return json.loads(config_path(mode).read_text())
    except FileNotFoundError:
        return {}


def live_speed_probe(name):
    config = settings("entry")
    if not config.get("checkDestination") or not running("entry"):
        return None
    route = next((row for row in config.get("routes", []) if row["name"] == name), None)
    if not route or "tcp" not in route.get("probeProtocols", []):
        return None
    return port(route["probe"]), config["key"]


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
    if "target" in anchor:
        return {"traffic": anchor["target"], "probe": anchor.get("probeTarget")}
    pins = {item["bind"]: item["target"] for item in catalogued[anchor["name"]]["ports"]}
    return {key: pins.get(anchor.get(key)) for key in ("traffic", "probe")}


def supports_member(cfg):
    import kerov
    engine, method = cfg["engine"], cfg["transport"]
    if engine == "overal":
        return (engine, method, cfg["direction"]) in kerov.OVERAL_CASES
    if engine == "rakhsh":
        return method in dict(kerov.RAKHSH_TRANSPORTS)
    if engine == "ctunnel":
        return method in kerov.CTUNNEL_L4
    if engine in ("dagger", "brokennode", "backhaul"):
        return cfg["direction"] == "reverse" and method not in ("tun", "spoof")
    return engine == "paqet" and cfg["direction"] == "direct"


def prepare_member(cfg):
    """Plan a standalone tunnel against the active group's real destination."""
    import kerov
    if not supports_member(cfg):
        raise ValueError("Select a supported local port-forwarding transport for this group.")
    entry = settings("entry")
    if not running("entry") or len(entry.get("routes", [])) >= MAX_ROUTES:
        raise ValueError("Start a balancing group with an available member slot first.")
    targets = member_targets(entry["routes"], catalog())
    if not targets.get("traffic"):
        raise ValueError("The group has no identifiable destination forward.")
    protocols = set(entry.get("protocols", ["tcp"]))
    engine, method = cfg["engine"], cfg["transport"]
    from kerov_rakhsh import DATAGRAMS
    datagram = engine == "rakhsh" and method in DATAGRAMS
    if datagram:
        protocols &= {"udp"}
    if engine == "backhaul":
        if method != "tcp":
            protocols.discard("udp")
        else:
            cfg.setdefault("extra", {})["accept_udp"] = "udp" in protocols
    if not protocols:
        raise ValueError("This transport cannot serve the active group's public protocol.")
    protocol = "both" if engine == "ctunnel" or len(protocols) == 2 else next(iter(protocols))
    public = port(entry["port"])
    cfg["ports"] = [dict(bind=public, target=port(targets[label]), proto=protocol)
                    for label in ("traffic", "probe") if targets.get(label)]
    kerov.allocate_local_tunnel_ports(cfg, remap=True, reserved_ports=(public,))
    if datagram and len(cfg["ports"]) > 1:
        from kerov_balance_auto import free_port
        used = {public, cfg["tunnel_port"], *(port["bind"] for port in cfg["ports"])}
        cfg["rakhsh_probe_carrier"] = free_port(used, guarded=True)
    cfg["group_member"] = True
    return {"public":public, "traffic":cfg["ports"][0]["bind"], "target":targets["traffic"],
            "probe":cfg["ports"][1]["bind"] if len(cfg["ports"]) > 1 else None}


def compatible_members(config, options):
    members = config.get("routes", [])
    targets = member_targets(members, options)
    if not targets.get("traffic") or len(members) >= MAX_ROUTES:
        return []
    choices = []
    present = {row["name"] for row in members}
    for tunnel in options:
        if tunnel["name"] in present:
            continue
        for traffic in tunnel["ports"]:
            if traffic["target"] != targets["traffic"]:
                continue
            probes = [None] if not targets.get("probe") else [
                p["bind"] for p in tunnel["ports"] if p["target"] == targets["probe"]]
            public_protocols = set(config.get("protocols") or ("tcp",))
            available = set(mapping_protocols(traffic)) & public_protocols
            if not available:
                continue
            protocol = "both" if len(available) == 2 else next(iter(available))
            for probe in probes:
                pick = dict(name=tunnel["name"], traffic=traffic["bind"], probe=probe, protocol=protocol)
                try:
                    candidate = validate_entry({**config, "routes": [*members, pick]}, config["key"], options=options)
                except ValueError:
                    continue
                if set(candidate["protocols"]) != public_protocols:
                    continue
                choices.append({**pick, "engine":tunnel["engine"], "transport":tunnel["transport"]})
                break
            else:
                continue
            break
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
    sample = state.get("sample")
    if isinstance(sample, (int, float)) and time.time() - sample > 12:
        state = {}
    expected = entry.get("routes", [])
    observed = {row["name"]: row for row in state.get("routes", [])}
    rows = [observed.get(route["name"], {**route, "healthy":False, "reason":"pending",
                                         "udpHealthy":False, "udpReason":"pending"})
            for route in expected] if active else []
    view = {"active": active, "probeActive": running("probe"), "probePort": probe.get("port"),
            "listenPort": entry.get("port"), "listenAddress": entry.get("address"),
            "configured": expected, "routes": describe_routes(rows),
            "policy": {**DEFAULT_POLICY, **entry.get("policy", {})}, "appliedStrategy": state.get("strategy"),
            "destinationPort": entry.get("destinationPort"), "protocols": entry.get("protocols", ["tcp"]),
            "protocol": entry.get("protocol", "auto"),
            "checkDestination": entry.get("checkDestination", False),
            "probeTarget": probe.get("target"),
            "collecting": active and not state,
            "manualPath": entry.get("manualPath"), "lastUDP": state.get("lastUDP"),
            "udpPreferred": state.get("udpPreferred"),
            "udpRejected": state.get("udpRejected", 0),
            "preferred": state.get("preferred"), "lastAssigned": state.get("lastAssigned"),
            "rotationBytes": state.get("rotationBytes"), "rotationNext": state.get("rotationNext"),
            "udpRotationBytes": state.get("udpRotationBytes"), "udpRotationNext": state.get("udpRotationNext"),
            "rotationPool": state.get("rotationPool", []), "udpRotationPool": state.get("udpRotationPool", []),
            "rejected": state.get("rejected", 0)}
    if include_catalog:
        view["catalog"], view["catalogSkipped"] = scan_catalog()
        view["compatibleMembers"] = compatible_members(entry, view["catalog"]) if active else []
        view["memberTargets"] = member_targets(view["configured"], view["catalog"]) if active else {}
    return view


def validate_entry(data, key, *, options=None):
    if not isinstance(data.get("address"), str):
        raise ValueError("Enter an IPv4 bind address.")
    address = str(ipaddress.IPv4Address(data["address"]))
    listen = port(data.get("port"))
    selected = data.get("routes")
    if not isinstance(selected, list) or not 2 <= len(selected) <= MAX_ROUTES:
        raise ValueError(f"Select between 2 and {MAX_ROUTES} different tunnels.")
    mode = data.get("protocol", "auto")
    if mode not in ("auto", "tcp", "udp", "both"):
        raise ValueError("Choose TCP, UDP, or both.")
    allowed = {"tcp", "udp"} if mode in ("auto", "both") else {mode}
    catalog_rows = catalog() if options is None else options
    known = {row["name"]: row["ports"] for row in catalog_rows}
    tailnet_peers = {row["name"]: row["tailnetPeer"] for row in catalog_rows if row.get("tailnetPeer")}
    used, names, targets, routes = set(), set(), set(), []
    for row in selected:
        if not isinstance(row, dict):
            raise ValueError("Invalid tunnel selection.")
        name, traffic = row.get("name"), port(row.get("traffic"))
        probe = port(row["probe"]) if row.get("probe") not in (None, 0, "") else None
        if not isinstance(name, str) or name in names or name not in known:
            raise ValueError("Select distinct managed tunnels with local TCP or UDP forwards.")
        explicit = row.get("protocol")
        if explicit not in (None, "tcp", "udp", "both"):
            raise ValueError("Invalid forward protocol.")
        forwarding = [m for m in known[name] if m["bind"] == traffic
                      and (explicit is None or any(p in mapping_protocols(m) for p in
                                                  (("tcp","udp") if explicit == "both" else (explicit,))))]
        if not forwarding:
            raise ValueError(f"{name}: choose a forward belonging to this tunnel.")
        if len({m["target"] for m in forwarding}) != 1:
            raise ValueError(f"{name}: choose TCP or UDP for this port.")
        target = forwarding[0]["target"]
        traffic_protocols = {p for m in forwarding for p in mapping_protocols(m)} & allowed
        if explicit in ("tcp", "udp"):
            traffic_protocols &= {explicit}
        if not traffic_protocols:
            raise ValueError(f"{name}: the selected mapping does not carry the requested protocol.")
        probe_maps = [m for m in known[name] if m["bind"] == probe and m["target"] != target]
        if probe is not None and (probe == traffic or not probe_maps or len({m["target"] for m in probe_maps}) != 1):
            raise ValueError(f"{name}: the optional probe needs a separate forward to the responder.")
        probe_protocols = {p for m in probe_maps for p in mapping_protocols(m)} & traffic_protocols
        if probe is not None and not probe_protocols:
            raise ValueError(f"{name}: choose a probe that supports the traffic protocol.")
        pairs = {(p, traffic) for p in traffic_protocols} | {(p, probe) for p in probe_protocols}
        if pairs & used or any(p == listen for _, p in pairs):
            raise ValueError("Backend listeners must use distinct local ports per protocol, separate from the public port.")
        used.update(pairs)
        names.add(name)
        targets.add(target)
        selected_proto = "both" if len(traffic_protocols) == 2 else next(iter(traffic_protocols))
        routes.append(dict(name=name, traffic=traffic, probe=probe, protocol=selected_proto,
                           protocols=sorted(traffic_protocols), probeProtocols=sorted(probe_protocols),
                           target=target, probeTarget=probe_maps[0]["target"] if probe_maps else None,
                           draining=row.get("draining", False)))
        if name in tailnet_peers:
            routes[-1]["tailnetPeer"] = tailnet_peers[name]
    if len(targets) != 1:
        raise ValueError("Map each selected tunnel to the same destination service port.")
    protocols = sorted({proto for route in routes for proto in route["protocols"]})
    if not protocols:
        raise ValueError("Select at least one usable transport.")
    if mode == "both" and protocols != ["tcp", "udp"]:
        raise ValueError("Choose at least one TCP mapping and one UDP mapping.")
    check_destination = data.get("checkDestination") is True
    if check_destination and any("tcp" in row["protocols"] and "tcp" not in row["probeProtocols"]
                                 and not row.get("tailnetPeer") for row in routes):
        raise ValueError("Destination checking requires a TCP probe forward.")
    return dict(address=address, port=listen, key=key, routes=routes, protocols=protocols, protocol=mode,
                checkDestination=check_destination, destinationPort=next(iter(targets)) if check_destination else None,
                policy=policy_settings(data.get("policy", {})))


def probe_key(data, *, required=False):
    key = data.get("key", "")
    if key in ("", None) and not required:
        return secrets.token_hex(32)
    if not isinstance(key, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", key):
        raise ValueError("Provide the same 64-character hexadecimal probe key on both servers.")
    return key


def check_listener(config):
    for proto in config["protocols"]:
        kind = socket.SOCK_STREAM if proto == "tcp" else socket.SOCK_DGRAM
        with socket.socket(socket.AF_INET, kind) as listener:
            if proto == "tcp":
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                listener.bind((config["address"], config["port"]))
                if proto == "tcp":
                    listener.listen()
            except OSError as error:
                raise ValueError(f"Public {proto.upper()} listener is unavailable: {error.strerror or error}.") from error


def entry_edit_config(data, current):
    if not current.get("routes"):
        raise ValueError("Create the balancing group before editing it.")
    if data.get("port") == 7777:
        raise ValueError("Port 7777 is reserved for the web panel.")
    key = probe_key({"key": data.get("key") or current.get("key")}) if data.get("key") else current["key"]
    config = validate_entry(data, key)
    old = {row["name"]: row for row in current["routes"]}
    for row in config["routes"]:
        row["draining"] = old.get(row["name"], {}).get("draining", False)
    enabled = {proto for row in config["routes"] if not row["draining"] for proto in row["protocols"]}
    if set(config["protocols"]) - enabled:
        raise ValueError("Keep at least one enabled route for each public protocol.")
    return config


def preview(data, *, editing=False):
    if editing:
        current = settings("entry")
        config = entry_edit_config(data, current)
        if not running("entry") or (current["address"], current["port"]) != (config["address"], config["port"]):
            check_listener(config)
    else:
        selected = data.get("routes")
        key = probe_key(data, required=isinstance(selected, list) and
                        any(isinstance(row, dict) and row.get("probe") for row in selected))
        config = validate_entry(data, key)
        check_listener(config)
    return preview_config(config, sample_speed=data.get("sampleSpeed") is not False)


def preview_config(config, *, sample_speed):
    async def verify():
        routes = [Route(row, config["checkDestination"]) for row in config["routes"]]
        secret = bytes.fromhex(config["key"])
        for _ in range(2):
            listeners = udp_listeners() if "udp" in config["protocols"] else set()
            await asyncio.gather(*(route.check(secret) for route in routes),
                                 *(route.check_udp(secret, listeners) for route in routes))
        tcp = [r for r in routes if not r.draining and r.healthy and
               (not r.check_destination or r.destination_ready is True)]
        udp = [r for r in routes if not r.draining and r.udp_healthy]
        if sample_speed:
            await sample_paths(tcp, secret)
        preferred = max(tcp, key=Route.score, default=None) or max(udp,key=Route.udp_score,default=None)
        ready = (["tcp"] if tcp else []) + (["udp"] if udp else [])
        return {"routes": [route.report(0, route is preferred) for route in routes],
                "protocols": config["protocols"], "readyProtocols": ready}

    return asyncio.run(verify())


def member_units(names):
    import kerov
    if not names:
        return []
    return sorted({row["service"] for row in kerov.list_tunnels() if row["name"] in names
                   and re.fullmatch(r"(?:kerov-[A-Za-z0-9_-]+|ctunnel(?:-engine)?@[A-Za-z0-9_-]+)", row["service"])
                   and row["service"] not in MODES.values()})


def journal_arguments():
    names = {row["name"] for row in settings("entry").get("routes", [])}
    names.update(settings("probe").get("groupMembers", []))
    units = [*MODES.values(), *member_units(names)]
    return ["journalctl", *(arg for unit in units for arg in ("-u", unit)),
            "-n", "500", "--no-pager", "-o", "short-iso"]


def restart_group(mode, unit):
    config = settings(mode)
    if not config:
        raise ValueError("Configure this balancing service first.")
    names = ({row["name"] for row in config.get("routes", []) if not row.get("draining")}
             if mode == "entry" else set(config.get("groupMembers", [])))
    units = member_units(names)
    if mode == "entry":
        config.pop("manualPath", None)
        config.pop("rotationSelection", None)
        write_atomic(config_path(mode), json.dumps(config).encode())
    failure = None
    if units:
        try:
            systemctl("restart", *units)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            failure = error
    systemctl("restart", unit)
    if failure:
        raise RuntimeError(f"The balancing service restarted, but one or more member tunnels failed: {failure}") from failure


def rebind_entry(value, unit):
    new_port = port(value)
    config = settings("entry")
    if not config.get("routes"):
        raise ValueError("Create a group before editing its public port.")
    if new_port == config["port"]:
        return
    if new_port == 7777 or any(new_port in (row["traffic"], row.get("probe")) for row in config["routes"]):
        raise ValueError("Choose a public port different from the panel and local backend ports.")
    import kerov
    for route in config["routes"]:
        name = route["name"]
        if not kerov.SAFE_NAME_RE.fullmatch(name):
            continue
        try:
            meta = json.loads((kerov.META_DIR / f"{name}.json").read_text())
            tunnel = kerov.decode_link(meta.get("sync_link", ""), "kerov")
        except (OSError, ValueError, TypeError, AttributeError, kerov.zlib.error):
            continue
        if new_port in (tunnel.get("tunnel_port"), tunnel.get("ct_port"), tunnel.get("carrier_port")):
            raise ValueError(f"{name} already uses this port for its carrier. Choose another public port.")
    check_listener({**config, "port": new_port})
    path = config_path("entry")
    previous = path.read_bytes()
    active = running("entry")
    write_atomic(path, json.dumps({**config, "port": new_port}).encode())
    if active:
        try:
            systemctl("restart", unit)
            systemctl("is-active", "--quiet", unit)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            write_atomic(path, previous)
            try:
                systemctl("restart", unit)
            except (OSError, RuntimeError, subprocess.SubprocessError) as restore_error:
                raise RuntimeError(f"Original port restored in configuration. Restart the entry group: {restore_error}") from error
            raise


def save_balancing_edit(mode, unit, updated):
    current = config_path(mode)
    previous = current.read_bytes()
    active = running(mode)
    write_atomic(current, json.dumps(updated).encode())
    if active:
        try:
            systemctl("restart", unit)
            systemctl("is-active", "--quiet", unit)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            write_atomic(current, previous)
            try:
                systemctl("restart", unit)
            except (OSError, RuntimeError, subprocess.SubprocessError) as repair:
                raise RuntimeError(f"Original configuration restored. Restart {unit}: {repair}") from error
            raise


def edit_balancing(mode, unit, data):
    previous = settings(mode)
    if not previous:
        raise ValueError("Create the balancing service before editing it.")
    if mode == "probe":
        listen = port(data.get("port"))
        destination = data.get("target")
        destination = port(destination) if destination is not None else None
        if listen in (7777, destination):
            raise ValueError("Choose a separate port for the exit probe responder.")
        if previous.get("port") != listen:
            check_listener({"address":LOOPBACK, "port":listen, "protocols":["tcp", "udp"]})
        key = probe_key(data, required=True) if data.get("key") else previous["key"]
        updated = {**previous, "port":listen, "target":destination, "key":key}
    else:
        updated = entry_edit_config(data, previous)
        if not running(mode) or (updated["address"], updated["port"]) != (previous["address"], previous["port"]):
            check_listener(updated)
        removed_or_changed = (
            {row["name"]: (row["traffic"],row.get("probe")) for row in previous["routes"]}
            != {row["name"]: (row["traffic"],row.get("probe")) for row in updated["routes"]})
        if removed_or_changed or updated["key"] != previous["key"] or updated["checkDestination"] != previous.get("checkDestination", False):
            result = preview_config(updated, sample_speed=False)
            missing = set(updated["protocols"]) - set(result["readyProtocols"])
            if missing:
                raise ValueError("No selected path passed for " + ", ".join(sorted(missing)).upper() +
                                 ". Check the backend forwards and the responder key on the exit server.")
    if mode == "entry" and all(updated.get(field) == previous.get(field) for field in
                               ("address","port","routes","protocols","checkDestination","key")):
        # Policy is already read live by the running balancer.
        write_atomic(config_path(mode), json.dumps({**previous, "policy":updated["policy"]}).encode())
    elif updated != previous:
        save_balancing_edit(mode, unit, updated)


def change(data):
    mode, action = data.get("mode"), data.get("action")
    live_actions = ("policy", "drain", "activate", "automatic", "add-member")
    if not isinstance(mode, str) or mode not in MODES or action not in ("start", "stop", "restart", "rebind", "edit", *live_actions):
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
        if action == "restart":
            if not unit_path.exists():
                raise ValueError("Configure this balancing service first.")
            restart_group(mode, unit)
            return
        if action == "edit":
            if not unit_path.is_file():
                raise ValueError("Configure this balancing service before editing it.")
            edit_balancing(mode, unit, data)
            return
        if action == "rebind":
            if mode != "entry" or not unit_path.is_file():
                raise ValueError("Edit the public port on the entry server with a configured group.")
            rebind_entry(data.get("port"), unit)
            return
        if action in live_actions:
            if mode != "entry" or not running(mode):
                raise ValueError("Start a balancing group first.")
            config = settings(mode)
            if action == "policy":
                previous = config.get("policy", {})
                config["policy"] = policy_settings(data.get("policy", {}), previous)
                if config["policy"]["strategy"] != previous.get("strategy", DEFAULT_POLICY["strategy"]):
                    config.pop("manualPath", None)
                    config.pop("rotationSelection", None)
            elif action == "activate":
                route = next((r for r in config["routes"] if r["name"] == data.get("route") and not r.get("draining")), None)
                if route is None:
                    raise ValueError("Select an enabled route in the current group.")
                if config.get("policy", {}).get("strategy") == "rotation":
                    config.pop("manualPath", None)
                    config["rotationSelection"] = {"name":route["name"], "id":secrets.token_hex(8)}
                else:
                    config["manualPath"] = route["name"]
            elif action == "automatic":
                config.pop("manualPath", None)
                config.pop("rotationSelection", None)
            elif action == "add-member":
                pick = next((row for row in compatible_members(config, catalog()) if row["name"] == data.get("route")), None)
                if pick is None:
                    raise ValueError("Select a compatible tunnel that is not already in the group.")
                new_route = {key: pick[key] for key in ("name", "traffic", "probe", "protocol")}
                updated = validate_entry({**config, "routes":[*config["routes"], new_route]}, config["key"])
                if updated["protocols"] != config.get("protocols", ["tcp"]):
                    raise ValueError("Changing public protocols requires recreating the group.")
                config["routes"] = updated["routes"]
            else:
                if type(data.get("drain")) is not bool:
                    raise ValueError("Invalid maintenance state.")
                route = next((row for row in config["routes"] if row["name"] == data.get("route")), None)
                if route is None:
                    raise ValueError("Select a tunnel in the current group.")
                if data["drain"]:
                    current = set(route.get("protocols", ["tcp"]))
                    remaining = {proto for row in config["routes"] if row is not route and not row.get("draining")
                                 for proto in row.get("protocols", ["tcp"])}
                    if current - remaining:
                        raise ValueError("Keep at least one enabled path for each public protocol.")
                route["draining"] = data["drain"]
            write_atomic(config_path(mode), json.dumps(config).encode())
            return
        if running(mode):
            raise ValueError("Stop the service before changing its configuration.")
        if mode == "entry":
            selected = data.get("routes")
            key = probe_key(data, required=isinstance(selected, list) and
                            any(isinstance(row, dict) and row.get("probe") for row in selected))
            config = validate_entry(data, key)
            check_listener(config)
        else:
            key = probe_key(data, required=True)
            target = data.get("target")
            config = dict(port=port(data.get("port")), key=key, target=port(target) if target is not None else None)
            if config["target"] == config["port"]:
                raise ValueError("The destination and probe ports must be different.")
        runtime = "RuntimeDirectory=kerov-balance\nRuntimeDirectoryMode=0700" if mode == "entry" else ""
        unit_contents = f"""[Unit]
Description=Kerov TCP and UDP load balancing ({mode})
After=network-online.target
Wants=network-online.target
[Service]
Type=notify
ExecStart=/usr/bin/python3 /opt/kerov/kerov_balance.py {mode}
{runtime}
NoNewPrivileges=yes
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
RestrictAddressFamilies=AF_INET AF_UNIX
RestrictSUIDSGID=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectSystem=full
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
UMask=0077
Restart=on-failure
RestartSec=5
TimeoutStartSec=30
LimitNOFILE=16384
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
        if mode not in (b"P", b"S", b"D", b"U") or not hmac.compare_digest(request[1:], signature(self.key, nonce + mode)):
            return
        payload = (secrets.token_bytes(SAMPLE) if mode == b"S" else
                   await self.check_target() if mode == b"D" else b"")
        if mode == b"U":
            await reader.readexactly(SAMPLE)
        writer.write(payload + signature(self.key, nonce + b"R" + mode + payload))
        await writer.drain()


class DatagramProbe(asyncio.DatagramProtocol):
    def __init__(self, key):
        self.key = key

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, address):
        if len(data) != len(UDP_PROBE) + 16 + 32 or not data.startswith(UDP_PROBE):
            return
        challenge, proof = data[:-32], data[-32:]
        if hmac.compare_digest(proof, signature(self.key, b"Q" + challenge)):
            self.transport.sendto(signature(self.key, b"R" + challenge), address)


async def check_udp_probe(port_number, key):
    loop = asyncio.get_running_loop()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setblocking(False)
        sock.connect((LOOPBACK, port_number))
        start = time.monotonic()
        challenge = UDP_PROBE + secrets.token_bytes(16)
        await loop.sock_sendall(sock, challenge + signature(key, b"Q" + challenge))
        proof = await asyncio.wait_for(loop.sock_recv(sock, 64), 2)
        if not hmac.compare_digest(proof, signature(key, b"R" + challenge)):
            raise OSError("Unverified UDP response")
        return (time.monotonic() - start) * 1000


def udp_listeners():
    listeners = set()
    for family, addresses in (("udp", {"00000000", "0100007F"}),
                              ("udp6", {"0" * 32})):
        try:
            rows = Path("/proc/net", family).read_text().splitlines()[1:]
        except OSError:
            continue
        for row in rows:
            fields = row.split()
            host, listen = fields[1].split(":")
            if host in addresses and fields[3] == "07":
                listeners.add(int(listen, 16))
    return listeners


class ForwardRefused(ConnectionRefusedError):
    def __init__(self, stage):
        self.stage = stage


async def connect_forward(port, stage):
    try:
        return await asyncio.open_connection(LOOPBACK, port)
    except ConnectionRefusedError as error:
        raise ForwardRefused(stage) from error


async def probe_path(route, key, speed):
    if "tcp" not in route.probe_protocols:
        if speed:
            return None, None, None
        started = time.monotonic()
        _, service = await connect_forward(route.traffic, "traffic_refused")
        await close(service)
        ready = None
        if route.tailnet_peer:
            from kerov_tailscale import _socket
            with _socket(socket.SOCK_STREAM) as sock:
                try:
                    await asyncio.get_running_loop().sock_connect(sock, (route.tailnet_peer, route.target))
                except OSError as error:
                    raise ForwardRefused("destination_refused") from error
            ready = True
        return (time.monotonic() - started) * 1000, None, ready
    started = time.monotonic()
    reader, writer = await connect_forward(route.probe_port, "probe_refused")
    try:
        nonce = await reader.readexactly(16)
        rtt = (time.monotonic() - started) * 1000
        mode = b"U" if speed == "upload" else b"S" if speed else b"D" if route.check_destination else b"P"
        writer.write(mode + signature(key, nonce + mode))
        await writer.drain()
        before = time.monotonic()
        if mode == b"U":
            writer.write(secrets.token_bytes(SAMPLE))
            await writer.drain()
        payload = await reader.readexactly(SAMPLE if mode == b"S" else 1 if mode == b"D" else 0)
        proof = await reader.readexactly(32)
        if not hmac.compare_digest(proof, signature(key, nonce + b"R" + mode + payload)):
            raise OSError("Unverified probe response")
        mbps = SAMPLE * 8 / (1e6 * max(time.monotonic() - before, 0.001)) if speed else None
    finally:
        await close(writer)
    if not speed and "tcp" in route.protocols:
        _, service = await connect_forward(route.traffic, "traffic_refused")
        await close(service)
    return rtt, mbps, payload == b"1" if mode == b"D" else None


async def sample_paths(routes, key):
    # Only bandwidth samples are serialized. Health probes keep running independently.
    for route in routes:
        if route.healthy and not route.draining:
            await route.check(key, speed=True)


def path_quality(delays, outcomes):
    if not delays:
        return 0
    weights = [0.85**i for i in range(len(outcomes))]
    reliability = (sum(w*ok for w,ok in zip(weights,reversed(outcomes))) / sum(weights)
                   if weights else 1)
    return reliability**3 / (1 + delay_cost(echo_stats(list(delays))) / 50)


class Route:
    def __init__(self, config, check_destination=False):
        self.name = config["name"]
        self.traffic = config["traffic"]
        self.tailnet_peer = config.get("tailnetPeer")
        self.target = config.get("target")
        self.probe_port = config.get("probe")
        self.protocols = config.get("protocols", ["tcp"])
        self.probe_protocols = config.get("probeProtocols", ["tcp"] if self.probe_port else [])
        self.udp_healthy = False
        self.udp_reason = "pending"
        self.udp_successes = self.udp_failures = 0
        self.udp_rtts = deque(maxlen=20)
        self.udp_results = deque(maxlen=12)
        self.udp_credit = self.udp_active = self.udp_total = 0
        self.udp_risk = 0
        self.udp_up = self.udp_down = 0
        self.draining = bool(config.get("draining", False))
        self.results = deque(maxlen=12)
        self.rtts = deque(maxlen=20)
        self.connecting = 0
        self.speed_samples = deque(maxlen=3)
        self.speed = self.up_speed = None
        self.speed_misses = 0
        self.tcp_quality = self.udp_quality = 0
        self.checked_speed = 0
        self.successes = self.failures = self.in_use = self.total = self.credit = 0
        self.uploaded = self.downloaded = self.dial_failures = self.dial_streak = 0
        self.healthy = False
        self.check_destination = check_destination and "tcp" in self.protocols
        self.destination_ready = None
        self.reason = "pending"

    async def check(self, key, speed=False):
        if "tcp" not in self.protocols or (speed and "tcp" not in self.probe_protocols):
            return
        before = self.healthy, self.reason
        try:
            rtt, mbps, destination_ready = await asyncio.wait_for(probe_path(self, key, speed), 4)
            if speed:
                _, upload, _ = await asyncio.wait_for(probe_path(self, key, "upload"), 4)
        except (OSError, EOFError, asyncio.TimeoutError) as error:
            if speed:
                self.speed_misses += 1
                if self.speed_misses >= 2:
                    self.reset_speed()
                return
            self.destination_ready = None
            self.results.append(False)
            self.tcp_quality = path_quality(self.rtts,self.results)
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
                self.reset_speed()
                self.credit = 0
            self.log_change(before, "tcp")
            return
        if speed:
            if not self.healthy:
                return
            self.speed_misses = 0
            self.speed_samples.append((mbps,upload))
            self.speed, self.up_speed = (round(statistics.median(v),2) for v in zip(*self.speed_samples))
            self.checked_speed = time.time()
            return
        self.results.append(True)
        self.destination_ready = destination_ready
        self.rtts.append(rtt)
        self.tcp_quality = path_quality(self.rtts,self.results)
        self.failures = 0
        self.successes += 1
        self.healthy = self.successes >= 2 or self.healthy
        self.reason = ("ready" if self.tailnet_peer or "tcp" in self.probe_protocols else "local_only") if self.healthy else "recovering"
        self.log_change(before, "tcp")

    def log_change(self, before, protocol):
        state = (self.healthy, self.reason) if protocol == "tcp" else (self.udp_healthy, self.udp_reason)
        if before != state:
            LOG.info("route=%s protocol=%s healthy=%s reason=%s", self.name, protocol, *state)

    async def check_udp(self, key, listeners):
        if "udp" not in self.protocols:
            return
        before = self.udp_healthy, self.udp_reason
        try:
            if self.traffic not in listeners:
                raise ForwardRefused("traffic_refused")
            if "udp" in self.probe_protocols:
                self.udp_rtts.append(await check_udp_probe(self.probe_port, key))
        except (OSError, asyncio.TimeoutError) as error:
            self.udp_results.append(False)
            self.udp_successes = 0
            self.udp_failures += 1
            if self.udp_failures >= 2:
                self.udp_healthy = False
                self.udp_credit = 0
            self.udp_reason = error.stage if isinstance(error, ForwardRefused) else "udp_timeout"
        else:
            self.udp_results.append(True)
            self.udp_failures = 0
            self.udp_successes += 1
            if self.udp_successes >= 2:
                self.udp_risk = 0
            self.udp_healthy = self.udp_healthy or self.udp_successes >= 2
            self.udp_reason = ("ready" if "udp" in self.probe_protocols else "local_only") if self.udp_healthy else "recovering"
        self.udp_quality = path_quality(self.udp_rtts,self.udp_results)
        self.log_change(before, "udp")

    def record_dial_failure(self):
        self.results.append(False)
        self.tcp_quality = path_quality(self.rtts,self.results)
        self.dial_failures += 1
        self.dial_streak += 1
        if self.dial_streak >= 2:
            self.healthy = False
            self.successes = self.credit = 0
            self.reason = "dial"
            self.reset_speed()

    def reset_speed(self):
        self.speed_samples.clear()
        self.speed = self.up_speed = None

    def score(self):
        if not self.healthy:
            return 0
        if not self.tailnet_peer and "tcp" not in self.probe_protocols:
            return .05 / (1 + self.dial_streak)
        speed = min(self.speed or 0, self.up_speed or 0)
        return self.tcp_quality * (1 + math.log1p(speed)/(1+self.speed_misses)) / (1+self.dial_streak)

    def udp_score(self):
        return self.udp_quality if self.udp_healthy else 0

    def report(self, weight, preferred):
        return dict(name=self.name, healthy=self.healthy, destinationReady=self.destination_ready,
                    active=self.in_use, connecting=self.connecting, total=self.total, uploadSpeed=self.up_speed,
                    p95=round(echo_stats(list(self.rtts))["p95"],1) if self.rtts else None,
                    jitter=round(echo_stats(list(self.rtts))["jitter"],1) if self.rtts else None,
                    samples=len(self.rtts), udpSamples=len(self.udp_rtts),
                    udpP95=round(echo_stats(list(self.udp_rtts))["p95"],1) if self.udp_rtts else None,
                    udpSuccess=round(100*sum(self.udp_results)/len(self.udp_results)) if self.udp_rtts else None,
                    latency=round(statistics.median(self.rtts), 1) if self.rtts else None, speed=self.speed,
                    success=round(100 * sum(self.results) / len(self.results)) if self.results else None,
                    draining=self.draining, reason=self.reason, score=round(self.score(), 3),
                    routingBlock=("destination" if self.healthy and self.check_destination
                                  and self.destination_ready is not True else None),
                    weight=weight, preferred=preferred, dialFailures=self.dial_failures,
                    uploaded=self.uploaded, downloaded=self.downloaded,
                    checkedSpeed=self.checked_speed if self.speed is not None else None,
                    protocols=self.protocols, udpHealthy=self.udp_healthy, udpReason=self.udp_reason,
                    udpActive=self.udp_active, udpTotal=self.udp_total, udpUploaded=self.udp_up,
                    udpDownloaded=self.udp_down,
                    udpLatency=round(statistics.median(self.udp_rtts), 1) if self.udp_rtts else None,
                    probeProtocols=self.probe_protocols)


class Balancer:
    def __init__(self, config):
        self.key = bytes.fromhex(config["key"])
        self.routes = [Route(row, config.get("checkDestination", False)) for row in config["routes"]]
        self.policy = {**DEFAULT_POLICY, **config.get("policy", {})}
        self.clients = self.rejected = self.challenger_checks = 0
        self.primary = self.challenger = None
        self.udp_primary = self.udp_challenger = None
        self.udp_challenger_checks = 0
        self.last_assigned = None
        self.rotation_route = None
        self.rotation_base = 0
        self.rotation_started = self.udp_started = time.monotonic()
        self.rotation_selection = None
        self.manual_path = config.get("manualPath")
        self.last_udp = None
        self.udp_rejected = 0
        self.udp_rotation = None
        self.udp_base = 0
        self.sample_cursor = 0
        self.forced_turn = {"tcp":None, "udp":None}

    def apply_controls(self, config):
        policy = {**DEFAULT_POLICY, **config.get("policy", {})}
        manual = config.get("manualPath")
        if manual != self.manual_path:
            LOG.info("manual_path=%s", manual or "automatic")
            self.manual_path = manual
        if self.policy != policy:
            if self.policy["strategy"] != policy["strategy"]:
                self.primary = self.udp_primary = None
                self.rotation_route = self.udp_rotation = None
                self.forced_turn = {"tcp":None, "udp":None}
                for route in self.routes:
                    route.credit = route.udp_credit = 0
            self.challenger = self.udp_challenger = None
            self.challenger_checks = self.udp_challenger_checks = 0
            self.policy = policy
        configured = config.get("routes", [])
        names = {route.name for route in self.routes}
        self.routes.extend(Route(row, config.get("checkDestination", False))
                           for row in configured if row["name"] not in names)
        draining = {row["name"] for row in configured if row.get("draining")}
        for route in self.routes:
            if route.draining != (route.name in draining):
                route.credit = route.udp_credit = 0
                route.draining = route.name in draining
        self.select_primary(count=False)
        selection = config.get("rotationSelection", {})
        if selection.get("id") != self.rotation_selection:
            self.rotation_selection = selection.get("id")
            if self.rotation_selection is None:
                self.forced_turn = {"tcp":None, "udp":None}
            for candidates, protocol in ((self.candidates(), "tcp"), (self.udp_candidates(), "udp")):
                requested = next((route for route in candidates if route.name == selection.get("name")), None)
                if requested is not None:
                    self.begin_rotation(requested, protocol, forced=True)

    def begin_rotation(self, route, protocol="tcp", *, forced=False):
        self.forced_turn[protocol] = route if forced else None
        if protocol == "udp":
            self.udp_rotation = route
            self.udp_base = route.udp_up + route.udp_down
            self.udp_started = time.monotonic()
        else:
            self.rotation_route = route
            self.rotation_base = route.uploaded + route.downloaded
            self.rotation_started = time.monotonic()
        LOG.info("rotation_%s=%s", protocol, route.name)

    def rotation_bytes(self):
        route = self.rotation_route
        return route.uploaded + route.downloaded - self.rotation_base if route is not None else 0

    def udp_rotation_bytes(self):
        route = self.udp_rotation
        return route.udp_up + route.udp_down - self.udp_base if route is not None else 0

    def rotation_due(self, started, byte_count):
        seconds = self.policy["rotationSeconds"]
        return byte_count >= self.policy["rotationGB"] * 10**9 or (seconds > 0 and time.monotonic() - started >= seconds)

    def ordered_after(self, route):
        index = self.routes.index(route) + 1 if route in self.routes else 0
        return self.routes[index:] + self.routes[:index]

    def quality_pool(self, candidates, protocol):
        score = Route.udp_score if protocol == "udp" else Route.score
        ranked = sorted(candidates, key=score, reverse=True)
        if len(ranked) <= 2:
            return ranked
        floor = score(ranked[0]) / (1 + self.policy["switchMargin"] / 100)
        return ranked[:2] + [route for route in ranked[2:] if score(route) >= floor]

    def rotation_path(self, candidates, protocol="tcp"):
        pool = self.quality_pool(candidates, protocol)
        if not pool:
            return None
        if protocol == "udp":
            current, started, used = self.udp_rotation, self.udp_started, self.udp_rotation_bytes()
        else:
            current, started, used = self.rotation_route, self.rotation_started, self.rotation_bytes()
        if current in pool or (current in candidates and self.forced_turn[protocol] is current):
            if (len(pool) == 1 and current in pool) or not self.rotation_due(started, used):
                return current
        else:
            return pool[0]
        return next(route for route in self.ordered_after(current) if route in pool)

    def candidates(self, exclude=()):
        return [route for route in self.routes if "tcp" in route.protocols and route.healthy and not route.draining and route not in exclude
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

    def select_udp_primary(self, candidates, *, count=False):
        best = max(candidates, key=Route.udp_score, default=None)
        if self.udp_primary not in candidates:
            self.udp_primary = best
        if best is self.udp_primary or best.udp_score() <= self.udp_primary.udp_score() * (1 + self.policy["switchMargin"] / 100):
            self.udp_challenger = None
            self.udp_challenger_checks = 0
        elif count:
            if self.udp_challenger is not best:
                self.udp_challenger = best
                self.udp_challenger_checks = 0
            self.udp_challenger_checks += 1
            if self.udp_challenger_checks >= self.policy["switchChecks"]:
                self.udp_primary = best
                self.udp_challenger = None
                self.udp_challenger_checks = 0
        return self.udp_primary

    def weights(self, candidates, udp=False):
        # A small prior avoids oscillation at low load. A busy route stays usable.
        quality = {r: (r.udp_score() if udp else r.score()) for r in candidates}
        load = {r: (r.udp_active if udp else r.in_use+r.connecting) for r in candidates}
        baseline = min(load.values(), default=0) + 4
        adjusted = {r: (q or .01) * math.sqrt(baseline/(4+load[r])) for r,q in quality.items()}
        top = max(adjusted.values(),default=1)
        return {r:max(1,round(32*q/top)) for r,q in adjusted.items()}

    def publish(self):
        strategy = self.policy["strategy"]
        candidates = self.candidates()
        weights = self.weights(candidates) if strategy == "balanced" else {}
        tcp_pending = udp_pending = None
        udp_routes = self.udp_candidates()
        udp_weights = self.weights(udp_routes, True) if strategy == "balanced" else {}
        if strategy == "rotation":
            tcp_pending = self.rotation_path(candidates)
            udp_pending = self.rotation_path(udp_routes, "udp")
            preferred = self.rotation_route if self.rotation_route in candidates else tcp_pending
            udp_preferred = self.udp_rotation if self.udp_rotation in udp_routes else udp_pending
        else:
            preferred = self.primary if strategy == "best" else max(weights, key=weights.get, default=None)
            udp_preferred = self.udp_preferred(udp_routes) if udp_routes else None
        preferred = next((r for r in candidates if r.name == self.manual_path), preferred)
        udp_preferred = next((r for r in udp_routes if r.name == self.manual_path), udp_preferred)
        state = dict(sample=time.time(), strategy=strategy, preferred=preferred.name if preferred else None,
                     lastAssigned=self.last_assigned, rejected=self.rejected, lastUDP=self.last_udp,
                     udpPreferred=udp_preferred.name if udp_preferred else None, udpRejected=self.udp_rejected,
                     rotationBytes=self.rotation_bytes() if strategy == "rotation" else None,
                     udpRotationBytes=self.udp_rotation_bytes() if strategy == "rotation" else None,
                     rotationNext=tcp_pending.name if tcp_pending and tcp_pending is not self.rotation_route else None,
                     udpRotationNext=udp_pending.name if udp_pending and udp_pending is not self.udp_rotation else None,
                     rotationPool=[r.name for r in self.quality_pool(candidates, "tcp")] if strategy == "rotation" else [],
                     udpRotationPool=[r.name for r in self.quality_pool(udp_routes, "udp")] if strategy == "rotation" else [],
                     routes=[dict(route.report(weights.get(route, 0), route is preferred), udpWeight=udp_weights.get(route,0)) for route in self.routes])
        write_atomic(STATUS, json.dumps(state).encode())

    async def check_all(self, speed=False):
        if speed:
            routes = self.candidates()
            if routes:
                offset = self.sample_cursor % len(routes)
                self.sample_cursor += 1
                await sample_paths(routes[offset:]+routes[:offset],self.key)
            self.publish()
            return
        jobs = [route.check(self.key) for route in self.routes]
        if any("udp" in route.protocols for route in self.routes):
            listeners = udp_listeners()
            jobs.extend(route.check_udp(self.key, listeners) for route in self.routes)
        await asyncio.gather(*jobs)
        self.select_primary(count=True)
        self.select_udp_primary(self.udp_candidates(), count=True)
        self.publish()

    def choose(self, tried):
        candidates = self.candidates(tried)
        manual = next((r for r in candidates if r.name == self.manual_path), None)
        if manual is not None:
            return manual
        if self.policy["strategy"] == "rotation":
            if tried:
                ring = [route for route in self.ordered_after(self.rotation_route) if route in candidates]
                pool = self.quality_pool(self.candidates(), "tcp")
                return next((route for route in ring if route in pool), next(iter(ring), None))
            preferred = self.rotation_path(candidates)
            if preferred is not None and preferred is not self.rotation_route:
                self.begin_rotation(preferred)
            return preferred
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

    def udp_candidates(self):
        return [route for route in self.routes if route.udp_healthy and not route.draining]

    def udp_preferred(self, candidates):
        manual = next((r for r in candidates if r.name == self.manual_path), None)
        if manual is not None:
            return manual
        if self.policy["strategy"] == "rotation":
            return self.rotation_path(candidates, "udp")
        if self.policy["strategy"] == "best":
            return self.select_udp_primary(candidates)
        # Prefer measured paths, then shed load when qualities are tied.
        return max(candidates, key=lambda route: (route.udp_score(), -route.udp_active))

    def choose_datagram(self):
        candidates = self.udp_candidates()
        if not candidates:
            return None
        preferred = self.udp_preferred(candidates)
        if self.policy["strategy"] == "rotation" and preferred is not self.udp_rotation and preferred.name != self.manual_path:
            self.begin_rotation(preferred, "udp")
        if self.policy["strategy"] != "balanced" or preferred.name == self.manual_path:
            return preferred
        weights = self.weights(candidates, True)
        for route, weight in weights.items():
            route.udp_credit += weight
        selected = max(candidates, key=lambda r: r.udp_credit)
        selected.udp_credit -= sum(weights.values())
        return selected

    async def accept(self, reader, writer):
        if self.clients >= TCP_LIMIT:
            self.rejected += 1
            await close(writer)
            return
        self.clients += 1
        upstream = None
        active_route = None
        try:
            tried = set()
            deadline = time.monotonic() + 4
            while (remaining := deadline - time.monotonic()) > 0 and (route := self.choose(tried)):
                tried.add(route)
                route.connecting += 1
                try:
                    upstream_reader, upstream = await asyncio.wait_for(
                        asyncio.open_connection(LOOPBACK, route.traffic), min(remaining, 1.5))
                except (OSError, asyncio.TimeoutError):
                    route.record_dial_failure()
                    self.select_primary(count=False)
                    continue
                finally:
                    route.connecting -= 1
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
        sampled = None
        probe_job = speed_job = None
        try:
            while True:
                self.apply_controls(settings("entry"))
                now = time.monotonic()
                if now - checked >= self.policy["checkInterval"] and probe_job is None:
                    checked = now
                    probe_job = asyncio.create_task(self.check_all())
                if (sampled is None or now - sampled >= self.policy["speedInterval"]) and speed_job is None:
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


class DatagramFlow(asyncio.DatagramProtocol):
    def __init__(self, front, client, route):
        self.front, self.client, self.route = front, client, route
        self.pending = deque(maxlen=16)
        self.transport = None
        self.last = time.monotonic()

    def connection_made(self, transport):
        self.transport = transport
        if self.front.flows.get(self.client) is not self:
            transport.close()
            return
        while self.pending:
            self.send(self.pending.popleft())

    def send(self, data):
        self.last = time.monotonic()
        if self.transport is None:
            if len(self.pending) < self.pending.maxlen:
                self.pending.append(data)
            else:
                self.front.balancer.udp_rejected += 1
            return
        self.transport.sendto(data)
        self.route.udp_up += len(data)

    def datagram_received(self, data, _address):
        if self.front.flows.get(self.client) is self:
            self.last = time.monotonic()
            self.front.transport.sendto(data, self.client)
            self.route.udp_down += len(data)

    def error_received(self, _error):
        if self.front.flows.get(self.client) is not self:
            return
        self.front.balancer.udp_rejected += 1
        self.route.udp_risk += 1
        if self.route.udp_risk >= 2:
            before = self.route.udp_healthy, self.route.udp_reason
            self.route.udp_healthy = False
            self.route.udp_credit = 0
            self.route.udp_successes = 0
            self.route.udp_reason = "traffic_refused"
            self.route.log_change(before, "udp")
        self.front.drop(self.client, self)


class DatagramIngress(asyncio.DatagramProtocol):
    def __init__(self, balancer):
        self.balancer = balancer
        self.flows = {}
        self.jobs = set()

    def connection_made(self, transport):
        self.transport = transport
        self.cleaner = asyncio.create_task(self.reap())

    def datagram_received(self, data, client):
        flow = self.flows.get(client)
        if flow is not None and not flow.route.udp_healthy:
            self.drop(client, flow)
            flow = None
        if flow is None:
            route = self.balancer.choose_datagram() if len(self.flows) < UDP_LIMIT else None
            if route is None:
                self.balancer.udp_rejected += 1
                return
            flow = self.flows[client] = DatagramFlow(self, client, route)
            route.udp_active += 1
            route.udp_total += 1
            self.balancer.last_udp = route.name
            job = asyncio.create_task(self.open(flow))
            self.jobs.add(job)
            job.add_done_callback(self.jobs.discard)
        flow.send(data)

    async def open(self, flow):
        try:
            await asyncio.get_running_loop().create_datagram_endpoint(
                lambda: flow, remote_addr=(LOOPBACK, flow.route.traffic), family=socket.AF_INET)
        except OSError:
            self.drop(flow.client, flow)
            self.balancer.udp_rejected += 1

    def drop(self, client, flow):
        if self.flows.get(client) is flow:
            del self.flows[client]
            flow.route.udp_active -= 1
            if flow.transport is not None:
                flow.transport.close()

    async def reap(self):
        while True:
            await asyncio.sleep(5)
            now = time.monotonic()
            for client, flow in list(self.flows.items()):
                if now - flow.last >= UDP_IDLE:
                    self.drop(client, flow)

    def connection_lost(self, _error):
        self.cleaner.cancel()
        for job in self.jobs:
            job.cancel()
        for client, flow in list(self.flows.items()):
            self.drop(client, flow)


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
    loop = asyncio.get_running_loop()
    if mode == "probe":
        key = bytes.fromhex(config["key"])
        receiver = Responder(key, config.get("target"))
        async with await asyncio.start_server(receiver.accept, LOOPBACK, config["port"], backlog=LISTEN_BACKLOG) as server:
            udp, _ = await loop.create_datagram_endpoint(lambda: DatagramProbe(key),
                                                        local_addr=(LOOPBACK, config["port"]))
            try:
                ready()
                await server.serve_forever()
            finally:
                udp.close()
        return
    balancer = Balancer(config)
    endpoints = config.get("protocols", ["tcp"])
    server = udp = None
    try:
        if "tcp" in endpoints:
            server = await asyncio.start_server(balancer.accept, config["address"], config["port"],
                                                backlog=LISTEN_BACKLOG, start_serving=False)
        await balancer.check_all()
        await balancer.check_all()
        if "udp" in endpoints:
            udp, _ = await loop.create_datagram_endpoint(lambda: DatagramIngress(balancer),
                                                         local_addr=(config["address"], config["port"]))
        if server:
            await server.start_serving()
        LOG.info("listener=%s:%s protocols=%s routes=%s", config["address"], config["port"], ",".join(endpoints),
                 ",".join(route.name for route in balancer.routes))
        ready()
        await balancer.monitor()
    finally:
        if udp:
            udp.close()
        if server:
            server.close()
            await server.wait_closed()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in MODES:
        raise SystemExit("Expected entry or probe.")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    asyncio.run(serve(sys.argv[1]))
