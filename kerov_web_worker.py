"""Run selected Kerov CLI workflows using structured browser prompts."""
import base64
import builtins
from datetime import datetime
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
import stat
import sys
import tarfile
import time
import zlib

from rich.console import Console
from rich.table import Table

import kerov
from kerov_web import STATE, write_private

output = sys.stdout
original_input = builtins.input
reported_failure = False
original_results = kerov._render_bench_results
original_board = kerov.BenchmarkBoard
initial_action = ""
choices_for_prompt = []


def emit(event_type, **data):
    output.write(json.dumps({"type": event_type, **data}, ensure_ascii=True, default=str) + "\n")
    output.flush()


def plain(text):
    text = re.sub(r"\[(?:/?(?:bold|cyan|yellow|red|dim|green|magenta|white).*?|/)\]", "", str(text))
    return text.strip()


class Journal:
    def write(self, value):
        global reported_failure
        for line in value.splitlines():
            if line.strip():
                if line.strip().startswith("Peer echo ready on "):
                    emit("speed-peer-ready", text=line.strip()[:400])
                error = any(phrase in line for phrase in ("Deployment failed:", "Sync setup failed:", "Invalid sync link:",
                                                         "Invalid test link:", "Benchmark failed:", "Timed out waiting"))
                reported_failure |= error
                emit("error" if error else "log", text=line[:4000])

    def flush(self):
        pass


def question(label, *, default=None, choices=None, kind="text", sensitive=False, aliases=None, minimum=1, maximum=None):
    global choices_for_prompt
    known = {str(key): title for key, title in (aliases or choices_for_prompt)}
    choices_for_prompt = []
    while True:
        emit("prompt", label=plain(label), default="" if sensitive else default,
             has_default=default is not None, choices=[{"id": str(key), "title": known.get(str(key), str(key))}
                                                      for key in (choices or ())], kind=kind, sensitive=sensitive,
             minimum=minimum, maximum=maximum)
        raw = sys.stdin.readline(400_000)
        if not raw:
            raise EOFError
        value = json.loads(raw).strip()
        if not value and default is not None:
            value = str(default)
        if kind == "multi":
            try:
                return kerov.parse_selection(value, choices, minimum, maximum)
            except ValueError as error:
                emit("log", text=str(error))
                continue
        if choices and value not in tuple(str(option) for option in choices):
            emit("log", text="Select one of the listed options.")
            continue
        if kind == "number":
            try:
                return int(value)
            except ValueError:
                emit("log", text="Enter a whole number.")
                continue
        return value


class Prompt:
    @classmethod
    def ask(cls, label, *, choices=None, default=None, password=False, **_):
        global initial_action
        if initial_action and plain(label) == "kerov > Select":
            value, initial_action = initial_action, ""
            return value
        if plain(label) == "Profile" and choices == ["1", "2", "3", "4", "5", "6"]:
            aliases = list(zip(choices, ("Quick Mode", "Full Mode", "Reverse Only", "Direct Only", "Custom Cores", "C-Tunnel Native")))
        else:
            aliases = None
        if plain(label) == "Iran Server Public IP":
            while True:
                value = question(label, default=default, choices=choices)
                if kerov._valid_ip(value):
                    return value
                emit("log", text="Enter a valid IP address.")
        sensitive = password or label.startswith(("Telegram Bot Token", "BrokenNode Passkey"))
        return question(label, default=default, choices=choices, kind="text", sensitive=sensitive, aliases=aliases)


class IntPrompt:
    @classmethod
    def ask(cls, label, *, default=None, **_):
        options = re.search(r"\[1-(\d+)\]", label)
        choices = list(map(str, range(1, int(options[1]) + 1))) if options else None
        while True:
            number = question(label, default=default, choices=choices, kind="number")
            if label == "Benchmark Control Port (TCP)" and (not 1 <= number <= 65535 or number == 7777):
                emit("log", text="Use a TCP port between 1 and 65535 other than 7777.")
                continue
            return number


class Confirm:
    @classmethod
    def ask(cls, label, *, default=False, **_):
        return question(label, default="yes" if default else "no", choices=("yes", "no"),
                        kind="confirm") == "yes"


def menu_options(title, options):
    global choices_for_prompt
    choices_for_prompt = [(number, title) for number, title, _ in options]
    emit("options", title=title, options=[{"id": number, "title": name, "description": detail}
                                         for number, name, detail in options])


def select_transport(label, options, default):
    return question(label, default=default, choices=options)


