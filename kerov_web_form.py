"""Single-page tunnel provisioning using the CLI's configuration builders."""
import contextlib
import ipaddress
import json
import os
import re
import sys
import subprocess
import time
from types import SimpleNamespace

import kerov
from kerov_web_worker import emit, safe_link, validate_tunnel
from kerov_rakhsh import RAW_CARRIERS

ENGINES = {
    "reverse": ("brokennode", "dagger", "backhaul", "ctunnel", "rakhsh", "overal"),
    "direct": ("paqet", "gretap-ipsec", "kerov-udp", "icmp", "ctunnel", "rakhsh"),
}
LABELS = {
    "brokennode": "BrokenNode", "dagger": "DaggerConnect", "backhaul": "Backhaul Premium",
    "ctunnel": "C-Tunnel", "paqet": "paqet-plus", "gretap-ipsec": "GRETAP / IPsec",
    "kerov-udp": "Kerov-UDP", "icmp": "ICMP Tunnel", "rakhsh": "Rakhsh", "overal": "Overal-Tun",
}
FIXED = {
    "paqet": ("kcp",), "gretap-ipsec": ("gretap-l2/ikev2",), "kerov-udp": ("faketcp+wireguard",), "icmp": ("icmp",),
}


def catalog():
    return {direction: [
        {"id": engine, "title": LABELS[engine],
         "transports": [{"id": key, "description": description} for key, description in transports(engine, direction)]}
        for engine in choices
    ] for direction, choices in ENGINES.items()}


def transports(engine, direction):
    tables = {"brokennode": kerov.BROKENNODE_TRANSPORTS, "dagger": kerov.DAGGER_TRANSPORTS,
              "backhaul": kerov.BACKHAUL_TRANSPORTS, "rakhsh": kerov.RAKHSH_TRANSPORTS,
              "overal": kerov.OVERAL_TRANSPORTS}
    if engine in tables:
        return tables[engine]
    if engine == "ctunnel":
        keys = kerov._ctunnel_options(direction)
    else:
        keys = FIXED[engine]
    return [(key, "") for key in keys]


class Fields:
    def __init__(self, data, inspect_only):
        self.fields = []
        self.values = data.get("values", {})
        if not isinstance(self.values, dict) or len(self.values) > 100:
            raise ValueError("Invalid tunnel settings.")
        self.mappings = data.get("ports", [])
        self.ports = None
        self.labels = {}
        self.inspect_only = inspect_only

    def ask(self, label, *, default=None, choices=None, password=False, kind="text", **_):
        key = label.strip()
        if choices:
            kind = "select" if kind == "text" else kind
        self.fields.append({
            "id": key, "label": key, "type": kind, "value": "" if password else default,
            "required": default is None,
            "options": [{"id": choice, "title": self.labels.get(str(choice), str(choice))}
                        for choice in (choices or ())],
            "secret": password,
        })
        value = self.values.get(key, default)
        if (value is None or value == "") and default is not None and (password or kind == "number"):
            value = default
        if value is None and self.inspect_only:
            return ""
        if not self.inspect_only and default is None and value in ("", None):
            raise ValueError(f"Enter {key}.")
        if choices and value not in choices:
            return default if self.inspect_only else self.invalid(key)
        if kind == "switch":
            if type(value) is not bool:
                return default if self.inspect_only else self.invalid(key)
            return value
        if kind == "number":
            try:
                value = whole_number(value)
            except (ValueError, TypeError, OverflowError):
                return default if self.inspect_only else self.invalid(key)
            if abs(value) > 1_000_000_000:
                return default if self.inspect_only else self.invalid(key)
            return value
        if not isinstance(value, str) or len(value) > 1024 or any(ord(char) < 32 for char in value):
            return (default or "") if self.inspect_only else self.invalid(key)
        return value

    @staticmethod
    def invalid(label):
        raise ValueError(f"Invalid value for {label}.")

    def number(self, label, **kwargs):
        return self.ask(label, kind="number", **kwargs)

    def switch(self, label, **kwargs):
        return self.ask(label, kind="switch", **kwargs)

    def menu(self, _title, options):
        self.labels = {str(number): name for number, name, *_ in options}

    def mappings_for(self, *, default_443=True, protocols=("tcp", "udp", "both"), limit=None):
        default_protocol = protocols[-1] if "both" not in protocols else "both"
        self.ports = {"default443": default_443, "protocols": protocols,
                      "defaultProtocol": default_protocol, "limit":limit}
        if self.inspect_only:
            return []
        maximum = limit or 50
        if not isinstance(self.mappings, list) or len(self.mappings) > maximum:
            raise ValueError(f"At most {maximum} port mappings are allowed.")
        result = []
        for entry in self.mappings:
            if not isinstance(entry, dict) or entry.get("proto") not in protocols:
                raise ValueError("Select an available forwarding protocol.")
            result.append(dict(bind=whole_number(entry["bind"]), target=whole_number(entry["target"]), proto=entry["proto"]))
        if not result and default_443:
            result.append(dict(bind=443, target=443, proto=default_protocol))
        return result


def whole_number(value):
    if type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,10}", value):
        return int(value)
    raise ValueError("Enter a whole number.")


def selected(data):
    direction, engine, transport = [data.get(key) for key in ("direction", "engine", "transport")]
    if any(not isinstance(value, str) for value in (direction, engine, transport)):
        raise ValueError("Select a direction, engine and transport.")
    if engine not in ENGINES.get(direction, ()) or transport not in dict(transports(engine, direction)):
        raise ValueError("Select a supported engine and transport for this direction.")
    return direction, engine, transport


def addresses(data, direction, engine, transport, inspect_only):
    require_foreign = direction == "direct" or engine == "ctunnel" or engine == "rakhsh" and transport in RAW_CARRIERS
    version = 6 if (engine, transport) in (("ctunnel","ip6gre"), ("rakhsh","shabdiz-gre6")) else (
        4 if engine in ("ctunnel", "rakhsh", "overal") else None)
    defaults = ("2001:db8::1", "2001:db8::2") if version == 6 else ("192.0.2.1", "192.0.2.2")
    result = []
    for index, key in enumerate(("iranIp", "foreignIp")):
        value = data.get(key, "")
        if not value and index == 1 and not require_foreign:
            result.append("")
            continue
        try:
            addr = ipaddress.ip_address(value)
            if addr.is_unspecified or addr.is_loopback or addr.is_multicast or (version and addr.version != version) or not isinstance(value, str):
                raise ValueError
            result.append(str(addr))
        except ValueError:
            if not inspect_only:
                raise ValueError("Enter valid server IP addresses for this transport.") from None
            result.append(defaults[index])
    return result, require_foreign, version


@contextlib.contextmanager
def wizard_fields(fields):
    replacements = {
        "Prompt": SimpleNamespace(ask=fields.ask), "IntPrompt": SimpleNamespace(ask=fields.number),
        "Confirm": SimpleNamespace(ask=fields.switch), "ask_port_mappings": fields.mappings_for,
        "_print_cli_options": fields.menu,
    }
    original = {key: getattr(kerov, key) for key in replacements}
    try:
        for key, value in replacements.items():
            setattr(kerov, key, value)
        yield
    finally:
        for key, value in original.items():
            setattr(kerov, key, value)


def build(data, inspect_only):
    direction, engine, transport = selected(data)
    name = data.get("name", "")
    if not isinstance(name, str) or not kerov.SAFE_NAME_RE.fullmatch(name):
        if not inspect_only:
            raise ValueError("Use 1–32 letters, digits, dashes or underscores for the tunnel name.")
        name = "tunnel"
    (iran, foreign), needs_foreign, version = addresses(data, direction, engine, transport, inspect_only)
    fields = Fields(data, inspect_only)
    with wizard_fields(fields):
        if engine in ("brokennode", "dagger", "backhaul"):
            cfg = getattr(kerov, f"wizard_{engine}")(name, iran, transport=transport)
        elif engine in kerov.ADDED_ENGINES:
            cfg = kerov.wizard_icmp(name, iran, foreign)
        elif engine == "overal":
            cfg = kerov.wizard_overal(name, iran, transport=transport, foreign_ip=foreign)
        elif engine == "rakhsh":
            cfg = kerov.wizard_rakhsh(name, iran, foreign, direction, transport=transport, inspect_only=inspect_only)
        elif engine == "ctunnel":
            cfg = kerov.wizard_ctunnel(name, iran, foreign, direction, transport=transport)
        elif engine == "gretap-ipsec":
            cfg = kerov.wizard_gretap(name, iran, foreign)
        else:
            wizard = kerov.wizard_paqet if engine == "paqet" else kerov.wizard_kerov_udp
            cfg = wizard(name, iran, foreign, inspect_only=inspect_only)
    if inspect_only:
        return {"fields": fields.fields, "ports": fields.ports, "requiresForeign": needs_foreign, "ipVersion": version}
    return cfg