def choose_many(label, options, *, defaults=(), minimum=1, maximum=None):
    numbered = [(str(i), key, title, detail) for i, (key, title, detail) in enumerate(options, 1)]
    menu_options(label, [(number, title, detail) for number, _, title, detail in numbered])
    picked = question(label, default=",".join(number for number, key, _, _ in numbered if key in defaults),
                      choices=[number for number, _, _, _ in numbered], kind="multi", minimum=minimum,
                      maximum=maximum or len(numbered))
    keys = {number:key for number, key, _, _ in numbered}
    return [keys[number] for number in picked]


def show_link(title, link, hint):
    emit("link", title=title, value=link, hint=hint)


def read_link(prompt):
    link = question(prompt, default="", kind="link", sensitive=True)
    return "" if link == "0" else link


def safe_link(link, expected):
    encoded = link.strip()
    prefix = expected + "://"
    if not encoded.startswith(prefix) or not re.fullmatch(r"[A-Za-z0-9_-]{1,65000}", encoded[len(prefix):]):
        raise ValueError(f"Expected a {prefix} link.")
    raw = base64.urlsafe_b64decode(encoded[len(prefix):] + "=" * (-len(encoded[len(prefix):]) % 4))
    decoder = zlib.decompressobj()
    value = decoder.decompress(raw, 180_000)
    if not decoder.eof or decoder.unused_data:
        raise ValueError("Invalid or oversized sync payload.")
    cfg = json.loads(value)
    if not isinstance(cfg, dict):
        raise ValueError("Invalid sync payload.")
    if expected == "kerov":
        validate_tunnel(cfg)
    elif cfg.get("kind") != "managed":
        if not kerov._valid_ip(cfg.get("iran_ip", "")) or type(cfg.get("ctrl_port")) is not int or not 1 <= cfg["ctrl_port"] <= 65535:
            raise ValueError("Invalid benchmark coordinator.")
        if not re.fullmatch(r"[a-fA-F0-9]{32,128}", str(cfg.get("secret", ""))):
            raise ValueError("Invalid benchmark secret.")
        if cfg.get("spoof"):
            for field in ("w1", "w2"):
                kerov._added_ipv4(cfg["spoof"][field])
    return cfg


original_validate = kerov._validate_cfg


def validate_tunnel(cfg):
    def validate_values(value):
        if isinstance(value, dict):
            for key, field in value.items():
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", key):
                    raise ValueError("Invalid configuration field.")
                validate_values(field)
        elif isinstance(value, list):
            for field in value:
                validate_values(field)
        elif isinstance(value, str) and (len(value) > 1024 or any(ord(char) < 32 for char in value)):
            raise ValueError("Invalid configuration text.")
    validate_values(cfg)
    cfg = original_validate(cfg)
    if not re.fullmatch(r"[A-Za-z0-9+_/-]{1,40}", str(cfg.get("transport", ""))):
        raise ValueError("Invalid transport.")
    if cfg.get("engine") in ("gretap-ipsec", "kerov-udp"):
        for key in ("psk", "key", "iran_priv", "iran_pub", "foreign_priv", "foreign_pub"):
            if cfg.get(key) and not kerov.SAFE_SECRET_RE.fullmatch(str(cfg[key])):
                raise ValueError(f"Invalid {key}.")
    for key in ("spoof_w1", "spoof_w2"):
        if cfg.get(key) and not kerov._valid_ip(cfg[key]):
            raise ValueError(f"Invalid {key}.")
    for key in ("carrier_port", "ct_port"):
        if key in cfg:
            cfg[key] = int(cfg[key])
            if not (0 if key == "ct_port" else 1) <= cfg[key] <= 65535:
                raise ValueError(f"Invalid {key}.")
    if cfg.get("engine") == "paqet" and cfg.get("kcp_mode", "normal") not in ("normal", "fast", "fast2", "fast3", "manual"):
        raise ValueError("Invalid KCP mode.")
    for mapping in cfg.get("ports", []):
        if mapping["bind"] == 7777:
            raise ValueError("Port 7777 is reserved for the Kerov panel.")
    if any(cfg.get(key) == 7777 for key in ("tunnel_port", "carrier_port", "ct_port")):
        raise ValueError("Port 7777 is reserved for the Kerov panel.")
    return cfg


class Board(original_board):
    def speed(self, phase, mbps, progress, warming=False):
        emit("speed", phase=phase, mbps=mbps, progress=progress, warming=warming)

    def __enter__(self):
        emit("board", title=self.title, cases=self.cases)
        return self

    def __exit__(self, *exc):
        pass

    def mark(self, index, status, **data):
        self.rows[index].update(status=status, **data)
        if status in ("OK", "UNSTABLE", "NO ECHO", "START FAIL", "SKIPPED", "TCP ONLY"):
            self.completed = index + 1
        emit("progress", index=index, status=status, completed=self.completed, data=self.rows[index])