def deploy(data):
    role = data.get("role")
    if role == "iran":
        cfg = build(data, False)
    elif role == "foreign":
        cfg = safe_link(data.get("link", ""), "kerov")
    else:
        raise ValueError("Select a server role.")
    ssh_target = cfg.pop("_overal_ssh_target", None) if role == "iran" else None
    ssh_bundle = cfg.pop("_overal_ssh_bundle", "") if role == "iran" else ""
    cfg = validate_tunnel(cfg)
    if cfg.get("balance_local"):
        raise ValueError("Use Load Balancing to pair automatic group routes.")
    name = cfg["name"]
    engine = cfg.get("engine")
    direction = cfg.get("direction")
    allowed = ENGINES.get(direction, ()) if isinstance(direction, str) else ()
    if not isinstance(engine, str) or (engine not in allowed and (engine, direction) != ("brokennode", "direct")):
        raise ValueError("Unsupported engine or direction.")
    if role == "foreign" and not cfg.get("foreign_ip") and engine not in kerov.ADDED_ENGINES:
        cfg["foreign_ip"] = kerov.get_public_ip()
    if role == "iran" and data.get("balanceMember") is True:
        kerov.prepare_balancing_member(cfg)
    elif role == "iran" and engine in ("brokennode", "dagger", "backhaul", "ctunnel", "paqet", "rakhsh", "overal"):
        for kind, old, new in kerov.allocate_local_tunnel_ports(cfg, remap=data.get("remapPorts") is True):
            kerov.console.print(f"{kind} port {old} → {new}. The sync link uses the assigned port.")
    link = kerov.encode_link("kerov", cfg)
    if (kerov.META_DIR / f"{name}.json").exists():
        raise ValueError("Choose a tunnel name that is unused on this server.")
    functions = {"brokennode": kerov.deploy_brokennode, "dagger": kerov.deploy_dagger, "backhaul": kerov.deploy_backhaul,
                 "paqet": kerov.deploy_paqet, "gretap-ipsec": kerov.deploy_gretap_ipsec,
                 "kerov-udp": kerov.deploy_kerov_udp, "ctunnel": kerov.deploy_ctunnel}
    if engine == "rakhsh":
        from kerov_rakhsh import deploy as deploy_rakhsh
        service = deploy_rakhsh(cfg, role, link)
    elif engine == "overal":
        from kerov_overal import deploy as deploy_overal
        service = deploy_overal(cfg, role, link)
        if ssh_target:
            from kerov_overal import pair_ssh
            try:
                emit("log", text=pair_ssh(cfg, ssh_target, ssh_bundle))
            except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
                emit("log", text=f"Foreign setup failed. Use the sync link to pair manually. {kerov.operation_error(error)}")
    elif engine == "dagger":
        service = kerov.deploy_dagger(cfg, role, link, checked=True)
    else:
        service = functions.get(engine, kerov.deploy_added_engine)(cfg, role, link)
    deadline = time.monotonic() + 4
    while True:
        status = kerov.run_cmd(["systemctl", "is-active", service]).stdout.strip()
        if status == "active" or time.monotonic() >= deadline:
            break
        time.sleep(.25)
    emit("deployed", name=name, status=status)
    if role == "iran":
        emit("link", title="AUTO-SYNC LINK READY", value=link, hint="")
    if status == "activating" and engine == "gretap-ipsec":
        emit("log", text="IPsec is starting. Pair the peer and confirm Active on both servers.")
        return
    if status != "active":
        raise RuntimeError(f"{service} is {status or 'inactive'}. Inspect the service logs in Tunnel Management.")


def run(mode, data):
    from kerov_web_worker import Journal
    from rich.console import Console
    if mode == "provision":
        kerov.console = Console(file=Journal(), width=108, force_terminal=False, color_system=None)
        deploy(data)
    else:
        with open(os.devnull, "w") as sink:
            kerov.console = Console(file=sink)
            schema = build(data, True)
        print(json.dumps(schema, ensure_ascii=False))


if __name__ == "__main__":
    mode = sys.argv[1]
    try:
        run(mode, json.loads(sys.stdin.readline(400000)))
    except (KeyboardInterrupt, EOFError):
        sys.exit(130)
    except Exception as error:
        if mode == "provision":
            emit("error", text=kerov.operation_error(error))
        else:
            print(json.dumps({"error": str(error)}))
        sys.exit(1)