def render_results(rows, title="BENCHMARK RESULTS"):
    emit("results", title=title, rows=rows)
    original_results(rows, title=title)


def backup():
    # Backups contain authentication material. Keep downloads behind the authenticated API.
    directory = STATE / "backups"
    directory.mkdir(mode=0o700, exist_ok=True)
    key_path = STATE / "backup-key"
    if not key_path.exists():
        write_private(key_path, secrets.token_hex(32))
    name = datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{time.time_ns() % 1000000:06d}.tar.gz"
    path = directory / name
    with tarfile.open(path, "w:gz") as archive:
        for child in kerov.KEROV_ETC.iterdir():
            if child != STATE and not child.name.startswith("."):
                archive.add(child, arcname=f"etc/kerov/{child.name}")
        for unit in kerov.SYSTEMD_DIR.glob("kerov-*.service"):
            if unit.name != "kerov-web.service" and unit.is_file() and not unit.is_symlink():
                archive.add(unit, arcname=f"etc/systemd/system/{unit.name}")
        for tunnel in kerov.list_tunnels():
            if tunnel["engine"] == "kerov-udp":
                config = Path(tunnel["config"])
                if config.is_file() and re.fullmatch(r"kwg[A-Za-z0-9_-]{1,8}\.conf", config.name):
                    archive.add(config, arcname=f"etc/wireguard/{config.name}")
            if tunnel["engine"] == "gretap-ipsec":
                for suffix in ("conf", "secrets"):
                    config = Path("/etc/ipsec.d/kerov") / f'{tunnel["name"]}.{suffix}'
                    if config.is_file():
                        archive.add(config, arcname=f"etc/ipsec.d/kerov/{config.name}")
    path.chmod(0o600)
    write_private(path.with_suffix(".sig"), hmac.digest(bytes.fromhex(key_path.read_text()), path.read_bytes(), "sha256").hex())
    emit("download", filename=name)


def backup_files():
    return sorted((path.name for path in (STATE / "backups").glob("*.tar.gz")
                   if re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{6}\.tar\.gz", path.name)), reverse=True)


def restore():
    backups = backup_files()
    if not backups:
        emit("log", text="No panel backups on this server.")
        return
    backup_name = question("Backup archive", choices=backups, default=backups[0])
    if not Confirm.ask("Restore this backup and reapply its services?", default=False):
        return
    path = STATE / "backups" / backup_name
    digest = hmac.digest(bytes.fromhex((STATE / "backup-key").read_text()), path.read_bytes(), "sha256").hex()
    if not hmac.compare_digest(digest, path.with_suffix(".sig").read_text()):
        raise ValueError("Backup signature mismatch.")
    with tarfile.open(path, "r:gz") as archive:
        files = []
        for member in archive.getmembers():
            relative = Path(member.name)
            if relative.is_absolute() or ".." in relative.parts or not re.fullmatch(
                r"etc/(?:kerov/(?!web(?:/|$))[A-Za-z0-9_./-]+|systemd/system/kerov-(?!web\.service)[A-Za-z0-9_@.-]+\.service|wireguard/kwg[A-Za-z0-9_-]{1,8}\.conf|ipsec\.d/kerov/[A-Za-z0-9_-]+\.(?:conf|secrets))",
                member.name):
                raise ValueError("Unexpected path in the backup.")
            destination = Path("/") / relative
            if destination.resolve() != destination or not (member.isdir() or member.isfile()):
                raise ValueError("Unexpected file type in the backup.")
            if member.isfile():
                files.append((member, destination))
        for member, destination in files:
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with archive.extractfile(member) as source:
                write_private(destination, source.read().decode("utf-8"))
            destination.chmod(0o700 if stat.S_IMODE(member.mode) & 0o100 else 0o600)
    kerov.run_cmd(["systemctl", "daemon-reload"], check=True)
    for tunnel in kerov.list_tunnels():
        if tunnel["engine"] == "ctunnel":
            cfg = json.loads(Path(tunnel["config"]).read_text())
            kerov.deploy_ctunnel(cfg, tunnel["role"], tunnel.get("sync_link", ""), update=True)
        else:
            kerov.run_cmd(["systemctl", "enable", "--now", tunnel["service"]], check=True)
    emit("log", text="Backup restored and services started.")


def checked_mtu():
    def safe_ping_target(*args, **options):
        target = Prompt.ask(*args, **options)
        if target and not kerov._valid_ip(target):
            raise ValueError("Enter an IPv4 or IPv6 address.")
        return target
    previous = kerov.Prompt
    class MTUPrompt:
        ask = staticmethod(safe_ping_target)
    kerov.Prompt = MTUPrompt
    try:
        kerov._smart_mtu_finder()
    finally:
        kerov.Prompt = previous


def speed_peer():
    link = read_link("Paste the speed-test peer link:")
    if not link:
        return
    cfg = safe_link(link, "kerov-test")
    if cfg.get("kind") != "managed":
        raise ValueError("Use the link generated by Speed Test for a managed tunnel.")
    kerov._serve_managed_benchmark(cfg)


def main(flow, measurement=None, tunnel=None):
    global initial_action
    if flow in ("coordinator", "peer"):
        initial_action = {"coordinator": "1", "peer": "2"}[flow]
    if flow == "tune" and not Confirm.ask("Apply BBR, TCP Fast Open and Kerov firewall tuning?", default=False):
        return
    class WorkflowConsole(Console):
        def benchmark_choices(self, tunnels):
            global choices_for_prompt
            choices_for_prompt = [(str(i), row["name"] + " · " + row["engine"] + " / " + row["transport"])
                                  for i, row in enumerate(tunnels, 1)]

        def print(self, *objects, **kwargs):
            global choices_for_prompt
            for obj in objects:
                if isinstance(obj, Table) and len(obj.columns) > 1 and str(obj.columns[0].header) == "#":
                    columns = [list(column.cells) for column in obj.columns[:2]]
                    numbered = [(str(left), str(right)) for left, right in zip(*columns) if str(left).isdigit()]
                    if numbered and str(obj.columns[1].header) == "Transport":
                        choices_for_prompt = numbered
            return super().print(*objects, **kwargs)
    kerov.console = WorkflowConsole(file=Journal(), width=108, force_terminal=False, color_system=None)
    kerov.Prompt, kerov.IntPrompt, kerov.Confirm = Prompt, IntPrompt, Confirm
    kerov.render_header = lambda **_: None
    kerov.flush_stdin = lambda: None
    kerov.pause = lambda: None
    kerov._print_cli_options = menu_options
    kerov._select_transport = select_transport
    kerov.choose_many = choose_many
    kerov.print_copyable_link = show_link
    kerov.read_sync_link = read_link
    kerov.decode_link = safe_link
    kerov._validate_cfg = validate_tunnel
    if flow in ("create", "coordinator"):
        def checked_deployment(deploy):
            def run(cfg, *args, **kwargs):
                validate_tunnel(cfg)
                return deploy(cfg, *args, **kwargs)
            return run
        for engine in ("brokennode", "dagger", "backhaul", "paqet", "gretap", "kerov_udp", "added_engine", "ctunnel"):
            function = "deploy_gretap_ipsec" if engine == "gretap" else "deploy_" + engine
            setattr(kerov, function, checked_deployment(getattr(kerov, function)))
    kerov.BenchmarkBoard = Board
    kerov._render_bench_results = render_results
    if flow in ("create", "coordinator"):
        original_protect = kerov._protect_instance_name
        def protect(name):
            original_protect(name)
            if (kerov.META_DIR / f"{name}.json").exists():
                raise ValueError("Choose a new tunnel instance name.")
        kerov._protect_instance_name = protect
    def workflow_input(label=""):
        # The panel already offers Deploy from the comparison cards.
        if flow == "coordinator" and "Deploy Winner" in label:
            return ""
        return question(label, default="", choices=("d", "")).lower()

    builtins.input = workflow_input
    from kerov_balance_auto import choose_group, join_group

    actions = {
        "balance-auto": choose_group,
        "balance-join": join_group,
        "create": kerov.create_tunnel_menu,
        "coordinator": kerov.benchmark_menu,
        "peer": kerov.benchmark_menu,
        "managed": lambda: kerov._benchmark_managed_tunnel(measurement, tunnel_name=tunnel),
        "speed-peer": speed_peer,
        "watchdog": kerov.watchdog_menu,
        "mtu": checked_mtu,
        "tune": kerov._firewall_kernel_opt,
        "backup": backup,
        "restore": restore,
    }
    actions[flow]()
    if reported_failure:
        sys.exit(1)


if __name__ == "__main__":
    try:
        settings = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
        main(sys.argv[1], kerov.speed_measurement(settings) if settings is not None else None,
             sys.argv[3] if len(sys.argv) > 3 else None)
    except (EOFError, KeyboardInterrupt):
        emit("log", text="Workflow cancelled.")
        sys.exit(130)
    except Exception as error:
        emit("error", text=str(error))
        sys.exit(1)
    finally:
        builtins.input = original_input
