#!/usr/bin/env python3
"""
Kerov Tunnel v6.3.0 — Multi-Core Tunnel Manager & Smart Benchmark CLI
Engines:
  [Reverse] BrokenNode (12 transports incl. ip-spoofing)
            DaggerConnect v4.3.1 (13 transports)
            Backhaul Premium (10 transports incl. anytls & tun/ipx)
  [Direct]  paqet-plus (Raw TCP+KCP)
            GRE-over-IPsec L2 (StrongSwan IKEv2 + GRETAP)
            Kerov-UDP (udp2raw FakeTCP + WireGuard)
"""

import base64
import fcntl
from functools import wraps
import errno
import hashlib
import hmac
import ipaddress
from collections import deque, namedtuple
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from datetime import datetime
import json
import math
import tarfile
import urllib.request
import urllib.parse
import os
import platform
import re
import secrets
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import termios
import threading
import time
import zlib
from pathlib import Path

import psutil
import kerov_ui as ui
from kerov_health import echo_stats, combine_runs, device_name, bench_rank, WatchState, link_rates, udp_sample, udp_note
import yaml
from kerov_overal import CASES as OVERAL_CASES, TRANSPORTS as OVERAL_TRANSPORTS
from kerov_rakhsh import CASES as RAKHSH_BENCH_CASES, TRANSPORTS as RAKHSH_TRANSPORTS
from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.prompt import Confirm as RichConfirm, IntPrompt as RichIntPrompt, Prompt as RichPrompt
from rich.table import Table
from rich.text import Text

console = Console()

KEROV_ETC = Path("/etc/kerov")
META_DIR = KEROV_ETC / "meta"
TLS_DIR = KEROV_ETC / "tls"
SYSTEMD_DIR = Path("/etc/systemd/system")
BENCH_RUNTIME_DIR = Path("/run/systemd/system")
WATCHDOG_CFG = KEROV_ETC / "watchdog.json"
BENCH_HISTORY = KEROV_ETC / "bench_history.json"
SPARK_CHARS = "▁▂▃▄▅▆▇█"

BINS = {
    "brokennode": "/usr/local/bin/brokennode",
    "dagger": "/usr/local/bin/DaggerLauncher",
    "backhaul": "/usr/local/bin/backhaul_premium",
    "paqet": "/opt/paqet-plus/paqet-plus",
    "udp2raw": "/usr/local/bin/udp2raw",
    "wg": shutil.which("wg") or "/usr/bin/wg",
    "ipsec": shutil.which("ipsec") or "/usr/sbin/ipsec",
    "icmp": "/usr/local/lib/kerov/cores/ICMPTunnel",
    "ctunnel": "/usr/local/bin/ctunnel",
    "ctunnel-engine": "/usr/local/bin/ctunnel-engine",
    "rakhsh": "/usr/local/lib/kerov/cores/rakhsh",
    "overal": "/usr/local/lib/kerov/cores/overal-frps",
    "overal-client": "/usr/local/lib/kerov/cores/overal-frpc",
}

BANNER = r"""
  ╦╔═╔═╗╦═╗╔═╗╦  ╦  ╔╦╗╦ ╦╔╗╔╔╗╔╔═╗╦
  ╠╩╗║╣ ╠╦╝║ ║╚╗╔╝   ║ ║ ║║║║║║║║╣ ║
  ╩ ╩╚═╝╩╚═╚═╝ ╚╝    ╩ ╚═╝╝╚╝╝╚╝╚═╝╩═╝
"""


# ==============================================================================
#  SYSTEM & NETWORK HELPERS
# ==============================================================================

def flush_stdin():
    try:
        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except Exception:
        pass


def core_executable(engine):
    """Use known legacy installation paths without searching the user's PATH."""
    paths = [BINS[engine]]
    if engine == "backhaul":
        paths += ["/root/backhaul-core/backhaul_premium", "/usr/local/bin/backhaul-premium"]
    elif engine == "brokennode":
        platform_suffix = {"x86_64":"amd64", "amd64":"amd64"}
        suffix = platform_suffix.get(platform.machine().lower())
        if suffix:
            paths.append(f"/usr/local/bin/brokennode-linux-{suffix}")
        paths.append("/usr/local/bin/BrokenNode")
    for path in paths:
        try:
            if Path(path).is_file() and os.access(path, os.X_OK):
                return path
        except PermissionError:
            # An inaccessible legacy directory must not block other candidates.
            continue
    return paths[0]



def _valid_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
SAFE_SECRET_RE = re.compile(r"^[A-Za-z0-9+/=_-]{1,128}$")
SAFE_HOST_RE = re.compile(r"^[A-Za-z0-9.-]{1,253}$")
RETIRED_PRIVATE_IP_ENGINE = "manual-ip"
ADDED_ENGINES = ("icmp",)
REMOVED_ENGINES = frozenset({"leech", "qs"})
DAGGER_TUN_PROFILES = ("tcp", "udp", "icmp", "gre", "ipip", "bip")
PRIVATE_V4_NETWORKS = tuple(
    ipaddress.IPv4Network(network)
    for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


def _safe_host(value: str, fallback: str) -> str:
    value = (value or "").strip()
    return value if SAFE_HOST_RE.match(value) else fallback


def _validate_cfg(cfg: dict):
    name = cfg.get("name")
    if not isinstance(name, str) or not SAFE_NAME_RE.fullmatch(name):
        raise ValueError("invalid tunnel name")
    for k in ("iran_ip", "foreign_ip", "iran_tun_ip", "foreign_tun_ip", "iran_wg_ip", "foreign_wg_ip"):
        if cfg.get(k) and not _valid_ip(str(cfg[k])):
            raise ValueError(f"invalid {k}")
    for k in ("tunnel_port", "wg_port", "mtu", "conn"):
        if k in cfg:
            v = int(cfg[k])
            if not (1 <= v <= 65535):
                raise ValueError(f"invalid {k}")
            cfg[k] = v
    for k in ("psk", "token", "key", "iran_priv", "iran_pub", "foreign_priv", "foreign_pub"):
        if cfg.get(k) and not SAFE_SECRET_RE.match(str(cfg[k])):
            raise ValueError(f"invalid characters in {k}")
    for m in cfg.get("ports", []) or []:
        for k in ("bind", "target"):
            v = int(m[k])
            if not (1 <= v <= 65535):
                raise ValueError("invalid port mapping")
            m[k] = v
        if m.get("proto") not in ("tcp", "udp", "both"):
            raise ValueError("invalid port protocol")
    return cfg


def run_cmd(cmd, check=False, capture=True, timeout=None):
    return subprocess.run(
        cmd,
        shell=isinstance(cmd, str),
        timeout=timeout,
        check=check,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        text=True,
    )


def detect_net_info():
    iface = run_cmd("ip route | awk '/^default/ {print $5; exit}'").stdout.strip() or "eth0"
    gw = run_cmd("ip route | awk '/^default/ {print $3; exit}'").stdout.strip()
    local_ip = run_cmd(
        f"ip -4 -o addr show {iface} | awk '{{split($4,a,\"/\"); print a[1]; exit}}'"
    ).stdout.strip()
    if not local_ip:
        local_ip = run_cmd(
            "ip -4 route get 1.1.1.1 2>/dev/null | awk '{for(i=1;i<=NF;i++) if($i==\"src\") print $(i+1)}' | head -1"
        ).stdout.strip()
    gw_mac = ""
    if gw:
        gw_mac = run_cmd(f"ip neigh show {gw} | awk '/{iface}/ {{print $5; exit}}'").stdout.strip()
        if not gw_mac:
            run_cmd(["ping", "-c", "1", "-W", "1", gw])
            gw_mac = run_cmd(f"ip neigh show {gw} | awk '/{iface}/ {{print $5; exit}}'").stdout.strip()
    return {
        "iface": iface,
        "ip": local_ip or "0.0.0.0",
        "gw": gw,
        "mac": gw_mac or "00:00:00:00:00:00",
    }


def get_public_ip():
    return detect_net_info()["ip"]


def get_os_name():
    try:
        with open("/etc/os-release", encoding="utf-8") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.platform()


def encode_link(prefix: str, payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    comp = zlib.compress(raw, level=9)
    b64 = base64.urlsafe_b64encode(comp).decode("ascii").rstrip("=")
    return f"{prefix}://{b64}"


def decode_link(link: str, expected_prefix: str) -> dict:
    if not isinstance(link, str):
        raise ValueError("Invalid sync link.")
    cleaned = re.sub(r"[\s│║┌┐└┘─═╭╮╰╯]+", "", link)
    idx = cleaned.find(f"{expected_prefix}://")
    if idx == -1:
        raise ValueError(f"Link must start with {expected_prefix}://")
    b64 = cleaned[idx + len(expected_prefix) + 3:]
    pad = "=" * (-len(b64) % 4)
    if len(b64) > 262144:
        raise ValueError("Sync link exceeds the size limit.")
    try:
        decoder = zlib.decompressobj()
        data = decoder.decompress(base64.b64decode(b64 + pad, altchars=b"-_", validate=True), 1048577)
        if not decoder.eof or decoder.unused_data or len(data) > 1048576:
            raise ValueError("Invalid or oversized sync link.")
        payload = json.loads(data.decode("utf-8"))
    except (ValueError, zlib.error, RecursionError) as error:
        raise ValueError("Invalid or oversized sync link.") from error
    if not isinstance(payload, dict):
        raise ValueError("Invalid sync link: expected an object.")
    return payload


def print_copyable_link(title: str, link: str, hint: str):
    console.print()
    console.print(_cli_rule(_section_title(title), style=DIVIDER, align="left"))
    console.print(f"[bold yellow]{hint}[/]")
    console.print()
    if link.startswith("kerov://") and sys.stdin.isatty():
        from kerov_health import sync_envelope
        console.print(Text("This link contains tunnel secrets. Share it privately.", style=WARN_C))
        if Confirm.ask("Protect this copy with a passphrase?", default=True):
            while True:
                password = Prompt.ask("Passphrase (12–256 characters, blank to skip display)", password=True)
                if not password:
                    return
                try:
                    link = sync_envelope(link, password)
                    break
                except ValueError as error:
                    console.print(Text(str(error), style=WARN_C))
                    if "Install" in str(error):
                        return
    sys.stdout.write(link + "\n")
    sys.stdout.flush()
    console.print()
    if not ui.ascii_mode(console):
        console.print(_cli_rule(style=DIVIDER))


def read_sync_link(prompt_text: str) -> str:
    flush_stdin()
    console.print(f"[bold cyan]{prompt_text}[/]")
    console.print("[dim](Paste the full link and press Enter; type '0' to cancel)[/]")
    first = input("  > ").strip()
    if not first or first == "0":
        return ""
    parts = [first]
    while select.select([sys.stdin], [], [], 0.15)[0]:
        line = sys.stdin.readline()
        if not line:
            break
        parts.append(line.strip())
    flush_stdin()
    link = "".join(parts)
    if link.startswith("kerov-sealed://"):
        from kerov_health import sync_envelope
        try:
            return sync_envelope(link, Prompt.ask("Passphrase", password=True), decrypt=True)
        except ValueError as error:
            console.print(Text(str(error), style=BAD_C))
            return ""
    return link


def gen_self_signed_cert(name: str, domain: str, *, directory=None):
    directory = directory if directory is not None else TLS_DIR
    directory.mkdir(parents=True, exist_ok=True)
    cert = directory / f"{name}.crt"
    key = directory / f"{name}.key"
    domain = _safe_host(domain, "localhost")
    run_cmd([
        "openssl", "req", "-x509", "-newkey", "rsa:2048", "-sha256", "-days", "3650", "-nodes",
        "-keyout", str(key), "-out", str(cert), "-subj", f"/CN={domain}",
        "-addext", f"subjectAltName=DNS:{domain}",
    ], check=True)
    os.chmod(key, 0o600)
    return str(cert), str(key)


def list_tunnels(*, include_retired=False, traffic=False):
    items = []
    for p in sorted(META_DIR.glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if d.get("engine") in REMOVED_ENGINES:
                continue
            if not include_retired and d.get("engine") == RETIRED_PRIVATE_IP_ENGINE:
                continue
            svc = d.get("service", f"kerov-{d['name']}")
            if d.get("engine") == "ctunnel" and d.get("native_name"):
                svc = d["service"] = _ctunnel_service(d["native_name"])
            d["service"] = svc.removesuffix(".service")
            if re.fullmatch(r"[a-zA-Z0-9_@.-]+", svc) and not svc.startswith("-"):
                items.append(d)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            continue
    if not items:
        return items
    units = list(dict.fromkeys(f"{row['service']}.service" for row in items))
    properties = ["-p", "Id", "-p", "ActiveState"]
    if traffic:
        for field in ("MainPID", "IPAccounting", "IPIngressBytes", "IPEgressBytes", "ActiveEnterTimestampMonotonic"):
            properties.extend(("-p", field))
    try:
        shown = subprocess.run(["systemctl", "show", *properties, "--", *units],
                               capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        shown = ""
    statuses = {}
    for block in shown.split("\n\n"):
        fields = dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
        if "Id" in fields and "ActiveState" in fields:
            statuses[fields["Id"]] = fields
    for row in items:
        fields = statuses.get(row["service"] + ".service", {})
        row["status"] = fields.get("ActiveState", "unknown")
        if traffic:
            row["traffic_fields"] = fields
    return items


def save_meta(meta: dict):
    _write_private_json(META_DIR / f"{meta['name']}.json", meta)


def is_balance_route(tunnel):
    return re.fullmatch(r"kb-[a-f0-9]{12}-[1-9][0-9]{0,2}", tunnel.get("name", "")) is not None


def _protect_instance_name(name: str):
    existing = META_DIR / f"{name}.json"
    if not SAFE_NAME_RE.fullmatch(name) or is_balance_route({"name": name}):
        raise ValueError("Invalid or reserved tunnel name.")
    if existing.exists() or existing.is_symlink():
        raise ValueError(f"Name '{name}' is already used by a managed tunnel. Choose another name.")


def _instance_status(engine: str, status: str, active_label: str = "ACTIVE") -> str:
    if status == "active":
        return "RUNNING" if engine in ADDED_ENGINES else active_label
    return status.upper()


def write_systemd(service_name: str, desc: str, exec_start: str, exec_stop: str = "", env_lines=None, oneshot=False, check=False,
                  service_lines=(), exec_type=False, runtime_directory=None, unit_lines=(), defer_start=False):
    unit_options = "\n".join(unit_lines)
    env_block = "\n".join(f"Environment={e}" for e in (env_lines or []))
    svc_type = "oneshot\nRemainAfterExit=yes" if oneshot else f"{'exec' if exec_type else 'simple'}\nRestart=always\nRestartSec=2"
    stop_line = f"ExecStop={exec_stop}" if exec_stop else ""
    extra_lines = "\n".join(service_lines)
    content = f"""[Unit]
Description=Kerov Tunnel - {desc}
After=network-online.target
Wants=network-online.target
{unit_options}

[Service]
Type={svc_type}
{env_block}
{extra_lines}
ExecStart={exec_start}
{stop_line}
LimitNOFILE=1048576
LimitMEMLOCK=infinity
TasksMax=infinity

[Install]
WantedBy=multi-user.target
"""
    unit_directory = SYSTEMD_DIR if runtime_directory is None else runtime_directory
    (unit_directory / f"{service_name}.service").write_text(content, encoding="utf-8")
    run_cmd(["systemctl", "daemon-reload"], check=check)
    action = ["enable", "--now"] if runtime_directory is None else ["start"]
    if defer_start:
        run_cmd(["systemctl", "enable", service_name], check=True)
        action = ["--no-block", "start"]
    run_cmd(["systemctl", *action, service_name], check=check)


def _mini_bar(pct: float, width: int = 10, color: str = "cyan") -> str:
    pct = max(0.0, min(100.0, pct))
    filled = int(round((pct / 100.0) * width))
    on, off = ("#", ".") if ui.ascii_mode(console) else ("█", "░")
    return f"[{color}]{on * filled}[/][dim]{off * (width - filled)}[/]"


def _speed_bar(mbps: float, max_mbps: float = 500.0, width: int = 10) -> str:
    ratio = max(0.0, min(1.0, mbps / max(max_mbps, 1.0)))
    filled = int(round(ratio * width))
    color = "bold green" if ratio >= 0.6 else ("bold cyan" if ratio >= 0.3 else "yellow")
    on, off = ("#", ".") if ui.ascii_mode(console) else ("█", "░")
    return f"[{color}]{on * filled}[/][dim]{off * (width - filled)}[/]"


def _grade_badge(mbps: float, rtt: float, loss: float) -> str:
    if mbps <= 0 and loss >= 100:
        return "[bold red][ F ][/]"
    if loss > 15:
        return "[red][ C ][/]"
    if mbps >= 250 and rtt <= 80 and loss == 0:
        return "[bold green][ S+ ][/]"
    if mbps >= 150 and rtt <= 120 and loss <= 5:
        return "[bold green][ S ][/]"
    if mbps >= 80 and rtt <= 180:
        return "[bold cyan][ A+ ][/]"
    if mbps >= 35:
        return "[cyan][ A ][/]"
    return "[yellow][ B ][/]"


def _sparkline(values, color="cyan", width=24) -> str:
    vals = list(values)[-width:]
    chars = " .:-=+*#" if ui.ascii_mode(console) else SPARK_CHARS
    if not vals:
        return f"[dim]{chars[0] * width}[/]"
    mx = max(max(vals), 0.1)
    out = []
    for v in vals:
        idx = int(max(0, min(len(chars) - 1, (v / mx) * (len(chars) - 1))))
        out.append(chars[idx])
    pad = chars[0] * max(0, width - len(out))
    return f"[dim]{pad}[/][{color}]{''.join(out)}[/]"


_header_network = None


def _sample_net_mbps():
    global _header_network
    links = link_rates(psutil.net_io_counters(pernic=True))
    counters = InterfaceBytes(sum(x.bytes_recv for x in links), sum(x.bytes_sent for x in links))
    now = time.monotonic()
    if counters is None:
        return 0.0, 0.0
    previous = _header_network
    _header_network = (counters, now)
    if previous is None:
        return 0.0, 0.0
    old, sampled = previous
    return traffic_rate(old, counters, now - sampled) or (0.0, 0.0)


UI_MAX_W = 124
def _compact():
    return console.width < 68 or os.environ.get("KEROV_COMPACT") == "1"

KEROV_VERSION = "v6.3.0"
CLI_PALETTES = ui.palettes(console)
ACCENT, DIVIDER, CREAM, MUTED = CLI_PALETTES["teal"]
OK_C, BAD_C, WARN_C, DOWN_C, UP_C = ui.semantic_colors(console)


def _cli_theme():
    return ui.theme(ACCENT, DIVIDER, CREAM, OK_C, BAD_C, WARN_C, DOWN_C, UP_C)
CLI_THEME=_cli_theme()
console.push_theme(CLI_THEME)

def _select_palette(name,save=False):
    global ACCENT,DIVIDER,CREAM,MUTED,CLI_THEME
    if name not in CLI_PALETTES:
        return
    if save:
        KEROV_ETC.mkdir(parents=True,exist_ok=True,mode=0o700)
        with tempfile.NamedTemporaryFile(dir=KEROV_ETC,mode="w",delete=False) as tmp:
            tmp.write(name)
        os.replace(tmp.name,KEROV_ETC/"cli-theme")
    ACCENT,DIVIDER,CREAM,MUTED=CLI_PALETTES[name]
    console.pop_theme()
    CLI_THEME=_cli_theme()
    console.push_theme(CLI_THEME)


class _KerovPrompt:
    def __init__(self, *args, **kwargs):
        if kwargs.get("console") is None:
            kwargs["console"] = console
        super().__init__(*args, **kwargs)


_option_help={}

class Prompt(_KerovPrompt, RichPrompt):
    @classmethod
    def ask(cls,label,*args,**kw):
        choices=kw.get("choices")
        if not choices or kw.get("password") or not sys.stdin.isatty() or not sys.stdout.isatty():
            return super().ask(label,*args,**kw)
        keys=list(choices)
        rows=[_option_help.get(k,(k,k,str(label))) for k in keys]
        if _option_help and set(_option_help)<=set(keys):
            rows=list(_option_help.values())
        _option_help.clear()
        while True:
            result=super().ask(label,*args,**{**kw,"choices":keys+["@","?"]})
            if result=="?":
                for code,title,desc in rows:
                    console.print(_menu_cell(code,title,desc or "Select "+title))
            elif result=="@":
                picked=_pick_menu(rows)
                if picked:
                    return picked
            else:
                return result


class IntPrompt(_KerovPrompt, RichIntPrompt):
    pass


class Confirm(_KerovPrompt, RichConfirm):
    pass



def _cli_panel(body, **options):
    return ui.frame(console, body, divider=DIVIDER, ok=OK_C, bad=BAD_C,
                    warn=WARN_C, accent=ACCENT, **options)


def _cli_rule(*args, **options):
    return ui.rule(console, *args, **options)


def _cli_table(*args, **options):
    options.setdefault("border_style", DIVIDER)
    options.setdefault("header_style", f"bold {CREAM}")
    return ui.table(console, *args, **options)


def _rate_pair(down, up, unit=""):
    return ui.pair(down, up, down_color=DOWN_C, up_color=UP_C, muted=MUTED, unit=unit)


def _ui_width() -> int:
    size = shutil.get_terminal_size((80, 24))
    w = min(size.columns, UI_MAX_W)
    console.width = w
    return w


def _grade_letter(mbps: float, rtt: float) -> str:
    if mbps >= 150 and rtt < 60:
        return "A+"
    if mbps >= 80:
        return "A"
    if mbps >= 40:
        return "B"
    if mbps >= 15:
        return "C"
    return "D"


def _last_winner():
    if not BENCH_HISTORY.exists():
        return None
    try:
        hist = json.loads(BENCH_HISTORY.read_text(encoding="utf-8"))
        return next((entry for entry in hist if entry.get("winner")
                     and entry["winner"].get("engine") not in REMOVED_ENGINES), None)
    except Exception:
        return None


def render_footer_bar(hints: str = None):
    if hints:
        console.print(Text(hints, style=MUTED))
        return
    arrows=ui.glyph(console,"↑↓","UP/DOWN")
    line=Text.assemble((arrows+" Navigate  ",CREAM),("Enter",f"bold {WARN_C}"),(" Open  ",CREAM),
                       ("Q",f"bold {WARN_C}"),(" Exit  ",CREAM),("1-12 / Search ? Help H Theme A Picker",MUTED))
    console.print(line)


_main_header_cache = None


def _uptime_label():
    try:
        seconds = max(0,int(time.time()-psutil.boot_time()))
        days, rem=divmod(seconds,86400); hours, rem=divmod(rem,3600); minutes=rem//60
        return f"{days}d {hours}h {minutes}m" if days else f"{hours}h {minutes}m"
    except (OSError,ValueError,psutil.Error):
        return None


def render_header(*, main_menu=False):
    global _main_header_cache
    w = _ui_width()
    console.clear()
    tunnels=list_tunnels()
    active=sum(t["status"]=="active" for t in tunnels)
    stopped=sum(t["status"] in ("inactive","failed","dead","stopped") for t in tunnels)
    other=len(tunnels)-active-stopped
    status=Text.assemble((ui.glyph(console,"●","*")+f" {active} ACTIVE",f"bold {OK_C}"),
                         (f"  {ui.glyph(console,'·','-')}  {stopped} STOPPED",CREAM))
    if other:status.append(f"  {ui.glyph(console,'·','-')}  {other} OTHER",style=MUTED)
    cpu=psutil.cpu_percent();memory=psutil.virtual_memory()
    try:disk=psutil.disk_usage("/").percent
    except (OSError,psutil.Error):disk=None
    rx,tx=_sample_net_mbps()
    bbr=run_cmd(["sysctl","-n","net.ipv4.tcp_congestion_control"]).stdout.strip()
    wd_active=run_cmd(["systemctl","is-active","kerov-watchdog"]).stdout.strip()=="active"
    installed_cores=sum(1 for k in ("brokennode","dagger","backhaul","paqet","udp2raw","ipsec")
                        if os.access(core_executable(k),os.X_OK) and (k!="udp2raw" or os.access(BINS["wg"],os.X_OK)))
    installed_cores+=int(os.access(BINS["icmp"],os.X_OK))+int(_ctunnel_ready())+int(shutil.which("tailscale") is not None)
    installed_cores+=int(os.access(BINS["rakhsh"],os.X_OK))
    from kerov_overal import problem as overal_problem
    installed_cores+=int(not overal_problem())
    metadata=Text(f"{installed_cores}/11 cores  {ui.glyph(console,'·','-')}  ",style=MUTED)
    metadata.append("Watchdog "+("ON" if wd_active else "OFF"),style=OK_C if wd_active else MUTED)
    metadata.append(f"  {ui.glyph(console,'·','-')}  BBR "+("ON" if bbr=="bbr" else "OFF"),style=OK_C if bbr=="bbr" else MUTED)
    metadata.append(f"  {ui.glyph(console,'·','-')}  {get_public_ip()}  {ui.glyph(console,'·','-')}  "+get_os_name().replace(" LTS",""),style=MUTED)
    view=ui.dashboard_header(console,KEROV_VERSION,status,uptime=_uptime_label(),cpu=cpu,memory=memory.percent,disk=disk,
                             tunnels=len(tunnels),rx=rx,tx=tx,metadata=metadata,accent=ACCENT,divider=DIVIDER,
                             cream=CREAM,muted=MUTED,ok=OK_C,bad=BAD_C,warn=WARN_C,down=DOWN_C,up=UP_C,
                             compact=not main_menu or w<52 or _compact())
    if main_menu:_main_header_cache=view
    console.print(view)
    return tunnels


def pause():
    flush_stdin()
    console.print()
    try:
        input("  Press Enter to continue...")
    except (EOFError, KeyboardInterrupt):
        pass


# ==============================================================================
#  PORT MAPPING HELPER
# ==============================================================================

def ask_port_mappings(*, default_443=True, protocols=("tcp", "udp", "both"), limit=None):
    console.print("[bold cyan]Port Mappings[/] [dim](format: 443 or 8443=443; leave empty when done)[/]")
    ports = []
    while limit is None or len(ports) < limit:
        spec = Prompt.ask("  Port mapping [dim](empty=done)[/]", default="").strip()
        if not spec:
            break
        proto = Prompt.ask("  Protocol", choices=list(protocols), default=protocols[-1]) if len(protocols) > 1 else protocols[0]
        try:
            if "=" in spec:
                bind_p, tgt_p = spec.split("=", 1)
            else:
                bind_p = tgt_p = spec
            b_int, t_int = int(bind_p.strip()), int(tgt_p.strip())
            if not (1 <= b_int <= 65535 and 1 <= t_int <= 65535):
                raise ValueError
            ports.append({"bind": b_int, "target": t_int, "proto": proto})
            console.print(f"  [green]✔ Added {b_int} -> {t_int} ({proto})[/]")
        except ValueError:
            console.print("  [red]✗ Invalid port number. Use 1-65535.[/]")
    if not ports and default_443:
        protocol = "both" if "both" in protocols else protocols[-1]
        ports.append({"bind": 443, "target": 443, "proto": protocol})
        console.print(f"  [yellow]! Defaulted to 443 -> 443 ({protocol})[/]")
    return ports


# ==============================================================================
#  ENGINE DEPLOYERS (IRAN + FOREIGN AUTO-SYNC)
# ==============================================================================

def _brokennode_config(cfg, side):
    name = cfg["name"]
    tr = cfg["transport"]
    direction = cfg.get("direction", "reverse")
    if direction not in ("reverse", "direct") or (direction == "direct" and tr != "spoof"):
        raise ValueError("BrokenNode Direct requires the IP-spoofing transport.")
    listening_side = "iran" if direction == "reverse" else "foreign"
    role = "server" if side == listening_side else "client"
    if tr == "spoof":
        local_ip = cfg[f"{side}_ip"]
        peer_side = "foreign" if side == "iran" else "iran"
        peer_ip = cfg[f"{peer_side}_ip"]
        s_src = cfg["spoof_w1"] if side == "iran" else cfg["spoof_w2"]
        s_dst = cfg["spoof_w2"] if side == "iran" else cfg["spoof_w1"]
        tl, trr = ("10.10.20.1", "10.10.20.2") if role == "server" else ("10.10.20.2", "10.10.20.1")
        doc = {
            "mode": role, "transport": "spoof", "log_level": "info",
            "spoof_local_ip": local_ip, "spoof_peer_ip": peer_ip,
            "spoof_src": s_src, "spoof_dst": s_dst,
            "carrier_proto": cfg.get("carrier_proto", "udp"),
            "carrier_port": cfg.get("carrier_port", 6262),
            "tun_name": device_name("sp", name), "tun_local": tl, "tun_remote": trr,
            "mtu": cfg.get("mtu", 1320),
        }
        if cfg.get("ttl_jitter"):
            doc["ttl_jitter"] = True
        if role == "server":
            doc["ports"] = [f"{p['bind']}={p['target']}/{p['proto']}" for p in cfg["ports"]]
    else:
        ka, kmode, kdata, kparity = cfg["preset"]
        doc = {
            "mode": role, "transport": tr, "token": cfg["token"],
            "keepalive": ka, "kcp_mode": kmode, "kcp_data": kdata, "kcp_parity": kparity,
            "log_level": "info",
        }
        if role == "server":
            doc["bind_addr"] = f"0.0.0.0:{cfg['tunnel_port']}"
            doc["ports"] = [f"{p['bind']}={p['target']}/{p['proto']}" for p in cfg["ports"]]
        else:
            doc["remote_addr"] = f"{cfg['iran_ip']}:{cfg['tunnel_port']}"
            doc["target_host"] = "127.0.0.1"

        extra = cfg.get("extra", {})
        if tr in ("ws", "wsobf"):
            doc["ws_path"] = extra.get("ws_path", "/")
            if role == "client":
                if extra.get("ws_host"):
                    doc["ws_host"] = extra["ws_host"]
                if extra.get("ws_user_agent"):
                    doc["ws_user_agent"] = extra["ws_user_agent"]
        elif tr in ("quic", "quicd"):
            doc["alpn"] = extra.get("alpn", "h3")
        elif tr == "tcpnomux":
            doc["pool_size"] = extra.get("pool_size", 0)
        elif tr in ("kcp", "rawmux") and extra.get("kcp_wnd"):
            doc["kcp_sndwnd"] = extra["kcp_wnd"]
            doc["kcp_rcvwnd"] = extra["kcp_wnd"]
        elif tr in ("mtcp", "mtcpobf") and role == "client":
            doc["links"] = extra.get("links", 0)

    return role, doc


def replace_secret(path, content):
    from kerov_balance import write_atomic
    write_atomic(path,content.encode("utf-8"),0o600)


def managed_write(deploy):
    """Recheck reservations under a common lock after the wizard has finished."""
    @wraps(deploy)
    def guarded(cfg, *args, **kwargs):
        editing = kwargs.pop("replace_existing", False)
        name = cfg["name"]
        _validate_cfg(cfg)
        if not SAFE_NAME_RE.fullmatch(name):
            raise ValueError("Invalid instance name.")
        KEROV_ETC.mkdir(exist_ok=True, parents=True, mode=0o700)
        with (KEROV_ETC / ".provision.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            meta = META_DIR / f"{name}.json"
            if editing:
                if not meta.is_file() or json.loads(meta.read_text()).get("engine") != cfg["engine"]:
                    raise ValueError("Refresh the selected tunnel before applying changes.")
            elif cfg.get("balance_local"):
                if not is_balance_route(cfg) or meta.exists():
                    raise ValueError("Group route name unavailable.")
            else:
                _protect_instance_name(name)
            return deploy(cfg,*args,**kwargs)
    return guarded


@managed_write
def deploy_brokennode(cfg: dict, side: str, sync_link: str = "", *, checked=True, service_lines=()):
    if side == "iran" and cfg.get("group_member"):
        from kerov_balance_auto import service_firewall
        service_lines = (*service_lines, *service_firewall(cfg, side))
    name, tr = cfg["name"], cfg["transport"]
    role, doc = _brokennode_config(cfg, side)
    direction = cfg.get("direction", "reverse")
    listening_side = "iran" if direction == "reverse" else "foreign"
    out_file = KEROV_ETC / "brokennode" / f"{name}.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)

    if cfg.get("passkey") and role == "server":
        Path("/etc/brokennode").mkdir(parents=True, exist_ok=True)
        pk_path = Path("/etc/brokennode/passkey")
        replace_secret(pk_path, cfg["passkey"] + "\n")

    replace_secret(out_file, json.dumps(doc, indent=2))

    svc = f"kerov-bn-{name}"
    write_systemd(svc, f"BrokenNode ({name}/{tr})", f"{core_executable('brokennode')} -c {out_file}", check=checked, service_lines=service_lines)
    save_meta({
        "name": name, "engine": "brokennode", "direction": direction,
        "transport": tr, "role": role, "service": svc, "config": str(out_file), "interface": doc.get("tun_name", ""),
        "endpoint": f"{cfg[f'{listening_side}_ip']}:{cfg.get('tunnel_port', cfg.get('carrier_port', 0))}",
        "sync_link": sync_link or encode_link("kerov", cfg),
    })
    return svc


def _dagger_config(cfg, side, *, tun_addresses=None, cert_directory=None):
    name = cfg["name"]
    role = "server" if side == "iran" else "client"
    tr = cfg["transport"]
    actual_tr = "quantum" if tr == "quantum-gaming" else tr

    mapping_host = "127.0.0.1" if (cfg.get("balance_local") or cfg.get("group_member")) else "0.0.0.0"
    maps = [
        {"type": protocol, "bind": f"{mapping_host}:{p['bind']}", "target": f"127.0.0.1:{p['target']}"}
        for p in cfg["ports"]
        for protocol in (("tcp", "udp") if p["proto"] == "both" else (p["proto"],))
    ]
    doc = {
        "mode": role, "transport": actual_tr, "psk": cfg["psk"],
        "profile_id": cfg["profile_id"], "log_level": "info",
    }

    extra = cfg.get("extra", {})
    if role == "server":
        doc["socks5"] = {"enabled": cfg.get("socks5_enabled", False), "bind": cfg.get("socks5_bind", "")}
        listen_addr = f"[{extra.get('dc6_listen', '::')}]:{cfg['tunnel_port']}" if actual_tr == "dc6" else f"0.0.0.0:{cfg['tunnel_port']}"
        listener = {"addr": listen_addr, "transport": actual_tr, "maps": maps}
        if actual_tr in ("wss", "https") or (actual_tr == "xhttps" and not extra.get("xhttp_cdn")):
            cert, key = gen_self_signed_cert(f"dc-{name}", extra.get("domain", "daggerconnect.local"), directory=cert_directory)
            if actual_tr == "xhttps":
                doc["cert_file"], doc["key_file"] = cert, key
            else:
                listener["cert_file"], listener["key_file"] = cert, key
        if actual_tr == "xhttps" and extra.get("xhttp_cdn"):
            listener = {
                "addr": f"0.0.0.0:{extra.get('cdn_port', 443)}",
                "connection_pool": extra.get("pool", 6),
                "peer_ips": [extra["peer_ip"]] if extra.get("peer_ip") else [],
                "maps": maps,
            }
        doc["listeners"] = [listener]
    else:
        pool = extra.get("pool", 6)
        if actual_tr == "dc6":
            path_obj = {
                "transport": "dc6", "addr": f"{cfg['iran_ip']}:{cfg['tunnel_port']}",
                "ipv6_addr": f"[{extra['dc6_server_ipv6']}]:{cfg['tunnel_port']}",
                "connection_pool": pool, "retry_interval": 3, "dial_timeout": 10,
            }
        elif actual_tr == "xhttps" and extra.get("xhttp_cdn"):
            cert, key = gen_self_signed_cert(f"dc-origin-{name}", extra.get("cdn_host", "origin.local"), directory=cert_directory)
            doc["cert_file"], doc["key_file"] = cert, key
            path_obj = {
                "addr": f"{cfg['iran_ip']}:{extra.get('origin_port', 8443)}",
                "peer_ips": [cfg["iran_ip"]], "public_ip": get_public_ip(),
                "retry_interval": 3, "dial_timeout": 10,
            }
        elif actual_tr == "tun":
            path_obj = {"transport": "tun", "addr": f"{cfg['iran_ip']}:{cfg['tunnel_port']}", "retry_interval": 3, "dial_timeout": 30}
        else:
            path_obj = {
                "transport": actual_tr, "addr": f"{cfg['iran_ip']}:{cfg['tunnel_port']}",
                "connection_pool": pool, "retry_interval": 3, "dial_timeout": 10,
            }
        doc["paths"] = [path_obj]

    if actual_tr in ("ws", "wss"):
        doc["ws_settings"] = {"path": extra.get("ws_path", "/ws")}
    elif actual_tr in ("http", "https"):
        doc["http_settings"] = {"fake_domain": extra.get("http_domain", "www.google.com"), "path": extra.get("http_path", "/search")}
    elif actual_tr == "quantum":
        q = {"mtu": extra.get("mtu", 1350), "block": extra.get("block", "aes")}
        if tr == "quantum-gaming":
            q["profile"] = "gaming"
        doc["quantum"] = q
    elif actual_tr in ("xhttp", "xhttps"):
        cdn_on = bool(extra.get("xhttp_cdn"))
        xh = {
            "path": extra.get("xhttp_path", "/api/v2"),
            "mode": extra.get("xhttp_mode", "auto") if role == "client" else "auto",
            "up_max_bytes": 65536, "up_concurrency": 8 if cdn_on else 2,
            "buffer_bytes": 32768, "separate_conns": True,
            "probe_ms": 8000, "socket_buf_bytes": 131072,
        }
        if not cdn_on and role == "client":
            xh["allow_insecure_tls"] = True
        if cdn_on:
            if role == "server":
                xh["allow_insecure_tls"] = False
                xh["cdn"] = {"enabled": True, "host": extra.get("cdn_host", ""), "port": extra.get("cdn_port", 443), "edge_ips": extra.get("cdn_ips", [])}
            else:
                xh["cdn"] = {"enabled": True, "origin_bind": f"0.0.0.0:{extra.get('origin_port', 8443)}"}
        doc["xhttp"] = xh
    elif actual_tr == "tun":
        tl, trr = ("10.90.0.1", "10.90.0.2") if role == "server" else ("10.90.0.2", "10.90.0.1")
        if tun_addresses is not None:
            tl, trr = tun_addresses
        lip = cfg["iran_ip"] if role == "server" else get_public_ip()
        dip = extra["foreign_ip"] if role == "server" else cfg["iran_ip"]
        doc["tun"] = {
            "encapsulation": "ipx", "name": extra.get("tun_name", device_name("dc", name)),
            "local_addr": tl, "remote_addr": trr, "encrypt": True,
            "heartbeat_sec": extra.get("heartbeat_sec", 10), "idle_timeout_sec": extra.get("idle_timeout_sec", 90),
        }
        ipx = {"mode": role, "profile": extra.get("tun_profile", "tcp"), "listen_ip": lip, "dst_ip": dip, "sock_buf": 0}
        if extra.get("tun_profile") in ("tcp", "udp"):
            ipx["l4_port"] = extra.get("tun_l4_port", 443)
        if extra.get("dcpi_mode"):
            ipx["dcpi_mode"] = True
        if extra.get("spoof_src"):
            ipx["spoof_src_ip"] = extra["spoof_src"] if role == "server" else extra.get("spoof_dst", "")
            ipx["spoof_dst_ip"] = extra.get("spoof_dst", "") if role == "server" else extra["spoof_src"]
        doc["ipx"] = ipx

    return role, doc


@managed_write
def deploy_dagger(cfg: dict, side: str, sync_link: str = "", *, checked=True):
    name, tr = cfg["name"], cfg["transport"]
    role, doc = _dagger_config(cfg, side)
    out_file = KEROV_ETC / "dagger" / f"{name}.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    replace_secret(out_file, json.dumps(doc, indent=2))

    env = ["DC_CHANNEL=offline", "DC_VERSION=v4.3.1"]
    if role == "server":
        env.append(f"DC_SERVER_PUBLIC_IP={cfg['iran_ip']}")

    svc = f"kerov-dc-{name}"
    write_systemd(svc, f"DaggerConnect ({name}/{tr})", f"{BINS['dagger']} -c {out_file}", env_lines=env, check=checked)
    save_meta({
        "name": name, "engine": "dagger", "direction": "reverse",
        "transport": tr, "role": role, "service": svc, "config": str(out_file),
        "endpoint": f"{cfg['iran_ip']}:{cfg['tunnel_port']}",
        "sync_link": sync_link or encode_link("kerov", cfg),
    })
    return svc


def _backhaul_config(cfg, side, *, tls_directory=None):
    name = cfg["name"]
    role = "server" if side == "iran" else "client"
    tr = cfg["transport"]
    extra = cfg.get("extra", {})
    is_tun = tr == "tun"
    is_ipx = is_tun and extra.get("tun_encapsulation") == "ipx"
    lines = []
    if not is_ipx:
        if role == "server":
            lines += ["[listener]", f'bind_addr = ":{cfg["tunnel_port"]}"', ""]
        else:
            lines += ["[dialer]", f'remote_addr = "{cfg["iran_ip"]}:{cfg["tunnel_port"]}"']
            if extra.get("edge_ip"):
                lines.append(f'edge_ip = "{extra["edge_ip"]}"')
            lines += ["dial_timeout = 10", "retry_interval = 3", ""]

    lines += ["[transport]", f'type = "{tr}"']
    if not is_ipx:
        lines.append(f'nodelay = {"true" if extra.get("nodelay", True) else "false"}')
        lines.append("keepalive_period = 40")
    if role == "server":
        if tr == "tcp":
            lines.append(f'accept_udp = {"true" if extra.get("accept_udp") else "false"}')
        if tr not in ("tun", "ws") and not is_ipx:
            lines.append(f'proxy_protocol = {"true" if extra.get("proxy_protocol") else "false"}')
    else:
        if tr != "tun":
            lines.append(f'connection_pool = {extra.get("connection_pool", 8)}')
    lines += ["heartbeat_interval = 10", "heartbeat_timeout = 25", ""]

    if is_tun:
        tl = extra.get("tun_iran_cidr", "10.10.10.1/24") if role == "server" else extra.get("tun_foreign_cidr", "10.10.10.2/24")
        trr = extra.get("tun_foreign_cidr", "10.10.10.2/24") if role == "server" else extra.get("tun_iran_cidr", "10.10.10.1/24")
        lines += [
            "[tun]",
            f'encapsulation = "{extra.get("tun_encapsulation", "tcp")}"',
            f'name = "{extra.get("tun_name", device_name("bh", name))}"',
            f'local_addr = "{tl}"',
            f'remote_addr = "{trr}"',
            f'health_port = {extra.get("tun_health_port", 1234)}',
            f'mtu = {extra.get("tun_mtu", 1320 if is_ipx else 1500)}',
            "",
        ]

    if is_ipx:
        net = detect_net_info()
        lip = cfg["iran_ip"] if role == "server" else net["ip"]
        dip = extra.get("foreign_ip", "") if role == "server" else cfg["iran_ip"]
        lines += [
            "[ipx]",
            f'mode = "{role}"',
            f'profile = "{extra.get("ipx_profile", "tcp")}"',
            f'listen_ip = "{lip}"',
            f'dst_ip = "{dip}"',
            f'interface = "{net["iface"]}"',
        ]
        if extra.get("ipx_profile") == "icmp":
            lines += [f'icmp_type = {extra.get("icmp_type", 0)}', f'icmp_code = {extra.get("icmp_code", 0)}']
        lines.append("")

    if tr.endswith("mux"):
        lines += [
            "[mux]",
            f'mux_version = {extra.get("mux_version", 2)}',
            "mux_framesize = 32768",
            "mux_recievebuffer = 4194304",
            "mux_streambuffer = 2097152",
            f'mux_concurrency = {extra.get("mux_concurrency", 8)}',
            "",
        ]

    lines.append("[security]")
    if is_ipx:
        enc = extra.get("enable_encryption", True)
        lines.append(f'enable_encryption = {"true" if enc else "false"}')
        if enc:
            lines += [
                f'algorithm = "{extra.get("algorithm", "aes-256-gcm")}"',
                f'psk = "{cfg["psk"]}"',
                f'kdf_iterations = {extra.get("kdf_iterations", 100000)}',
            ]
    else:
        lines.append(f'token = "{cfg["token"]}"')
    lines.append("")

    if tr in ("anytls", "wss", "wssmux"):
        lines.append("[tls]")
        if tr == "anytls":
            lines.append(f'sni = "{extra.get("tls_sni", "www.digikala.com")}"')
        if role == "server":
            cert, key = gen_self_signed_cert(f"bh-{name}", extra.get("tls_sni", "backhaul.com"), directory=tls_directory)
            lines += [f'tls_cert = "{cert}"', f'tls_key = "{key}"']
        lines.append("")

    lines += [
        "[tuning]",
        "auto_tuning = true",
        f'tuning_profile = "{extra.get("tuning_profile", "balanced")}"',
        "workers = 0",
        f'channel_size = {"10000" if is_tun else "4096"}',
    ]
    if is_ipx:
        lines += ["batch_size = 2048", "so_sndbuf = 0"]
    else:
        lines += ["tcp_mss = 0", "so_rcvbuf = 0", "so_sndbuf = 0"]
    if not is_tun and not is_ipx:
        lines += [f'buffer_profile = "{extra.get("buffer_profile", "balanced")}"', "read_timeout = 120"]
    lines.append("")

    if role == "server" and tr == "tcp" and extra.get("accept_udp"):
        lines += ["[accept_udp]", "ring_size = 64", "frame_size = 2048", "peer_idle_timeout_s = 120", "write_timeout_ms = 3", ""]

    lines += ["[logging]", 'log_level = "info"', ""]

    if role == "server":
        lines.append("[ports]")
        if is_tun:
            lines.append(f'forwarder = "{extra.get("forwarder", "backhaul")}"')
        lines.append("mapping = [")
        for p in cfg["ports"]:
            m = f"{p['bind']}={p['target']}" if p["bind"] != p["target"] else f"{p['bind']}"
            lines.append(f'    "{m}",')
        lines.append("]")

    return role, "\n".join(lines)


@managed_write
def deploy_backhaul(cfg: dict, side: str, sync_link: str = "", *, checked=True, service_lines=()):
    if side == "iran" and cfg.get("group_member"):
        from kerov_balance_auto import service_firewall
        service_lines = (*service_lines, *service_firewall(cfg, side))
    name, tr = cfg["name"], cfg["transport"]
    extra = cfg.get("extra", {})
    is_tun = tr == "tun"
    role, contents = _backhaul_config(cfg, side)
    out_file = KEROV_ETC / "backhaul" / f"{name}.toml"
    out_file.parent.mkdir(parents=True, exist_ok=True)

    replace_secret(out_file, contents + "\n")

    svc = f"kerov-bh-{name}"
    write_systemd(svc, f"Backhaul Premium ({name}/{tr})", f"{core_executable('backhaul')} -c {out_file}", check=checked, service_lines=service_lines)
    save_meta({
        "name": name, "engine": "backhaul", "direction": "reverse",
        "transport": f"{tr}/{extra['tun_encapsulation']}" if is_tun else tr,
        "role": role, "service": svc, "config": str(out_file),
        "endpoint": f"{cfg['iran_ip']}:{cfg.get('tunnel_port', extra.get('tun_health_port', 1234))}",
        "sync_link": sync_link or encode_link("kerov", cfg),
    })
    return svc


def _paqet_config(cfg, side):
    role = "client" if side == "iran" else "server"
    if cfg.get("balance_local"):
        peer = cfg["iran_ip"] if role == "server" else cfg["foreign_ip"]
        device, source, mac = _paqet_bench_route(peer)
        net = dict(iface=device, ip=source, mac=mac)
    else:
        net = detect_net_info()

    port = cfg["tunnel_port"]
    doc = {
        "role": role, "log": {"level": "info"},
        "network": {
            "interface": net["iface"],
            "ipv4": {"addr": f"{net['ip']}:{port if role == 'server' else 0}", "router_mac": net["mac"]},
            "pcap": {"sockbuf": 16777216},
        },
        "transport": {
            "protocol": "kcp", "conn": cfg.get("conn", 8),
            "kcp": {
                "mode": cfg.get("kcp_mode", "normal"), "mtu": cfg.get("mtu", 1250),
                "key": cfg["key"], "block": cfg.get("block", "aes-128-gcm"),
                "sndwnd": 1024, "rcvwnd": 1024, "smuxbuf": 16777216, "streambuf": 4194304,
                "dshard": 10 if cfg.get("fec") else 0, "pshard": 1 if cfg.get("fec") else 0,
            },
        },
    }

    if role == "client":
        doc["server"] = {"addr": f"{cfg['foreign_ip']}:{port}"}
        if cfg.get("socks5_addr"):
            doc["socks5"] = [{"listen": cfg["socks5_addr"]}]
        if cfg.get("ports"):
            fwds = []
            for p in cfg["ports"]:
                for pr in (["tcp", "udp"] if p["proto"] == "both" else [p["proto"]]):
                    host = "127.0.0.1" if (cfg.get("balance_local") or cfg.get("group_member")) else "0.0.0.0"
                    fwds.append({"listen": f"{host}:{p['bind']}", "target": f"127.0.0.1:{p['target']}", "protocol": pr})
            doc["forward"] = fwds
    return role, doc


@managed_write
def deploy_paqet(cfg: dict, side: str, sync_link: str = "", *, checked=True, service_lines=()):
    """Direct Tunnel: Iran = client, Foreign = server"""
    name = cfg["name"]
    role, doc = _paqet_config(cfg, side)
    out_file = KEROV_ETC / "paqet" / f"{name}.yaml"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    port = cfg["tunnel_port"]
    if role == "server" and not cfg.get("balance_local"):
        run_cmd(f"iptables -t raw -C PREROUTING -p tcp --dport {port} -j NOTRACK 2>/dev/null || iptables -t raw -A PREROUTING -p tcp --dport {port} -j NOTRACK")
        run_cmd(f"iptables -t raw -C OUTPUT -p tcp --sport {port} -j NOTRACK 2>/dev/null || iptables -t raw -A OUTPUT -p tcp --sport {port} -j NOTRACK")
        run_cmd(f"iptables -t mangle -C OUTPUT -p tcp --sport {port} --tcp-flags RST RST -j DROP 2>/dev/null || iptables -t mangle -A OUTPUT -p tcp --sport {port} --tcp-flags RST RST -j DROP")
        run_cmd("netfilter-persistent save 2>/dev/null || true")

    replace_secret(out_file, yaml.safe_dump(doc, sort_keys=False))

    svc = f"kerov-pq-{name}"
    write_systemd(svc, f"paqet-plus ({name}/{cfg.get('kcp_mode','normal')})", f"{BINS['paqet']} run -c {out_file}", check=checked, service_lines=service_lines)
    save_meta({
        "name": name, "engine": "paqet", "direction": "direct",
        "transport": f"raw-kcp/{cfg.get('kcp_mode','normal')}", "role": role,
        "service": svc, "config": str(out_file),
        "endpoint": f"{cfg['foreign_ip']}:{port}",
        "sync_link": sync_link or encode_link("kerov", cfg),
    })
    return svc


def deployed_device(name, prefix, engine):
    path = META_DIR / f"{name}.json"
    if path.exists():
        previous = json.loads(path.read_text())
        if previous.get("engine") != engine:
            raise ValueError("This name is already in use.")
        device = previous.get("interface") or prefix+name[:8]
        if device not in (prefix+name[:8], device_name(prefix,name)):
            raise ValueError("Unexpected legacy interface.")
        for other in META_DIR.glob("*.json"):
            if other != path:
                item = json.loads(other.read_text())
                if item.get("engine")==engine and (item.get("interface") or prefix+other.stem[:8]) == device:
                    raise ValueError("Duplicate legacy interface. Back up both instances before recreating.")
        return device
    device = device_name(prefix,name)
    if (Path("/sys/class/net")/device).exists() or (engine=="kerov-udp" and Path(f"/etc/wireguard/{device}.conf").exists()):
        raise ValueError("An interface or configuration already uses this name.")
    return device


@managed_write
def deploy_gretap_ipsec(cfg: dict, side: str, sync_link: str = ""):
    """Direct Layer-2 Tunnel: StrongSwan IKEv2 (Transport) + GRETAP (L2)"""
    name = cfg["name"]
    role = "client" if side == "iran" else "server"
    local_pub = cfg["iran_ip"] if side == "iran" else cfg["foreign_ip"]
    remote_pub = cfg["foreign_ip"] if side == "iran" else cfg["iran_ip"]
    local_tun = cfg["iran_tun_ip"] if side == "iran" else cfg["foreign_tun_ip"]
    remote_tun = cfg["foreign_tun_ip"] if side == "iran" else cfg["iran_tun_ip"]
    ifname = deployed_device(name,"kgt","gretap-ipsec")
    mtu = cfg.get("mtu", 1380)

    Path("/etc/ipsec.d/kerov").mkdir(parents=True, exist_ok=True)
    ipsec_conf = Path("/etc/ipsec.conf")
    if not ipsec_conf.exists() or "include /etc/ipsec.d/kerov/*.conf" not in ipsec_conf.read_text(encoding="utf-8"):
        with open(ipsec_conf, "a", encoding="utf-8") as f:
            f.write("\ninclude /etc/ipsec.d/kerov/*.conf\n")
    ipsec_sec = Path("/etc/ipsec.secrets")
    if not ipsec_sec.exists():
        ipsec_sec.touch(mode=0o600)
    if "include /etc/ipsec.d/kerov/*.secrets" not in ipsec_sec.read_text(encoding="utf-8"):
        with open(ipsec_sec, "a", encoding="utf-8") as f:
            f.write("\ninclude /etc/ipsec.d/kerov/*.secrets\n")

    (Path("/etc/ipsec.d/kerov") / f"{name}.conf").write_text(f"""conn kerov-{name}
    type=transport
    keyexchange=ikev2
    authby=psk
    left={local_pub}
    right={remote_pub}
    leftprotoport=47
    rightprotoport=47
    ike=aes256gcm16-prfsha256-ecp256,aes256-sha256-modp2048!
    esp=aes256gcm16,aes256-sha256!
    dpdaction=restart
    dpddelay=15s
    auto=start
""", encoding="utf-8")
    sec_file = Path("/etc/ipsec.d/kerov") / f"{name}.secrets"
    replace_secret(sec_file, f'{local_pub} {remote_pub} : PSK "{cfg["psk"]}"\n')

    up_script = KEROV_ETC / "gretap" / f"{name}-up.sh"
    down_script = KEROV_ETC / "gretap" / f"{name}-down.sh"
    up_script.parent.mkdir(parents=True, exist_ok=True)

    nat_up, nat_down = [], []
    ports = cfg.get("ports") or []
    if side == "iran" and ports:
        for p in ports:
            for pr in (["tcp", "udp"] if p["proto"] == "both" else [p["proto"]]):
                nat_up.append(f"iptables -t nat -C PREROUTING -p {pr} --dport {p['bind']} -j DNAT --to-destination {remote_tun}:{p['target']} 2>/dev/null || iptables -t nat -A PREROUTING -p {pr} --dport {p['bind']} -j DNAT --to-destination {remote_tun}:{p['target']}")
                nat_down.append(f"iptables -t nat -D PREROUTING -p {pr} --dport {p['bind']} -j DNAT --to-destination {remote_tun}:{p['target']} 2>/dev/null || true")
        nat_up.append(f"iptables -t nat -C POSTROUTING -o {ifname} -j MASQUERADE 2>/dev/null || iptables -t nat -A POSTROUTING -o {ifname} -j MASQUERADE")
        nat_down.append(f"iptables -t nat -D POSTROUTING -o {ifname} -j MASQUERADE 2>/dev/null || true")

    up_script.write_text(f"""#!/usr/bin/env bash
set -e
systemctl is-active --quiet strongswan-starter || ipsec status >/dev/null || systemctl start strongswan-starter
ipsec rereadsecrets
ipsec update
timeout 25 ipsec up kerov-{name}
ipsec status kerov-{name} | grep -q 'INSTALLED'
ip link del {ifname} 2>/dev/null || true
ip link add {ifname} type gretap local {local_pub} remote {remote_pub} ttl 255
ip link set {ifname} mtu {mtu} up
ip addr add {local_tun}/30 dev {ifname}
{chr(10).join(nat_up)}
""", encoding="utf-8")
    down_script.write_text(f"""#!/usr/bin/env bash
{chr(10).join(nat_down)}
ip link del {ifname} 2>/dev/null || true
ipsec down kerov-{name} 2>/dev/null || true
""", encoding="utf-8")
    os.chmod(up_script, 0o755)
    os.chmod(down_script, 0o755)

    svc = f"kerov-l2-{name}"
    write_systemd(svc, f"GRE-IPsec L2 ({name})", str(up_script), exec_stop=str(down_script), oneshot=True, check=True,
                  service_lines=("Restart=on-failure","RestartSec=20","TimeoutStartSec=55"), defer_start=True)
    save_meta({
        "name": name, "engine": "gretap-ipsec", "direction": "direct",
        "transport": "gretap-l2/ikev2", "role": role,
        "service": svc, "config": str(up_script), "interface": ifname,
        "endpoint": f"{remote_pub} ({local_tun}<->{remote_tun})",
        "sync_link": sync_link or encode_link("kerov", cfg),
    })
    return svc


@managed_write
def deploy_kerov_udp(cfg: dict, side: str, sync_link: str = ""):
    """Direct Special UDP Tunnel: udp2raw (FakeTCP) + WireGuard"""
    name = cfg["name"]
    role = "client" if side == "iran" else "server"
    wg_if = deployed_device(name,"kwg","kerov-udp")
    u2r_port = cfg["tunnel_port"]
    wg_local_port = cfg["wg_port"]
    out_dir = KEROV_ETC / "udp"
    out_dir.mkdir(parents=True, exist_ok=True)

    wg_conf = Path(f"/etc/wireguard/{wg_if}.conf")
    wg_conf.parent.mkdir(parents=True, exist_ok=True)

    if side == "iran":
        wg_ip, peer_ip = cfg["iran_wg_ip"], cfg["foreign_wg_ip"]
        priv_key, peer_pub = cfg["iran_priv"], cfg["foreign_pub"]
        u2r_conf_lines = ["-c", f"-l 127.0.0.1:{wg_local_port}", f"-r {cfg['foreign_ip']}:{u2r_port}"]
        wg_text = f"""[Interface]
PrivateKey = {priv_key}
Address = {wg_ip}/30
MTU = {cfg.get('mtu', 1280)}
Table = off

[Peer]
PublicKey = {peer_pub}
Endpoint = 127.0.0.1:{wg_local_port}
AllowedIPs = {peer_ip}/32
PersistentKeepalive = 15
"""
    else:
        wg_ip, peer_ip = cfg["foreign_wg_ip"], cfg["iran_wg_ip"]
        priv_key, peer_pub = cfg["foreign_priv"], cfg["iran_pub"]
        u2r_conf_lines = ["-s", f"-l 0.0.0.0:{u2r_port}", f"-r 127.0.0.1:{wg_local_port}"]
        wg_text = f"""[Interface]
PrivateKey = {priv_key}
ListenPort = {wg_local_port}
Address = {wg_ip}/30
MTU = {cfg.get('mtu', 1280)}
Table = off

[Peer]
PublicKey = {peer_pub}
AllowedIPs = {peer_ip}/32
"""

    replace_secret(wg_conf, wg_text)

    u2r_conf = out_dir / f"{name}-udp2raw.conf"
    u2r_conf_lines += [f"-k {cfg['psk']}", "--raw-mode faketcp", "-a", "--cipher-mode aes128cbc", "--auth-mode hmac_sha1"]
    replace_secret(u2r_conf, "\n".join(u2r_conf_lines) + "\n")
    u2r_cmd = f"{BINS['udp2raw']} --conf-file {u2r_conf}"

    runner = out_dir / f"{name}-run.sh"
    stopper = out_dir / f"{name}-stop.sh"

    nat_up, nat_down = [], []
    if side == "iran":
        for p in cfg.get("ports", []):
            for pr in (["tcp", "udp"] if p["proto"] == "both" else [p["proto"]]):
                nat_up.append(f"iptables -t nat -C PREROUTING -p {pr} --dport {p['bind']} -j DNAT --to-destination {cfg['foreign_wg_ip']}:{p['target']} 2>/dev/null || iptables -t nat -A PREROUTING -p {pr} --dport {p['bind']} -j DNAT --to-destination {cfg['foreign_wg_ip']}:{p['target']}")
                nat_down.append(f"iptables -t nat -D PREROUTING -p {pr} --dport {p['bind']} -j DNAT --to-destination {cfg['foreign_wg_ip']}:{p['target']} 2>/dev/null || true")
        nat_up.append(f"iptables -t nat -C POSTROUTING -o {wg_if} -j MASQUERADE 2>/dev/null || iptables -t nat -A POSTROUTING -o {wg_if} -j MASQUERADE")
        nat_down.append(f"iptables -t nat -D POSTROUTING -o {wg_if} -j MASQUERADE 2>/dev/null || true")

    runner.write_text(f"""#!/usr/bin/env bash
set -e
wg-quick down {wg_if} 2>/dev/null || true
wg-quick up {wg_if}
{chr(10).join(nat_up)}
exec {u2r_cmd}
""", encoding="utf-8")
    stopper.write_text(f"""#!/usr/bin/env bash
{chr(10).join(nat_down)}
wg-quick down {wg_if} 2>/dev/null || true
""", encoding="utf-8")
    os.chmod(runner, 0o755)
    os.chmod(stopper, 0o755)

    svc = f"kerov-udp-{name}"
    write_systemd(svc, f"Kerov-UDP FakeTCP+WG ({name})", str(runner), exec_stop=str(stopper), check=True)
    save_meta({
        "name": name, "engine": "kerov-udp", "direction": "direct",
        "transport": "faketcp+wireguard", "role": role,
        "service": svc, "config": str(wg_conf), "interface": wg_if,
        "endpoint": f"{cfg['foreign_ip']}:{u2r_port}",
        "sync_link": sync_link or encode_link("kerov", cfg),
    })
    return svc


# ==============================================================================
#  CREATE TUNNEL WIZARD
# ==============================================================================

def _select_transport(label, options, default):
    numbered = {str(index): option for index, option in enumerate(options, 1)}
    console.print(_cli_rule(_section_title(label.upper()), style=DIVIDER, align="left"))
    table = _cli_table(box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}")
    table.add_column("#", style=f"bold {ACCENT}", width=4, justify="right")
    table.add_column("Option", style="bold white")
    for number, option in numbered.items():
        table.add_row(number, option)
    console.print(table)
    number = str(options.index(default) + 1)
    _option_help.clear()
    _option_help.update({n:(n,item,label) for n,item in numbered.items()})
    console.print(Text("@ Arrow picker   ? Help",style=MUTED))
    selected = Prompt.ask(f"Select {label} [1-{len(options)}]", console=console,
                          choices=[*numbered, *options], default=number, show_choices=False)
    return numbered.get(selected, selected)


def wizard_icmp(name, iran_ip, foreign_ip):
    return {
        "name": name, "engine": "icmp", "direction": "direct", "transport": "icmp",
        "iran_ip": iran_ip, "foreign_ip": foreign_ip,
        "socks_port": IntPrompt.ask("Local SOCKS5 port on Iran", default=1010),
        "api_port": IntPrompt.ask("Local ICMP Tunnel API port on both hosts", default=1080),
        "key": 10000000 + secrets.randbelow(90000000), "psk": secrets.token_hex(16),
    }


def _added_port(cfg, field):
    port = int(cfg[field])
    if not 1 <= port <= 65535:
        raise ValueError(f"Invalid {field}. Use 1-65535.")
    return port


def _added_ipv4(value):
    ip = ipaddress.IPv4Address(value)
    if ip.is_unspecified or ip.is_multicast:
        raise ValueError("Enter a unicast IPv4 address.")
    return str(ip)


def _added_secret(value, length):
    if not isinstance(value, str) or not re.fullmatch(rf"[0-9a-f]{{{length}}}", value):
        raise ValueError("Invalid shared key in the tunnel configuration.")
    return value


def _added_engine_plan(cfg, side):
    _validate_cfg(cfg)
    if cfg["engine"] != "icmp" or cfg["direction"] != "direct" or side not in ("iran", "foreign"):
        raise ValueError("Invalid ICMP engine, direction or server role.")
    transport = cfg["transport"]
    _added_ipv4(cfg["iran_ip"])
    foreign_ip = _added_ipv4(cfg["foreign_ip"])
    role = "server" if side == "foreign" else "client"
    rules = []
    listeners = []
    socks_port = _added_port(cfg, "socks_port")
    if transport != "icmp":
        raise ValueError("Invalid ICMP transport.")
    api = _added_port(cfg, "api_port")
    if api == socks_port:
        raise ValueError("The ICMP Tunnel API and SOCKS5 ports must differ.")
    key = int(cfg["key"])
    if not 10000000 <= key <= 99999999:
        raise ValueError("Invalid ICMP shared ID.")
    endpoint = f"{foreign_ip} (ICMP)"
    config = {
        "type": role, "listen_port_socks": str(socks_port), "server": foreign_ip if role == "client" else "",
        "timeout": 20, "block_country": "", "dns": "8.8.8.8", "key": key, "api_port": str(api),
        "encrypt_data": True, "encrypt_data_key": _added_secret(cfg["psk"], 32),
    }
    listeners.append(("tcp", api))
    if role == "client":
        listeners.append(("tcp", socks_port))
    rules.extend((family, kind, "! -i lo", port) for family in ("iptables", "ip6tables") for kind, port in listeners)
    return role, "icmp", "-config", "json", json.dumps(config, indent=2), endpoint, listeners, rules


def _added_firewall(service, rules):
    lines = []
    for tool, protocol, match, port in rules:
        binary = shutil.which(tool)
        if not binary:
            raise RuntimeError(f"{tool} is required for this engine's inbound port restrictions.")
        rule = " ".join(part for part in (
            f"-p {protocol}", match, f"--dport {port}", f"-m comment --comment {service} -j DROP"
        ) if part)
        lines.append(f"ExecStartPre=+{binary} -w 5 -I INPUT 1 {rule}")
        lines.append(f"ExecStopPost=-+{binary} -w 5 -D INPUT {rule}")
    return lines


def _listening_ports(protocol):
    rows = run_cmd(["ss", "-H", "-l", "-n", "-t" if protocol == "tcp" else "-u"], check=True, timeout=5)
    ports = set()
    for line in rows.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 5:
            number = fields[-2].rsplit(":", 1)[-1]
            if number.isdecimal():
                ports.add(int(number))
    return ports


def _check_added_listeners(listeners):
    for protocol in ("tcp", "udp"):
        required = {port for kind, port in listeners if kind == protocol}
        if not required:
            continue
        collisions = required & _listening_ports(protocol)
        if collisions:
            port = min(collisions)
            raise ValueError(f"{protocol.upper()} port {port} is already in use on this server.")


def _write_private(path, content):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as target:
        target.write(content)
        target.write("\n")


def deploy_added_engine(cfg, side, sync_link, *, benchmark_directory=None):
    role, core, flag, ext, contents, endpoint, listeners, rules = _added_engine_plan(cfg, side)
    engine, name = cfg["engine"], cfg["name"]
    binary = BINS[core]
    if platform.machine() not in ("x86_64", "amd64"):
        raise RuntimeError("This core requires Linux amd64.")
    if not os.access(binary, os.X_OK):
        hint = " Use --icmp-core with an authorized amd64 binary for offline installation." if engine == "icmp" else ""
        raise FileNotFoundError(f"Core missing or not executable: {binary}.{hint}")
    if engine == "icmp" and run_cmd(["sysctl", "-n", "net.ipv4.icmp_echo_ignore_all"], check=True).stdout.strip() != "1":
        raise RuntimeError("ICMP Tunnel requires net.ipv4.icmp_echo_ignore_all=1 as documented by its installer.")
    transport = cfg["transport"]
    service = f"kerov-{engine}-{name}"
    managed_directory = KEROV_ETC / engine
    directory = managed_directory if benchmark_directory is None else benchmark_directory
    runtime_directory = BENCH_RUNTIME_DIR if benchmark_directory is not None else None
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    KEROV_ETC.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.{ext}"
    unit = (runtime_directory or SYSTEMD_DIR) / f"{service}.service"
    metadata = META_DIR / f"{name}.json"
    service_lines = ["UMask=0077", *_added_firewall(service, rules)]
    if runtime_directory is not None:
        service_lines.extend(("Restart=no", "RuntimeMaxSec=360", "TimeoutStopSec=5"))
    if engine == "icmp":
        service_lines.extend(["CapabilityBoundingSet=CAP_NET_RAW", "NoNewPrivileges=yes"])
    with (KEROV_ETC / ".deploy-added.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if any(p.exists() for p in (metadata, path, unit)):
            raise ValueError(f"Name '{name}' is already in use. Choose another name on both servers.")
        if engine == "icmp":
            existing_icmp = any(managed_directory.glob("*.json"))
            active_benchmark = any(
                run_cmd(["systemctl", "is-active", "--quiet", unit.name]).returncode == 0
                for unit in BENCH_RUNTIME_DIR.glob("kerov-icmp-bench-*.service")
            )
            active_upstream = runtime_directory is not None and any(
                run_cmd(["systemctl", "is-active", "--quiet", f"icmptunnel-{mode}.service"]).returncode == 0
                for mode in ("server", "client")
            )
            if active_benchmark or active_upstream:
                raise ValueError("An ICMP receiver is already in use.")
            if existing_icmp:
                raise ValueError("An ICMP tunnel is already configured. Use Benchmark Managed Tunnel.")
        _check_added_listeners(listeners)
        try:
            _write_private(path, contents)
            command = f"{binary} {flag} {path}"
            write_systemd(service, f"{engine} {role} ({name})", command,
                          check=True, service_lines=service_lines, exec_type=True, runtime_directory=runtime_directory)
            time.sleep(0.7)
            if run_cmd(["systemctl", "is-active", service]).stdout.strip() != "active":
                raise RuntimeError("The core exited during startup.")
            if runtime_directory is None:
                META_DIR.mkdir(parents=True, exist_ok=True)
                _write_private(metadata, json.dumps({
                    "name": name, "engine": engine, "direction": cfg["direction"],
                    "transport": transport, "role": role, "service": service, "config": str(path),
                    "endpoint": endpoint, "sync_link": sync_link,
                }, indent=2))
        except (Exception, KeyboardInterrupt) as error:
            logs = ""
            if unit.exists():
                action = ["disable", "--now"] if runtime_directory is None else ["stop"]
                run_cmd(["systemctl", *action, service])
                logs = run_cmd(["journalctl", "-u", service, "-n", "6", "--no-pager", "-o", "cat"]).stdout.strip()
                unit.unlink(missing_ok=True)
                run_cmd(["systemctl", "daemon-reload"])
            path.unlink(missing_ok=True)
            if runtime_directory is None:
                metadata.unlink(missing_ok=True)
            if logs and not isinstance(error, KeyboardInterrupt):
                raise RuntimeError(f"{error}. Last core messages: {_bench_log_excerpt(logs, cfg)}") from error
            raise
    return service


CTUNNEL_STATE = Path("/etc/ctunnel")
CTUNNEL_HELPER = Path("/usr/local/lib/ctunnel/ctunnel-kernel")
CTUNNEL_L4 = ("tcp", "tcpmux", "pck", "ws", "wsmux", "wss", "wssmux", "udp", "udpmux", "game-kcp")
CTUNNEL_FRP = ("6to4", "ipip", "gre", "xgre", "xgre-ip")
CTUNNEL_BALANCE_FRP = tuple("frp+" + method for method in CTUNNEL_FRP)
CTUNNEL_CRYPTO = ("wg-stealth", "rudp-fec", "faketcp", "icmp", "stealth-tcp", "stealth-ws",
                  "game-udp", "game-fec", "game-dup", "game-dtls")
CTUNNEL_REVERSE = CTUNNEL_FRP + CTUNNEL_CRYPTO + CTUNNEL_L4
CTUNNEL_DIRECT = CTUNNEL_REVERSE + ("ip6gre", "eoip", "vxlan")


def _ctunnel_ready():
    return (os.access(BINS["ctunnel"], os.X_OK) and os.access(BINS["ctunnel-engine"], os.X_OK)
            and os.access(CTUNNEL_HELPER, os.X_OK))


def _ctunnel_state():
    path = CTUNNEL_STATE / "state.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _ctunnel_native_name(name, side):
    prefix = "ir" if side == "iran" else "kh"
    return f"{prefix}-k{hashlib.sha256(name.encode('ascii')).hexdigest()[:6]}"


def _ctunnel_service(native_name):
    units = (f"ctunnel-engine@{native_name}.service", f"ctunnel@{native_name}.service")
    for unit in units:
        if run_cmd(["systemctl", "is-active", "--quiet", unit]).returncode == 0:
            return unit
    for unit in units:
        if run_cmd(["systemctl", "is-enabled", "--quiet", unit]).returncode == 0:
            return unit
    return units[0]


def _ctunnel_options(direction):
    if direction == "direct":
        return CTUNNEL_DIRECT
    if direction == "reverse":
        return CTUNNEL_REVERSE
    raise ValueError("Invalid C-Tunnel direction.")


def wizard_ctunnel(name, iran_ip, foreign_ip, direction, *, transport=None):
    choices = _ctunnel_options(direction)
    method = transport or _select_transport(f"C-Tunnel {direction.title()} Transport", choices, "tcp")
    v6 = method == "ip6gre"
    for side, ip in (("Iran", iran_ip), ("Foreign", foreign_ip)):
        while not _valid_ip(ip) or ipaddress.ip_address(ip).version != (6 if v6 else 4):
            ip = Prompt.ask(f"{side} Underlay IPv{6 if v6 else 4}").strip()
        if side == "Iran":
            iran_ip = ip
        else:
            foreign_ip = ip
    used_indexes = {t["index"] for t in (_ctunnel_state().get("tunnels") or [])}
    available = [index for index in range(1, 251) if index not in used_indexes]
    if not available:
        raise ValueError("No C-Tunnel subnet indexes are free on this server.")
    index = IntPrompt.ask("C-Tunnel Subnet Index (1-250)", default=secrets.choice(available))
    profile = Prompt.ask("Performance Profile", choices=["auto", "eco", "turbo", "hyper"], default="auto")
    port_default = 24000 + index
    port = 0
    if method != "icmp":
        required = method in CTUNNEL_L4 or method in CTUNNEL_CRYPTO or method == "vxlan"
        carrier = method in CTUNNEL_FRP and (direction == "reverse" or profile in ("turbo", "hyper"))
        if required or carrier or method in CTUNNEL_FRP:
            port = IntPrompt.ask("Transport Port (0 = native default / raw)", default=port_default if required or carrier else 0)
    cfg = {"name": name, "engine": "ctunnel", "direction": direction, "transport": method,
           "iran_ip": iran_ip, "foreign_ip": foreign_ip, "token": secrets.token_hex(32),
           "ct_index": index, "ct_port": port, "ct_profile": profile,
           "ports": ask_port_mappings(default_443=False, protocols=("both",) if method in CTUNNEL_L4 else ("tcp",))}
    if method in ("gre", "ip6gre", "xgre", "xgre-ip"):
        cfg["ct_lanes"] = IntPrompt.ask("ECMP Lanes", default=4 if method in ("xgre", "xgre-ip") else 1)
    if method.startswith("ws") or method == "stealth-ws":
        cfg["ct_sni"] = Prompt.ask("TLS / WebSocket Host (optional)", default="")
    if method not in CTUNNEL_L4:
        cfg["ct_mtu"] = IntPrompt.ask("Tunnel MTU (0 = native default)", default=0)
    if Confirm.ask("Configure advanced C-Tunnel settings?", default=False):
        if method not in CTUNNEL_L4:
            cfg["ct_iran_tun"] = Prompt.ask("Iran Tunnel IPv4", default=f"10.77.{index}.1").strip()
            cfg["ct_foreign_tun"] = Prompt.ask("Foreign Tunnel IPv4", default=f"10.77.{index}.2").strip()
        if method in CTUNNEL_CRYPTO:
            cfg["ct_padding"] = IntPrompt.ask("Packet Padding (0 = native default)", default=0)
        if method == "eoip":
            cfg["ct_tunnel_id"] = IntPrompt.ask("EoIP Tunnel ID", default=100 + index)
        if method == "vxlan":
            cfg["ct_vni"] = IntPrompt.ask("VXLAN VNI (0 = derive from tunnel key)", default=0)
        cfg["ct_rate"] = IntPrompt.ask("Rate Limit (Mbps, 0 = unlimited)", default=0)
        cfg["ct_quota"] = IntPrompt.ask("Traffic Quota (GiB, 0 = unlimited)", default=0)
        alternatives = [m for m in choices if m != method and (m in CTUNNEL_L4) == (method in CTUNNEL_L4)
                        and (m == "ip6gre") == v6]
        if alternatives:
            cfg["ct_backup"] = Prompt.ask("Backup Transport", choices=["off", *alternatives], default="off")
            if cfg["ct_backup"] != "off":
                cfg["ct_backup_port"] = IntPrompt.ask("Backup Port (0 = native default)", default=0)
    return cfg


def _ctunnel_payload(cfg, side):
    _validate_cfg(cfg)
    name, transport, direction = cfg["name"], cfg["transport"], cfg["direction"]
    choices = _ctunnel_options(direction)
    if transport not in choices:
        raise ValueError(f"C-Tunnel {transport} does not support {direction} in this release.")
    if side not in ("iran", "foreign"):
        raise ValueError("Invalid C-Tunnel side.")
    expected = 6 if transport == "ip6gre" else 4
    addresses = [ipaddress.ip_address(cfg[f"{host}_ip"]) for host in ("iran", "foreign")]
    if any(ip.version != expected or ip.is_unspecified or ip.is_multicast or ip.is_loopback for ip in addresses):
        raise ValueError(f"C-Tunnel {transport} needs unicast IPv{expected} underlay addresses.")
    local, remote = addresses if side == "iran" else addresses[::-1]
    index, port = int(cfg["ct_index"]), int(cfg.get("ct_port", 0))
    if not 1 <= index <= 250 or not 0 <= port <= 65535:
        raise ValueError("C-Tunnel index or port out of range.")
    token = _added_secret(cfg["token"], 64)
    forwards = cfg.get("ports") or []
    protocols = ("tcp", "both") if transport in CTUNNEL_L4 else ("tcp",)
    if any(p["proto"] not in protocols for p in forwards):
        raise ValueError("C-Tunnel Layer 4 opens TCP and UDP together. Use a combined forward.")
    if len({p["bind"] for p in forwards}) != len(forwards):
        raise ValueError("Use each C-Tunnel forwarding port only once.")
    if cfg.get("ct_backup", "off") != "off":
        backup = cfg["ct_backup"]
        if (backup not in choices or backup == transport or (backup in CTUNNEL_L4) != (transport in CTUNNEL_L4)
                or (backup == "ip6gre") != (transport == "ip6gre")):
            raise ValueError("Invalid C-Tunnel backup transport.")
    else:
        backup = ""
    peer = "foreign" if side == "iran" else "iran"
    tun_local = cfg.get(f"ct_{side}_tun", "")
    tun_remote = cfg.get(f"ct_{peer}_tun", "")
    for value in (tun_local, tun_remote):
        if value:
            _added_ipv4(value)
    tunnel_id = int(cfg.get("ct_tunnel_id", 0))
    vni = int(cfg.get("ct_vni", 0))
    if not 0 <= tunnel_id <= 65535 or not 0 <= vni <= 16777215:
        raise ValueError("C-Tunnel Tunnel ID or VNI out of range.")
    return dict(name=_ctunnel_native_name(name, side), role="iran" if side == "iran" else "kharej",
                index=index, method=transport, local_ip=str(local), remote_ip=str(remote), port=port, token=token,
                reverse=direction == "reverse", direct_l4=direction == "direct" and transport in CTUNNEL_L4,
                profile=cfg.get("ct_profile", "auto"), lanes=int(cfg.get("ct_lanes", 0)),
                mtu=int(cfg.get("ct_mtu", 0)), sni=cfg.get("ct_sni", ""),
                tun_local4=tun_local, tun_remote4=tun_remote, tunnel_id=tunnel_id, vni=vni,
                padding=int(cfg.get("ct_padding", 0)),
                rate_mbps=int(cfg.get("ct_rate", 0)), quota_gb=int(cfg.get("ct_quota", 0)),
                backup_method=backup, backup_port=int(cfg.get("ct_backup_port", 0)),
                ports=[f"{p['bind']}={p['target']}" for p in forwards] if side == "iran" else [])


def _ctunnel_forward_dropin(native_name):
    return SYSTEMD_DIR / f"ctunnel-engine@{native_name}.service.d" / "60-kerov-group-forward.conf"


def _remove_ctunnel_native(native_name):
    if not re.fullmatch(r"(?:ir|kh)-k[a-f0-9]{6}", native_name):
        raise ValueError("Invalid Kerov C-Tunnel instance.")
    units = (f"ctunnel-engine@{native_name}.service", f"ctunnel@{native_name}.service")
    for unit in units:
        run_cmd(["systemctl", "disable", "--now", unit])
    if any(run_cmd(["systemctl", "is-active", "--quiet", unit]).returncode == 0 for unit in units):
        raise RuntimeError("C-Tunnel instance could not be stopped.")
    env_path = CTUNNEL_STATE / "tunnels" / f"{native_name}.env"
    if env_path.exists():
        run_cmd([str(CTUNNEL_HELPER), "down", native_name], check=True)
    state = _ctunnel_state()
    entries = state.get("tunnels") or []
    if any(row.get("name") == native_name for row in entries):
        state["tunnels"] = [row for row in entries if row.get("name") != native_name]
        _write_private_json(CTUNNEL_STATE / "state.json", state)
    env_path.unlink(missing_ok=True)
    dropin = _ctunnel_forward_dropin(native_name)
    if dropin.exists():
        dropin.unlink()
        if not any(dropin.parent.iterdir()):
            dropin.parent.rmdir()
        run_cmd(["systemctl", "daemon-reload"])


def _write_private_json(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as stage:
        pending = Path(stage.name)
        try:
            json.dump(data, stage, indent=2)
            stage.flush()
            os.replace(pending, path)
        finally:
            pending.unlink(missing_ok=True)


def deploy_ctunnel(cfg, side, link, *, update=False):
    if not _ctunnel_ready():
        raise RuntimeError("C-Tunnel core missing. Rerun kerov-install.sh with GitHub access.")
    native = _ctunnel_payload(cfg, side)
    name = cfg["name"]
    native_name = native["name"]
    config_path = KEROV_ETC / "ctunnel" / f"{name}.json"
    meta_path = META_DIR / f"{name}.json"
    KEROV_ETC.mkdir(parents=True, exist_ok=True)
    with (KEROV_ETC / ".ctunnel.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not update and (meta_path.exists() or config_path.exists()
                or any(row.get("name") == native_name for row in (_ctunnel_state().get("tunnels") or []))):
            raise ValueError("Choose a new C-Tunnel instance name.")
        dropin = _ctunnel_forward_dropin(native_name)
        created_filter = False
        try:
            if side == "iran" and cfg.get("group_member") and not dropin.exists():
                from kerov_balance_auto import service_firewall
                if cfg["transport"] not in CTUNNEL_L4:
                    raise ValueError("Group forwarding is only supported for C-Tunnel Layer 4.")
                lines = service_firewall(cfg, side)
                dropin.parent.mkdir(parents=True, exist_ok=True)
                _write_private(dropin, "[Service]\n" + "\n".join(lines))
                created_filter = True
                run_cmd(["systemctl", "daemon-reload"], check=True)
            raw = base64.urlsafe_b64encode(json.dumps(native, separators=(",", ":")).encode()).decode().rstrip("=")
            result = run_cmd([BINS["ctunnel"], "apply-link", "ctunnel://" + raw])
            if result.returncode:
                raise RuntimeError(result.stderr.strip() or "C-Tunnel could not apply the configuration.")
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            if not update and any(row.get("name") == native_name for row in (_ctunnel_state().get("tunnels") or [])):
                _remove_ctunnel_native(native_name)
            if created_filter and dropin.exists():
                dropin.unlink()
                run_cmd(["systemctl", "daemon-reload"])
            raise
        if (SYSTEMD_DIR / "ctunnel-agent.service").is_file():
            agent = run_cmd(["systemctl", "enable", "--now", "ctunnel-agent.service"])
            if agent.returncode:
                console.print(Text("C-Tunnel agent failed to start. Automatic profiles, quotas and failover need the agent.", style=WARN_C))
        service = _ctunnel_service(native_name)
        try:
            _write_private_json(config_path, cfg)
            _write_private_json(meta_path, {
                "name": name, "role": side, "engine": "ctunnel", "direction": cfg["direction"],
                "transport": cfg["transport"], "config": str(config_path), "service": service,
                "native_name": native_name, "endpoint": native["remote_ip"], "sync_link": link,
            })
        except OSError:
            if not update:
                _remove_ctunnel_native(native_name)
                config_path.unlink(missing_ok=True)
            raise
    return service


def create_tunnel_menu():
    render_header()
    _print_cli_options("CREATE TUNNEL / SERVER ROLE", (
        ("1", "Iran Server", "Create a tunnel and generate a sync link"),
        ("2", "Foreign Server", "Apply a kerov:// link"),
        ("3", "Tailscale", "Connect to a Tailnet or create a TCP/UDP forward"),
        ("4", "Overal-Tun Smart Tunnel", "Run the upstream advisor and apply its recommended transport"),
        ("0", "Back", ""),
    ))
    side_choice = Prompt.ask("Server role", choices=["0", "1", "2", "3", "4"], default="0")
    if side_choice == "0":
        return
    if side_choice == "3":
        from kerov_tailscale import cli_menu
        cli_menu()
        return

    if side_choice == "4":
        from kerov_overal_smart import smart_menu
        try:
            smart_menu()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            console.print(Text(operation_error(error), style=BAD_C))
        pause()
        return

    if side_choice == "2":
        link = read_sync_link("Paste kerov:// link from Iran server:")
        if not link:
            return
        try:
            cfg = decode_link(link, "kerov")
            if not isinstance(cfg, dict):
                raise ValueError("Expected a configuration object.")
        except Exception as e:
            console.print(f"\n[bold red]✗ Invalid sync link:[/] {e}")
            console.print("[dim]Make sure you copied the complete kerov://... string without missing characters.[/]")
            pause()
            return

        missing = [k for k in ("name", "engine", "direction", "transport") if k not in cfg]
        if missing:
            console.print(f"[bold red]✗ Sync link is missing fields:[/] {', '.join(missing)}")
            pause()
            return
        try:
            if cfg["engine"] == RETIRED_PRIVATE_IP_ENGINE:
                raise ValueError("Standalone Private IP tunnels are retired.")
            if cfg.get("balance_local"):
                raise ValueError("Use option 11 to pair automatic balancing routes.")
            _validate_cfg(cfg)
            if isinstance(cfg["engine"], str) and cfg["engine"] in REMOVED_ENGINES:
                raise ValueError("This sync link uses an engine removed from this release.")
            if cfg["engine"] not in ADDED_ENGINES:
                _protect_instance_name(cfg["name"])
            if any(not isinstance(cfg[k], str) for k in ("engine", "direction", "transport")):
                raise ValueError("Engine, direction and transport must be strings.")
        except (ValueError, TypeError, KeyError, RuntimeError, OSError, subprocess.CalledProcessError) as e:
            console.print(f"[bold red]✗ Sync setup failed:[/] {e}")
            pause()
            return
        eng = cfg["engine"]
        if eng not in ADDED_ENGINES and not cfg.get("foreign_ip"):
            cfg["foreign_ip"] = get_public_ip()
        console.print(_cli_panel(
            f"[cyan]Name:[/] {cfg['name']}   [cyan]Engine:[/] {eng}   [cyan]Direction:[/] {cfg['direction'].upper()}\n"
            f"[cyan]Transport:[/] {cfg['transport']}   [cyan]Iran IP:[/] {cfg.get('iran_ip') or cfg.get('iran_tun_ip', '-')}",
            title="[bold green]DECODED SYNC PAYLOAD[/]", border_style="green", box=box.ROUNDED
        ))
        if not preview_config(cfg,"foreign"):
            return
        clean_link = encode_link("kerov", cfg)
        try:
            with console.status("[bold cyan]Auto-configuring Foreign server & starting service...[/]"):
                if eng == "brokennode":
                    svc = deploy_brokennode(cfg, "foreign", clean_link)
                elif eng == "dagger":
                    svc = deploy_dagger(cfg, "foreign", clean_link)
                elif eng == "backhaul":
                    svc = deploy_backhaul(cfg, "foreign", clean_link)
                elif eng == "paqet":
                    svc = deploy_paqet(cfg, "foreign", clean_link)
                elif eng == "gretap-ipsec":
                    svc = deploy_gretap_ipsec(cfg, "foreign", clean_link)
                elif eng == "kerov-udp":
                    svc = deploy_kerov_udp(cfg, "foreign", clean_link)
                elif eng == "ctunnel":
                    svc = deploy_ctunnel(cfg, "foreign", clean_link)
                elif eng == "rakhsh":
                    from kerov_rakhsh import deploy
                    svc = deploy(cfg, "foreign", clean_link)
                elif eng == "overal":
                    from kerov_overal import deploy
                    svc = deploy(cfg, "foreign", clean_link)
                elif eng in ADDED_ENGINES:
                    svc = deploy_added_engine(cfg, "foreign", clean_link)
                else:
                    console.print(f"[red]Unknown engine: {eng}[/]")
                    pause()
                    return
                time.sleep(1.5)
            st = run_cmd(["systemctl", "is-active", svc]).stdout.strip()
            color = "green" if st == "active" else "red"
            label = _instance_status(eng, st)
            console.print(f"\n[bold {color}]● Tunnel '{cfg['name']}' deployed on Foreign server — Status: {label}[/]")
            if st != "active":
                logs = run_cmd(["journalctl", "-u", svc, "-n", "8", "--no-pager"]).stdout
                console.print(_cli_panel(logs or "(no logs)", title="[red]Recent Service Logs[/]", border_style="red"))
        except (ValueError, TypeError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as error:
            console.print(Text(f"Deployment failed: {operation_error(error)}", style=BAD_C))
        pause()
        return

    _print_cli_options("CREATE TUNNEL / DIRECTION", (
        ("1", "Reverse", "Iran listens · Foreign connects"),
        ("2", "Direct", "Foreign listens · Iran connects"),
        ("0", "Back", ""),
    ))
    dir_choice = Prompt.ask("[bold cyan]kerov > Direction[/]", choices=["0", "1", "2"], default="1")
    if dir_choice == "0":
        return

    iran_ip = ""
    while not _valid_ip(iran_ip):
        iran_ip = Prompt.ask("Iran Server Public IP", default=get_public_ip()).strip()
        if not _valid_ip(iran_ip):
            console.print("[red]Invalid IP address.[/]")
    name = Prompt.ask("Tunnel Instance Name", default=f"tun{secrets.randbelow(900)+100}").strip()
    name = ("".join(c for c in name if c.isascii() and (c.isalnum() or c in "-_")) or "main")[:32]

    try:
        _protect_instance_name(name)
        result = _iran_engine_flow(dir_choice, name, iran_ip)
        if result is None:
            return
        svc, sync_link = result
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled.[/]")
        pause()
        return
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as error:
        console.print(Text(f"Deployment failed: {operation_error(error)}", style=BAD_C))
        pause()
        return

    time.sleep(1.5)
    st = run_cmd(["systemctl", "is-active", svc]).stdout.strip()
    color = "green" if st == "active" else "red"
    label = _instance_status(decode_link(sync_link, "kerov")["engine"], st)
    console.print(f"\n[bold {color}]● Iran Tunnel '{name}' Configured![/]  Service: [cyan]{svc}[/]  Status: [bold]{label}[/]")
    if st != "active":
        logs = run_cmd(["journalctl", "-u", svc, "-n", "8", "--no-pager"]).stdout
        console.print(_cli_panel(logs or "(no logs)", title="[red]Recent Service Logs[/]", border_style="red"))
    print_copyable_link(
        "AUTO-SYNC LINK READY",
        sync_link,
        "Copy this exact single line and paste it on your FOREIGN server (Create Tunnel -> Option 2). (Also saved in Manage Tunnels -> Show Sync Link)"
    )
    pause()


def allocate_local_tunnel_ports(cfg, *, remap=False, reserved_ports=()):
    """Reserve separate socket ports for a new entry-side instance."""
    import kerov_balance as balance

    engine, transport = cfg["engine"], cfg["transport"]
    mappings = balance.tunnel_forwards(
        {"engine":engine, "role":"iran" if engine in ("ctunnel", "rakhsh", "overal") else
         "server" if cfg["direction"] == "reverse" else "client"}, cfg)
    if not mappings and engine not in ("dagger", "backhaul", "brokennode", "ctunnel"):
        return []
    carrier_key = "ct_port" if engine == "ctunnel" else "tunnel_port"
    carrier = cfg.get(carrier_key)
    slots = []
    if cfg["direction"] == "reverse" and carrier and transport != "spoof" and not cfg.get("overal_shared"):
        # Some cores use both protocols internally. Check the actual ports
        # conservatively rather than taking down an existing listener.
        slots.append((cfg, carrier_key, ("tcp", "udp"), "carrier"))
    if mappings:
        slots.extend((m, "bind", balance.mapping_protocols(m), "forward") for m in cfg["ports"])
    reserved = {(protocol, mapping["bind"]) for row in balance.catalog() if row["name"] != cfg.get("name")
                for mapping in row["ports"] for protocol in balance.mapping_protocols(mapping)}
    reserved.update((protocol, number) for number in reserved_ports for protocol in ("tcp", "udp"))
    for metadata in META_DIR.glob("*.json"):
        try:
            tunnel = json.loads(metadata.read_text())
            if tunnel.get("name") == cfg.get("name") or tunnel["direction"] != "reverse":
                continue
            if tunnel["role"] not in ("server", "iran"):
                continue
            saved = _validate_cfg(decode_link(tunnel["sync_link"], "kerov"))
            value = saved.get("tunnel_port") or saved.get("ct_port")
            if value:
                reserved.update((protocol, value) for protocol in ("tcp", "udp"))
        except (KeyError, ValueError, TypeError, AttributeError, OSError, zlib.error):
            continue
    for protocol in ("tcp", "udp"):
        reserved.update((protocol, number) for number in _listening_ports(protocol))
    changes = []
    for item, key, protocols, label in slots:
        old = item[key]
        def free(number):
            return all((protocol, number) not in reserved for protocol in protocols)
        number = old
        if not free(old):
            if not remap:
                raise ValueError(f"Local {label} port {old} is already in use. Choose another port or enable free-port allocation.")
            low = max(1024, min(old + 1, 65535 - 256))
            number = next((n for n in range(low, low + 256) if free(n)), None)
            if number is None:
                raise ValueError(f"No available local {label} port near {old}.")
            item[key] = number
            changes.append((label, old, number))
        reserved.update((protocol, number) for protocol in protocols)
    return changes


def prepare_balancing_member(cfg):
    from kerov_balance import prepare_member
    planned = prepare_member(cfg)
    console.print(Text(f"Public port {planned['public']} → local forward {planned['traffic']} → exit {planned['target']}.",
                       style=ACCENT))
    if planned["probe"]:
        console.print(Text(f"Dedicated local health forward: {planned['probe']}.", style=ACCENT))
    console.print("Apply the sync link on the exit, then add this member to the running group.")


def preview_config(cfg,side):
    labels=("name","engine","direction","transport","tunnel_port","port","mtu","protocol","compression")
    lines=[f"{k.replace('_',' ').title()}  {cfg[k]}" for k in labels
           if k in cfg and isinstance(cfg[k],(int,str,bool))]
    for mapping in cfg.get("ports") or []:
        if isinstance(mapping,dict):
            lines.append(f"{mapping.get('proto','')}  {mapping.get('bind','—')} → {mapping.get('target','—')}")
    console.print(_cli_panel(Text("\n".join(lines)),title="REVIEW · "+side.upper()))
    return Confirm.ask("Apply and start this tunnel?",default=False)


def iran_sync_link(cfg):
    import kerov_balance as balance
    if balance.supports_member(cfg) and balance.running("entry") and Confirm.ask(
            "Prepare this tunnel for the running load-balancing group?", default=False):
        prepare_balancing_member(cfg)
        return encode_link("kerov", cfg)
    scalable = cfg["engine"] in ("brokennode", "dagger", "backhaul", "ctunnel", "paqet", "rakhsh", "overal")
    if scalable:
        remap = Confirm.ask("Assign a free internal port if a local port is already in use?", default=False)
        for kind, old, new in allocate_local_tunnel_ports(cfg, remap=remap):
            console.print(Text(f"{kind} port {old} → {new}. The sync link uses the assigned port.", style=ACCENT))
    return encode_link("kerov", cfg)



def wizard_overal(name, iran_ip, *, transport=None, foreign_ip="", recommendation=None):
    from kerov_overal import AUTH, CIPHERS, PROFILES, RAW, SHIELD, SHIELD_CARRIERS, defaults
    recommendation = recommendation or {}
    transport = transport or _select_transport("Overal-Tun transport", [key for key, _ in OVERAL_TRANSPORTS], "tls")
    cfg = defaults(dict(name=name, engine="overal", direction="reverse", transport=transport,
                        iran_ip=iran_ip, foreign_ip=foreign_ip, psk=secrets.token_hex(32)))
    cfg["tunnel_port"] = IntPrompt.ask("Tunnel port between servers", default=recommendation.get("port") or 7443)
    cfg["overal_mode"] = Prompt.ask("Overal-Tun speed profile", choices=list(PROFILES), default=recommendation.get("mode", "advanced"))
    cfg["overal_mux"] = Confirm.ask("Enable TCP multiplexing?", default=transport not in ("tls", "wss"))
    if transport in ("tls", "wss"):
        cfg["overal_failover"] = Confirm.ask("Switch between TLS and WSS after repeated failures?", default=False)
    if transport not in RAW:
        cfg["overal_domain"] = Prompt.ask("Let's Encrypt hostname (optional)", default=recommendation.get("domain", "")).strip()
        if cfg["overal_domain"]:
            cfg["overal_acme"] = Prompt.ask("Certificate setup", choices=["manual", "standalone", "webroot"], default="manual")
            if cfg["overal_acme"] != "manual":
                cfg["overal_acme_email"] = Prompt.ask("Let's Encrypt email", default="").strip()
            if transport == "stealth":
                cfg["overal_shared"] = Confirm.ask("Share this Stealth HTTPS port by hostname?", default=False)
    if transport == "stealth":
        cfg["overal_decoy"] = Prompt.ask("HTTPS cover website (optional)", default="").strip()
    if transport in RAW:
        cfg["overal_cipher"] = Prompt.ask("Raw cipher", choices=list(CIPHERS), default=recommendation.get("cipher", "none"))
        cfg["overal_auth"] = Prompt.ask("Raw authentication", choices=list(AUTH), default=recommendation.get("auth", "crc32"))
    if transport in SHIELD_CARRIERS:
        preset = Prompt.ask("NFQUEUE preset", choices=["manual", "mobile", "fixed"], default="manual")
        modes = {"manual":("off",4,True), "mobile":("combo",4,True), "fixed":("frag",6,False)}
        default_mode, ttl, badsum = modes[preset]
        mode = Prompt.ask("NFQUEUE shield mode", choices=list(SHIELD), default=default_mode)
        cfg["overal_shield"] = mode
        if mode != "off":
            cfg["overal_shield_sni"] = Prompt.ask("NFQUEUE hostname", default="www.aparat.com")
            cfg["overal_shield_ttl"] = IntPrompt.ask("NFQUEUE fake packet TTL", default=ttl)
            cfg["overal_shield_badsum"] = Confirm.ask("Set a bad checksum on the fake packet?", default=badsum)
    ssh_host = Prompt.ask("Foreign SSH IPv4 address (optional)", default="").strip()
    if ssh_host:
        from kerov_overal import ssh_target
        target = ssh_target(ssh_host, IntPrompt.ask("Foreign SSH port", default=22))
        if target[0] == iran_ip:
            raise ValueError("The SSH target must be the Foreign server.")
        cfg["foreign_ip"] = target[0]
        cfg["_overal_ssh_target"] = target
        cfg["_overal_ssh_bundle"] = Prompt.ask("Local release ZIP for Foreign installation (optional)", default="").strip()
    cfg["overal_ip_lock"] = Prompt.ask("IP Lock peers (IPv4 list, auto, or blank)", default="").strip()
    if transport == "raw-icmp" and cfg["overal_ip_lock"]:
        cfg["overal_icmp_global_lock"] = Confirm.ask("Apply IP Lock to all incoming ICMP echo on Iran?", default=False)
    cfg["ports"] = ask_port_mappings(limit=50)
    return cfg


def wizard_rakhsh(name, iran_ip, foreign_ip, direction, *, transport=None, inspect_only=False):
    import kerov_rakhsh as rakhsh
    transport = transport or _select_transport("Rakhsh transport", [key for key, _ in RAKHSH_TRANSPORTS], "tcp")
    raw = transport in rakhsh.RAW_CARRIERS
    datagram = transport in rakhsh.DATAGRAMS
    if not inspect_only:
        family = "IPv6" if transport == "shabdiz-gre6" else "IPv4"
        if transport == "shabdiz-gre6" and not isinstance(ipaddress.ip_address(iran_ip), ipaddress.IPv6Address):
            iran_ip = Prompt.ask(f"Entry public {family} address")
        if raw and (not foreign_ip or (transport == "shabdiz-gre6" and ":" not in foreign_ip)):
            foreign_ip = Prompt.ask(f"Exit public {family} address")
        rakhsh.peer_ip(iran_ip, transport)
        if direction == "direct" or raw:
            rakhsh.peer_ip(foreign_ip, transport)
    tunnel_port = IntPrompt.ask("Tunnel port between servers", default=7443)
    cfg = dict(name=name, engine="rakhsh", direction=direction, transport=transport,
               iran_ip=iran_ip, foreign_ip=foreign_ip, tunnel_port=tunnel_port, psk=secrets.token_hex(32))
    if not datagram:
        cfg["resume"] = Confirm.ask("Resume TCP streams after lane loss?", default=True)
        if raw:
            cfg["raw_lanes"] = IntPrompt.ask("Raw lanes (1–8)", default=1)
            cfg["reliability"] = Prompt.ask("Raw reliability", choices=["quic","kcp"], default="quic")
        else:
            cfg["lanes"] = IntPrompt.ask("Parallel lanes (1–16)", default=4)
    cfg["ports"] = ask_port_mappings(default_443=not datagram,
                                    protocols=("udp",) if datagram else ("tcp","udp","both"),
                                    limit=1 if datagram else None)
    return cfg


def _iran_engine_flow(dir_choice: str, name: str, iran_ip: str):
    if dir_choice == "1":
        _print_cli_options("REVERSE / ENGINE", (
            ("1", "BrokenNode", "12 transports"),
            ("2", "DaggerConnect", "13 transports"),
            ("3", "Backhaul Premium", "10 transports · AnyTLS & IPX"),
            ("4", "C-Tunnel", "Native Reverse transports"),
            ("5", "Rakhsh", "TCP/UDP forwarding and TCP Resume"),
            ("6", "Overal-Tun", "8 Reverse transports · FRP 0.63.0"),
            ("0", "Back to Main Menu", ""),
        ))
        eng_c = Prompt.ask("Select Engine", choices=["0", "1", "2", "3", "4", "5", "6"], default="1")
        if eng_c == "0":
            return None
        if eng_c == "1":
            cfg = wizard_brokennode(name, iran_ip)
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_brokennode(cfg, "iran", sync_link)
        elif eng_c == "2":
            cfg = wizard_dagger(name, iran_ip)
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_dagger(cfg, "iran", sync_link)
        elif eng_c == "3":
            cfg = wizard_backhaul(name, iran_ip)
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_backhaul(cfg, "iran", sync_link)
        elif eng_c == "6":
            from kerov_overal import deploy, pair_ssh
            cfg = wizard_overal(name, iran_ip)
            target = cfg.pop("_overal_ssh_target", None)
            bundle = cfg.pop("_overal_ssh_bundle", "")
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg, "iran"):
                return None
            svc = deploy(cfg, "iran", sync_link)
            if target:
                try:
                    console.print(Text(pair_ssh(cfg, target, bundle), style=OK_C))
                except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
                    console.print(Text(f"Foreign setup failed. The Iran service is ready for manual pairing. {operation_error(error)}", style=WARN_C))
        elif eng_c == "5":
            from kerov_rakhsh import deploy
            cfg = wizard_rakhsh(name, iran_ip, "", "reverse")
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy(cfg, "iran", sync_link)
        else:
            cfg = wizard_ctunnel(name, iran_ip, "", "reverse")
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_ctunnel(cfg, "iran", sync_link)
    else:
        _print_cli_options("DIRECT / ENGINE", (
            ("1", "paqet-plus", "Raw TCP + KCP/smux"),
            ("2", "GRE over IPsec L2", "StrongSwan IKEv2 + GRETAP"),
            ("3", "Kerov-UDP Special", "udp2raw FakeTCP + WireGuard"),
            ("4", "ICMP Tunnel", "IPv4 ICMP · SOCKS5"),
            ("5", "C-Tunnel", "Native Direct transports"),
            ("6", "Rakhsh", "TCP/UDP forwarding and TCP Resume"),
            ("0", "Back to Main Menu", ""),
        ))
        eng_c = Prompt.ask("Select Engine", choices=["0", "1", "2", "3", "4", "5", "6"], default="1")
        if eng_c == "0":
            return None
        foreign_ip = ""
        while not _valid_ip(foreign_ip):
            foreign_ip = Prompt.ask("Foreign Server Public IP").strip()
            if not _valid_ip(foreign_ip):
                console.print("[red]Invalid IP address.[/]")
        if eng_c == "1":
            cfg = wizard_paqet(name, iran_ip, foreign_ip)
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_paqet(cfg, "iran", sync_link)
        elif eng_c == "2":
            cfg = wizard_gretap(name, iran_ip, foreign_ip)
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_gretap_ipsec(cfg, "iran", sync_link)
        elif eng_c == "3":
            cfg = wizard_kerov_udp(name, iran_ip, foreign_ip)
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_kerov_udp(cfg, "iran", sync_link)
        elif eng_c == "5":
            cfg = wizard_ctunnel(name, iran_ip, foreign_ip, "direct")
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_ctunnel(cfg, "iran", sync_link)
        elif eng_c == "6":
            from kerov_rakhsh import deploy
            cfg = wizard_rakhsh(name, iran_ip, foreign_ip, "direct")
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy(cfg, "iran", sync_link)
        else:
            cfg = wizard_icmp(name, iran_ip, foreign_ip)
            sync_link = iran_sync_link(cfg)
            if not preview_config(cfg,"iran"):
                return None
            svc = deploy_added_engine(cfg, "iran", sync_link)
    return svc, sync_link


BROKENNODE_TRANSPORTS = [
    ("tcp", "Plain TCP + smux (stable baseline)"),
    ("tcpobf", "TCP + obfuscation (anti-DPI)"),
    ("mtcp", "Multi-link TCP (beats throttling)"),
    ("mtcpobf", "Multi-link + obfuscation (best for Iran)"),
    ("ws", "WebSocket/HTTP + smux"),
    ("wsobf", "WebSocket + obfuscation"),
    ("tcpnomux", "TCP pool, no HoL (heavy single-flow)"),
    ("kcp", "KCP/UDP + FEC (UDP)"),
    ("rawmux", "KCP/UDP + obfuscation (UDP)"),
    ("quic", "QUIC/UDP, no HoL (UDP)"),
    ("quicd", "QUIC: TCP=streams, UDP=datagrams (gaming)"),
    ("spoof", "Spoofed-IP TUN (blackout / whitelist)"),
]


def wizard_brokennode(name: str, iran_ip: str, *, transport=None) -> dict:
    transports = BROKENNODE_TRANSPORTS
    console.print(_cli_rule(_section_title("BROKENNODE / TRANSPORT"), style=DIVIDER, align="left"))
    tbl = _cli_table(box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}")
    tbl.add_column("#", style=f"bold {ACCENT}", width=4)
    tbl.add_column("Transport", style="bold white", width=12)
    tbl.add_column("Features", style="dim")
    for idx, (t, desc) in enumerate(transports, 1):
        tbl.add_row(str(idx), t, desc)
    console.print(tbl)

    if transport is None:
        t_idx = IntPrompt.ask("Select Transport [1-12]", default=4)
        tr = transports[max(1, min(12, t_idx)) - 1][0]
    else:
        tr = transport
    ports = ask_port_mappings()
    passkey = Prompt.ask("BrokenNode Passkey (BNK1-...; empty=skip)", default="").strip()

    if tr == "spoof":
        cproto = Prompt.ask("Spoof carrier protocol", choices=["udp", "tcp", "icmp", "gre"], default="udp")
        foreign_ip = Prompt.ask("Foreign Server Real IP")
        w1 = Prompt.ask("White IP #1 (Iran spoof source)")
        w2 = Prompt.ask("White IP #2 (Foreign spoof source)")
        cport = IntPrompt.ask("Carrier port", default=6262)
        mtu = IntPrompt.ask("MTU", default=1320)
        jit = Confirm.ask("Enable TTL jitter?", default=False)
        return {
            "name": name, "engine": "brokennode", "direction": "reverse", "transport": "spoof",
            "iran_ip": iran_ip, "foreign_ip": foreign_ip, "spoof_w1": w1, "spoof_w2": w2,
            "carrier_proto": cproto, "carrier_port": cport, "mtu": mtu, "ttl_jitter": jit,
            "ports": ports, "passkey": passkey
        }

    tport = IntPrompt.ask("Tunnel Listen Port on Iran", default=8443)
    presets = {
        "1": [10, "fast", 10, 3],
        "2": [15, "turbo", 10, 2],
        "3": [8, "normal", 10, 4],
        "4": [5, "gaming", 10, 4],
        "5": [20, "normal", 10, 1],
    }
    _print_cli_options("BROKENNODE / PRESET", (
        ("1", "Optimized", ""), ("2", "High-Speed", ""), ("3", "Stable", ""),
        ("4", "Low-Latency", ""), ("5", "Eco", ""),
    ))
    p_c = Prompt.ask("Select Preset", choices=["1", "2", "3", "4", "5"], default="1")
    extra = {}
    if tr in ("ws", "wsobf"):
        extra["ws_path"] = Prompt.ask("WebSocket path", default="/")
        extra["ws_host"] = Prompt.ask("Fake Host header (empty=none)", default="")
        extra["ws_user_agent"] = Prompt.ask("User-Agent (empty=default)", default="")
    elif tr in ("quic", "quicd"):
        extra["alpn"] = Prompt.ask("ALPN", default="h3")
    elif tr == "tcpnomux":
        extra["pool_size"] = IntPrompt.ask("Connection pool size (0=AUTO)", default=0)
    elif tr in ("kcp", "rawmux"):
        extra["kcp_wnd"] = IntPrompt.ask("KCP window (send/recv)", default=1024)
    elif tr in ("mtcp", "mtcpobf"):
        extra["links"] = IntPrompt.ask("Parallel links (0=AUTO)", default=4)

    return {
        "name": name, "engine": "brokennode", "direction": "reverse", "transport": tr,
        "iran_ip": iran_ip, "tunnel_port": tport, "token": secrets.token_hex(12),
        "preset": presets[p_c], "extra": extra, "ports": ports, "passkey": passkey
    }


DAGGER_TRANSPORTS = [
    ("tcp", "Raw TCP carrier"),
    ("ws", "WebSocket carrier"),
    ("wss", "WebSocket over TLS (auto self-signed cert)"),
    ("http", "HTTP mimicry (fake domain/path)"),
    ("https", "HTTPS mimicry + TLS"),
    ("quantum", "Quantum raw TCP range (auto-tuned)"),
    ("quantum+", "Quantum+ UDP + knock + TCP lane fallback"),
    ("quantum-gaming", "Quantum with gaming low-latency profile"),
    ("tun", "IPX TUN (tcp/udp/icmp/gre/ipip/bip + DCPI/Spoof)"),
    ("xhttp", "Split-HTTP (stream-up / packet-up)"),
    ("xhttps", "Split-HTTPS (Direct or Cloudflare CDN mode)"),
    ("dc6", "IPv6 tunnel with IPv4 licensing"),
    ("nova", "Nova high-resilience carrier"),
]


def wizard_dagger(name: str, iran_ip: str, *, transport=None) -> dict:
    transports = DAGGER_TRANSPORTS
    console.print(_cli_rule(_section_title("DAGGERCONNECT / TRANSPORT"), style=DIVIDER, align="left"))
    tbl = _cli_table(box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}")
    tbl.add_column("#", style=f"bold {ACCENT}", width=4)
    tbl.add_column("Transport", style="bold white", width=16)
    tbl.add_column("Features", style="dim")
    for idx, (t, desc) in enumerate(transports, 1):
        tbl.add_row(str(idx), t, desc)
    console.print(tbl)

    if transport is None:
        t_idx = IntPrompt.ask("Select Transport [1-13]", default=6)
        tr = transports[max(1, min(13, t_idx)) - 1][0]
    else:
        tr = transport
    tport = IntPrompt.ask("Tunnel Port", default=8443)
    pool = IntPrompt.ask("Client Connection Pool", default=6)
    ports = ask_port_mappings()
    socks_on = Confirm.ask("Enable standalone SOCKS5 on Iran?", default=False)
    socks_bind = Prompt.ask("SOCKS5 bind address", default="127.0.0.1:6060") if socks_on else ""

    extra = {"pool": pool}
    if tr in ("ws", "wss"):
        extra["ws_path"] = Prompt.ask("WebSocket path", default="/ws")
    elif tr in ("http", "https"):
        extra["http_domain"] = Prompt.ask("Fake domain", default="www.google.com")
        extra["http_path"] = Prompt.ask("Fake path", default="/search")
    elif tr in ("quantum", "quantum-gaming"):
        extra["mtu"] = IntPrompt.ask("Quantum MTU", default=1350)
        extra["block"] = Prompt.ask("Header cipher", choices=["aes", "salsa20", "none"], default="aes")
    elif tr in ("xhttp", "xhttps"):
        extra["xhttp_path"] = Prompt.ask("xhttp URL path", default="/api/v2")
        extra["xhttp_mode"] = Prompt.ask("Client upload mode", choices=["auto", "stream-up", "packet-up"], default="auto")
        if tr == "xhttps" and Confirm.ask("Enable Cloudflare CDN mode?", default=False):
            extra["xhttp_cdn"] = True
            extra["cdn_host"] = Prompt.ask("Cloudflare proxied domain (points to Foreign)")
            extra["cdn_port"] = IntPrompt.ask("Cloudflare HTTPS port", default=443)
            ips_raw = Prompt.ask("Cloudflare Edge IPs (comma-separated)")
            extra["cdn_ips"] = [x.strip() for x in ips_raw.split(",") if x.strip()]
            extra["origin_port"] = IntPrompt.ask("Origin port on Foreign server", default=8443)
            extra["peer_ip"] = Prompt.ask("Restrict to Foreign IPv4 (empty=any)", default="")
    elif tr == "dc6":
        extra["dc6_listen"] = Prompt.ask("Iran IPv6 listen address", default="::")
        extra["dc6_server_ipv6"] = Prompt.ask("Iran Public IPv6 (for Foreign client to dial)")
    elif tr == "tun":
        extra["tun_profile"] = Prompt.ask("TUN IPX profile", choices=DAGGER_TUN_PROFILES, default="tcp")
        if extra["tun_profile"] in ("tcp", "udp"):
            extra["tun_l4_port"] = IntPrompt.ask("Service L4 port", default=443)
        extra["foreign_ip"] = Prompt.ask("Foreign Server Real IPv4")
        extra["tun_name"] = device_name("dc", name)
        extra["heartbeat_sec"] = IntPrompt.ask("Heartbeat interval (sec)", default=10)
        extra["idle_timeout_sec"] = IntPrompt.ask("Idle timeout (sec)", default=90)
        extra["dcpi_mode"] = Confirm.ask("Enable DCPI (IPv4/proto58)?", default=False)
        if not extra["dcpi_mode"] and Confirm.ask("Enable IP Spoof?", default=False):
            extra["spoof_src"] = Prompt.ask("Spoof Source IP")
            extra["spoof_dst"] = Prompt.ask("Spoof Dest IP")

    return {
        "name": name, "engine": "dagger", "direction": "reverse", "transport": tr,
        "iran_ip": iran_ip, "tunnel_port": tport,
        "psk": secrets.token_hex(32), "profile_id": f"kerov-{name}",
        "extra": extra, "ports": ports,
        "socks5_enabled": socks_on, "socks5_bind": socks_bind
    }


BACKHAUL_TRANSPORTS = [
    ("tcp", "Plain TCP (supports Accept UDP over TCP & Proxy Protocol)"),
    ("tcpmux", "TCP + Multiplexing (v1/v2, high concurrency)"),
    ("xtcpmux", "Extended TCP Mux (enhanced anti-throttling)"),
    ("ws", "WebSocket (supports Edge IP/Domain)"),
    ("wss", "WebSocket + TLS (auto self-signed cert)"),
    ("wsmux", "WebSocket + Mux"),
    ("wssmux", "WebSocket + TLS + Mux"),
    ("xwsmux", "Extended WebSocket Mux"),
    ("anytls", "AnyTLS with custom SNI & auto TLS cert"),
    ("tun", "TUN Tunnel (TCP or IPX: icmp/ipip/udp/tcp/gre/bip + AEAD)"),
]


def wizard_backhaul(name: str, iran_ip: str, *, transport=None) -> dict:
    transports = BACKHAUL_TRANSPORTS
    console.print(_cli_rule(_section_title("BACKHAUL PREMIUM / TRANSPORT"), style=DIVIDER, align="left"))
    tbl = _cli_table(box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}")
    tbl.add_column("#", style=f"bold {ACCENT}", width=4)
    tbl.add_column("Transport", style="bold white", width=12)
    tbl.add_column("Features", style="dim")
    for idx, (t, desc) in enumerate(transports, 1):
        tbl.add_row(str(idx), t, desc)
    console.print(tbl)

    if transport is None:
        t_idx = IntPrompt.ask("Select Transport [1-10]", default=2)
        tr = transports[max(1, min(10, t_idx)) - 1][0]
    else:
        tr = transport
    extra = {}
    is_tun = tr == "tun"
    is_ipx = False

    if is_tun:
        extra["tun_encapsulation"] = Prompt.ask("TUN Encapsulation", choices=["tcp", "ipx"], default="tcp")
        is_ipx = extra["tun_encapsulation"] == "ipx"
        extra["tun_name"] = device_name("bh", name)
        oct3 = secrets.randbelow(200) + 20
        extra["tun_iran_cidr"] = Prompt.ask("Iran TUN Local CIDR", default=f"10.10.{oct3}.1/24")
        extra["tun_foreign_cidr"] = Prompt.ask("Foreign TUN Remote CIDR", default=f"10.10.{oct3}.2/24")
        extra["tun_health_port"] = IntPrompt.ask("TUN Health Port", default=1234)
        extra["tun_mtu"] = IntPrompt.ask("TUN MTU", default=1320 if is_ipx else 1500)
        extra["forwarder"] = Prompt.ask("TUN Port Forwarder", choices=["backhaul", "iptables"], default="backhaul")
        if is_ipx:
            extra["ipx_profile"] = Prompt.ask("IPX Profile", choices=["tcp", "udp", "icmp", "gre", "ipip", "bip"], default="tcp")
            extra["foreign_ip"] = Prompt.ask("Foreign Server Public IP").strip()
            if extra["ipx_profile"] == "icmp":
                extra["icmp_type"] = IntPrompt.ask("ICMP Type", default=0)
                extra["icmp_code"] = IntPrompt.ask("ICMP Code", default=0)
            extra["enable_encryption"] = Confirm.ask("Enable IPX Encryption?", default=True)
            if extra["enable_encryption"]:
                extra["algorithm"] = Prompt.ask("Algorithm", choices=["aes-256-gcm", "chacha20-poly1305", "aes-128-gcm"], default="aes-256-gcm")
                extra["kdf_iterations"] = IntPrompt.ask("KDF Iterations", default=100000)

    tport = extra.get("tun_health_port", 1234) if is_ipx else IntPrompt.ask("Tunnel Listen Port on Iran", default=8443)

    if not is_ipx:
        extra["nodelay"] = Confirm.ask("Enable TCP_NODELAY?", default=True)
        if tr == "tcp":
            extra["accept_udp"] = Confirm.ask("Accept UDP over TCP?", default=False)
        if tr not in ("tun", "ws"):
            extra["proxy_protocol"] = Confirm.ask("Enable Proxy Protocol?", default=False)
        if tr != "tun":
            extra["connection_pool"] = IntPrompt.ask("Client Connection Pool", default=8)
        if tr in ("ws", "wss", "wsmux", "wssmux", "xwsmux"):
            extra["edge_ip"] = Prompt.ask("Edge IP/Domain (optional, empty=skip)", default="").strip()

    if tr.endswith("mux"):
        extra["mux_version"] = IntPrompt.ask("Mux Version [1 or 2]", default=2)
        extra["mux_concurrency"] = IntPrompt.ask("Mux Concurrency", default=8)

    if tr == "anytls":
        extra["tls_sni"] = Prompt.ask("AnyTLS SNI", default="www.digikala.com")

    extra["tuning_profile"] = Prompt.ask("Kernel Tuning Profile", choices=["balanced", "fast", "latency", "resource"], default="balanced")
    if not is_tun and not is_ipx:
        extra["buffer_profile"] = Prompt.ask("Buffer Profile", choices=["balanced", "low_cpu", "ultra_low_cpu", "extreme_low_cpu", "low_memory"], default="balanced")

    ports = ask_port_mappings()
    psk = base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    return {
        "name": name, "engine": "backhaul", "direction": "reverse", "transport": tr,
        "iran_ip": iran_ip, "tunnel_port": tport,
        "token": secrets.token_hex(16), "psk": psk,
        "extra": extra, "ports": ports
    }


def wizard_paqet(name: str, iran_ip: str, foreign_ip: str, *, inspect_only=False) -> dict:
    console.print("[bold cyan]paqet-plus [Direct: Iran=Client | Foreign=Server][/]")
    tport = IntPrompt.ask("Foreign Server Listen Port", default=9999)
    kmode = Prompt.ask("KCP Mode", choices=["normal", "fast", "fast2", "fast3", "manual"], default="normal")
    block = Prompt.ask("Cipher", choices=["aes-128-gcm", "salsa20", "xor", "aes", "aes-128", "none"], default="aes-128-gcm")
    mtu = IntPrompt.ask("MTU", default=1250)
    conn = IntPrompt.ask("Connections", default=8)
    fec = Confirm.ask("Enable FEC (10% overhead, recovers packet loss)?", default=False)
    ports = ask_port_mappings()
    socks_addr = Prompt.ask("Optional SOCKS5 listen on Iran (empty=none)", default="").strip()
    key = "" if inspect_only else (run_cmd([BINS["paqet"], "secret"]).stdout.strip() or secrets.token_hex(32))
    return {
        "name": name, "engine": "paqet", "direction": "direct",
        "transport": f"raw-kcp/{kmode}", "iran_ip": iran_ip, "foreign_ip": foreign_ip,
        "tunnel_port": tport, "kcp_mode": kmode, "block": block, "mtu": mtu,
        "conn": conn, "fec": fec, "key": key, "ports": ports, "socks5_addr": socks_addr
    }


def wizard_gretap(name: str, iran_ip: str, foreign_ip: str) -> dict:
    console.print("[bold cyan]GRE over IPsec Layer 2 (StrongSwan IKEv2 + GRETAP) [Direct: Iran=Client | Foreign=Server][/]")
    subnet_octet = secrets.randbelow(200) + 20
    iran_tun = Prompt.ask("Iran L2 Tunnel IP", default=f"10.200.{subnet_octet}.1")
    foreign_tun = Prompt.ask("Foreign L2 Tunnel IP", default=f"10.200.{subnet_octet}.2")
    mtu = IntPrompt.ask("GRETAP MTU", default=1380)
    ports = []
    if Confirm.ask("Enable port forwarding on the Iran server?", default=False):
        ports = ask_port_mappings(default_443=False)
    return {
        "name": name, "engine": "gretap-ipsec", "direction": "direct",
        "transport": "gretap-l2/ikev2", "iran_ip": iran_ip, "foreign_ip": foreign_ip,
        "iran_tun_ip": iran_tun, "foreign_tun_ip": foreign_tun,
        "mtu": mtu, "psk": secrets.token_hex(24), "ports": ports
    }


def wizard_kerov_udp(name: str, iran_ip: str, foreign_ip: str, *, inspect_only=False) -> dict:
    console.print("[bold cyan]Kerov-UDP Special (udp2raw FakeTCP + WireGuard) [Direct: Iran=Client | Foreign=Server][/]")
    tport = IntPrompt.ask("FakeTCP Tunnel Port on Foreign", default=4433)
    wg_port = IntPrompt.ask("Internal WireGuard Port", default=51820 + secrets.randbelow(500))
    mtu = IntPrompt.ask("WireGuard MTU", default=1280)
    ports = ask_port_mappings()

    def gen_wg_pair():
        priv = run_cmd(["wg", "genkey"]).stdout.strip()
        if not priv:
            raise RuntimeError("wireguard-tools is not installed (wg genkey failed)")
        pub = subprocess.run(["wg", "pubkey"], input=priv + "\n", capture_output=True, text=True).stdout.strip()
        return priv, pub

    i_priv, i_pub = ("", "") if inspect_only else gen_wg_pair()
    f_priv, f_pub = ("", "") if inspect_only else gen_wg_pair()
    oct3 = secrets.randbelow(200) + 20
    return {
        "name": name, "engine": "kerov-udp", "direction": "direct",
        "transport": "faketcp+wireguard", "iran_ip": iran_ip, "foreign_ip": foreign_ip,
        "tunnel_port": tport, "wg_port": wg_port, "mtu": mtu,
        "psk": secrets.token_hex(16),
        "iran_priv": i_priv, "iran_pub": i_pub,
        "foreign_priv": f_priv, "foreign_pub": f_pub,
        "iran_wg_ip": f"10.210.{oct3}.1", "foreign_wg_ip": f"10.210.{oct3}.2",
        "ports": ports
    }


# ==============================================================================
#  MANAGE TUNNELS MENU (WITH SHOW SYNC LINK)
# ==============================================================================

def _batch_services(rows):
    selection = Prompt.ask("Numbers separated by commas, or ALL for filtered list",default="").strip()
    if not selection:
        return
    keys = [str(i+1) for i in range(len(rows))] if selection.lower()=="all" else list(dict.fromkeys(s.strip() for s in selection.split(",")))
    if any(not re.fullmatch("[1-9][0-9]{0,5}",n) or int(n)>len(rows) for n in keys):
        console.print(Text("Invalid selection. Nothing changed.",style=BAD_C))
        pause()
        return
    action = Prompt.ask("Action",choices=["start","stop","restart","back"],default="back")
    if action=="back":
        return
    selected = [rows[int(n)-1] for n in keys if rows[int(n)-1]["engine"]!=RETIRED_PRIVATE_IP_ENGINE]
    selected = [r for r in selected if (action=="stop" and r["status"]!="inactive")
                or (action=="start" and r["status"] in ("inactive","failed"))
                or (action=="restart" and r["status"]=="active")]
    console.print(Text(f"{action.upper()} · {len(selected)} eligible of {len(keys)} selected",style=WARN_C))
    for row in selected:
        console.print(Text("  "+row["name"]+" · "+row["status"]))
    if not selected or not Confirm.ask("Apply to the listed services? Connections may drop",default=False):
        return
    current = {r["name"]:r for r in list_tunnels()}
    for row in selected:
        name = row["name"]
        item = current.get(name,{})
        if any(row.get(key)!=item.get(key) for key in ("service","engine","status","native_name")):
            console.print(Text(name+" · changed, skipped",style=WARN_C))
            continue
        if row["engine"]=="ctunnel" and row.get("native_name"):
            cmd = [BINS["ctunnel"],dict(start="up",stop="down",restart="restart")[action],row["native_name"]]
        else:
            cmd = ["systemctl",action,row["service"]]
        try:
            run_cmd(cmd,check=True,timeout=65)
            console.print(Text(name+" · done",style=OK_C))
        except (OSError,subprocess.SubprocessError) as error:
            console.print(Text(name+" · "+operation_error(error),style=BAD_C))
    pause()


def manage_tunnels_menu(query=""):
    page=0
    while True:
        render_header()
        tunnels = list_tunnels(include_retired=True)
        if not tunnels:
            console.print(Text("No tunnels configured. Use Main Menu → 01 Create Tunnel.", style=MUTED))
            pause()
            return
        if query:
            console.print(Text(f"Filter: {query}", style=MUTED))
            tunnels = [t for t in tunnels if any(query in str(t.get(field, "")).casefold()
                       for field in ("name", "engine", "transport", "status", "direction", "role"))]
        size=max(4,min(25,(console.height-12)//(3 if _compact() or console.width<88 else 1)))
        page=min(page,max(0,(len(tunnels)-1)//size))
        start=page*size
        visible=tunnels[start:start+size]
        tbl = _cli_table(title=_section_title("MANAGED TUNNELS"), box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}", expand=True)
        tbl.add_column("#", style="bold cyan", width=4)
        tbl.add_column("Name", style="bold white")
        tbl.add_column("Engine", style="magenta")
        tbl.add_column("Direction / Role", style="yellow")
        tbl.add_column("Transport", style="cyan")
        tbl.add_column("Status", style="bold")
        for idx, t in enumerate(visible, start+1):
            label = _instance_status(t["engine"], t["status"])
            st_str = f"[bold green]● {label}[/]" if t["status"] == "active" else f"[bold red]○ {label}[/]"
            engine = "Retired Private IP" if t["engine"] == RETIRED_PRIVATE_IP_ENGINE else t["engine"]
            tbl.add_row(str(idx), Text(t["name"]), Text(engine), Text(f"{t['direction']} ({t['role']})"),
                        Text(t["transport"]), st_str)
        if console.width < 88 or _compact():
            for number,tunnel in enumerate(visible,start+1):
                _small_tunnel(tunnel,number,True)
        else:
            console.print(tbl)
        if not tunnels:
            console.print(Text("No matching tunnels. Clear the filter or enter a different one.", style=WARN_C))
        if len(tunnels)>size:
            console.print(Text(f"{start+1}–{start+len(visible)} of {len(tunnels)} · P Prev · N Next",style=ACCENT))
        sel = Prompt.ask("Number · @ Arrows · F Filter · B Batch · 0 Back", default="0").strip().lower()
        if sel=="@" and visible:
            sel=_pick_menu([(str(i),row["name"],row["engine"]+" · "+row["status"]) for i,row in enumerate(visible,start+1)])
            if not sel:
                continue
        if sel == "0":
            return
        if sel in ("n","p"):
            page=max(0,page+(1 if sel=="n" else -1))
            continue
        if sel == "b" and tunnels:
            _batch_services(tunnels)
            continue
        if sel == "f":
            page=0
            query = Prompt.ask("Name, engine, transport or status (blank clears)", default="").strip().casefold()
            continue
        if sel not in {str(i) for i in range(start+1, start+1+len(visible))}:
            console.print(Text("Enter a displayed tunnel number, F to filter, or 0 to go back.", style=BAD_C))
            pause()
            continue
        t = tunnels[int(sel) - 1]
        if t["engine"] == RETIRED_PRIVATE_IP_ENGINE:
            if Confirm.ask(f"Remove retired Private IP instance '{t['name']}' from this server?", default=False):
                try:
                    _cleanup_tunnel(t)
                    run_cmd(["systemctl", "daemon-reload"], check=True)
                    console.print(f"[green]Removed '{t['name']}'.[/]")
                except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
                    console.print(Text(str(error), style="red"))
                pause()
            continue
        svc = t["service"]

        while True:
            if t["engine"] == "ctunnel" and t.get("native_name"):
                svc = _ctunnel_service(t["native_name"])
            st = run_cmd(["systemctl", "is-active", svc]).stdout.strip()
            label = _instance_status(t["engine"], st)
            console.print(Text(f"{t['name']}  ·  {t['engine']} / {t['transport']}  ·  {label}",
                               style=f"bold {CREAM}"))
            console.print(Text(f"Service: {svc}  ·  Config: {t['config']}", style=MUTED))
            _print_cli_options("MANAGE TUNNEL", (
                ("1", "Start", ""),
                ("2", "Stop", ""),
                ("3", "Restart", ""),
                ("4", "Live Logs", "Follow service logs · Ctrl+C returns here"),
                ("5", "Edit Tunnel", "Validate and apply the saved configuration"),
                ("6", "Show Sync Link", "Copy the current configuration for the peer"),
                ("7", "Delete Tunnel", "Remove this instance on this server"),
                ("8", "Apply Updated Sync Link", "Update this instance from its peer"),
                *((("9", "Overal-Tun Port Usage", "Today's traffic and open connections"),)
                  if t["engine"] == "overal" and t["role"] == "iran" else ()),
                *((("10", "Overal-Tun Studio", "Inspect or manage the protected transport"),)
                  if t["engine"] == "overal" else ()),
                ("0", "Back to Tunnel List", ""),
                ("m", "Main Menu", ""),
            ))
            choices = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "m"]
            if t["engine"] == "overal" and t["role"] == "iran":
                choices.append("9")
            if t["engine"] == "overal":
                choices.append("10")
            act = Prompt.ask("Action", choices=choices, default="0")
            if act == "0":
                break
            elif act == "m":
                return
            elif act in ("1", "2", "3"):
                action, label = {"1": ("start", "Started"), "2": ("stop", "Stopped"), "3": ("restart", "Restarted")}[act]
                if t["engine"] == "ctunnel" and t.get("native_name"):
                    native_action = {"start": "up", "stop": "down", "restart": "restart"}[action]
                    result = run_cmd([BINS["ctunnel"], native_action, t["native_name"]])
                else:
                    result = run_cmd(["systemctl", action, svc])
                if result.returncode:
                    console.print(Text(result.stderr.strip() or f"Could not {action} {svc}.", style="red"))
                else:
                    console.print(f"[green]✔ {label}.[/]")
            elif act == "4":
                _print_cli_options("SERVICE LOGS",(("1","Follow live","Ctrl+C to return"),("2","Search recent","Last 500 entries"),("3","Warnings and errors","Last 500 matching entries"),("0","Back","")))
                mode=Prompt.ask("Log mode",choices=["1","2","3","0"],default="1")
                if mode=="0":
                    continue
                if mode=="1":
                    console.print("[dim]Press Ctrl+C to stop following logs...[/]")
                units = [svc]
                if t["engine"] == "ctunnel" and t.get("native_name"):
                    native_name = t["native_name"]
                    units = [f"ctunnel@{native_name}.service", f"ctunnel-engine@{native_name}.service"]
                args = [arg for unit in units for arg in ("-u", unit)]
                try:
                    if mode=="1":
                        subprocess.run(["journalctl", *args, "-n", "40", "-f"])
                    else:
                        words=Prompt.ask("Include words, -exclude, blank for all",default="").casefold().split()
                        cmd=["journalctl",*args,"-n","500","--no-pager","-o","short-iso"]
                        if mode=="3":
                            cmd+=["-p","warning"]
                        result=run_cmd(cmd,check=True,timeout=10)
                        for line in result.stdout.splitlines():
                            if all(w[1:] not in line.casefold() if w.startswith("-") and len(w)>1 else w in line.casefold() for w in words):
                                console.print(Text(line))
                except KeyboardInterrupt:
                    pass
            elif act in ("5", "8"):
                try:
                    if act == "5" and not t.get("sync_link"):
                        console.print(Text("Legacy tunnel: opening the local engine file. The peer requires a matching manual edit.", style=WARN_C))
                        _edit_legacy_engine_config(t, svc)
                        updated = False
                    else:
                        updated = _edit_tunnel_cli(t, apply_link=act == "8")
                    if updated:
                        t = next((row for row in list_tunnels(include_retired=True)
                                  if (row["name"], row["engine"]) == (t["name"], t["engine"])), t)
                        svc = t["service"]
                except (ValueError, OSError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
                    console.print(Text(f"Tunnel edit failed: {operation_error(error)}", style=BAD_C))
                pause()
            elif act == "6":
                if t["engine"] == "tailscale":
                    console.print(Text("Only the entry server needs the forward. Connect the destination to the same Tailnet.", style=MUTED))
                    pause()
                    continue
                slink = t.get("sync_link", "")
                if slink:
                    print_copyable_link(
                        f"SYNC LINK FOR '{t['name']}'",
                        slink,
                        "New peer: Create Tunnel → Foreign Server. Existing peer: Manage Tunnels → Apply Updated Sync Link."
                    )
                else:
                    console.print(Text("This legacy tunnel has no saved sync link.", style=WARN_C))
                pause()
            elif act == "10":
                from kerov_overal_ops import cli_studio
                cli_studio(t)
                t = next((row for row in list_tunnels() if row["name"] == t["name"]), t)
            elif act == "9":
                from kerov_overal_ops import report
                period = Prompt.ask("Usage period", choices=["today", "7days", "14days", "all"], default="today")
                table = _cli_table("Port", "Protocol", "Received (bytes)", "Sent (bytes)", "Unique TCP IPs")
                for row in report(t["name"]):
                    if row["period"] == period:
                        table.add_row(str(row["port"]), row["protocol"].upper(), f'{row["received"]:,}',
                                      f'{row["sent"]:,}', str(row["uniqueIPs"]) if row["protocol"] == "tcp" else "—")
                if table.row_count:
                    console.print(table)
                else:
                    console.print("No counters available. Check the service and its peer.")
                pause()
            elif act == "7":
                if Confirm.ask(f"Permanently delete tunnel '{t['name']}'?", default=False):
                    try:
                        _cleanup_tunnel(t)
                        run_cmd(["systemctl", "daemon-reload"], check=True)
                    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
                        console.print(Text(f"Delete failed: {error}", style=BAD_C))
                    else:
                        console.print(f"[green]✔ Deleted '{t['name']}'.[/]")
                        break


def _edit_legacy_engine_config(t, svc):
    if is_balance_route(t):
        console.print("Edit the group under 11 Load Balancing → Routing & members.")
        return
    ed = shutil.which("nano") or shutil.which("vi") or "vi"
    subprocess.run([ed, t["config"]])
    if Confirm.ask("Restart tunnel to apply changes?", default=True):
        if t["engine"] == "ctunnel" and t.get("native_name"):
            try:
                cfg = json.loads(Path(t["config"]).read_text(encoding="utf-8"))
                if cfg["name"] != t["name"] or cfg["engine"] != "ctunnel":
                    raise ValueError("The managed name and engine cannot be edited.")
                link = encode_link("kerov", cfg)
                deploy_ctunnel(cfg, t["role"], link, update=True)
                t["sync_link"], t["transport"], t["direction"] = link, cfg["transport"], cfg["direction"]
            except (ValueError, OSError, TypeError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
                console.print(Text(str(error), style=BAD_C))
            return
        result = run_cmd(["systemctl", "restart", svc])
        if result.returncode:
            console.print(Text(result.stderr.strip() or f"Could not restart {svc}.", style="red"))


def _edit_tunnel_cli(tunnel, *, apply_link):
    from kerov_web import edit_tunnel_configuration

    if not tunnel.get("sync_link"):
        raise ValueError("This legacy tunnel has no saved configuration link. Use the backup toolkit before editing engine files.")
    current = edit_tunnel_configuration(tunnel, {})
    if apply_link:
        if tunnel["engine"] == "tailscale":
            raise ValueError("Edit a Tailscale forward on its entry server. No sync link is required on the destination.")
        link = read_sync_link("Paste the updated kerov:// link from the other server:")
        if not link:
            return False
        request = {"link": link}
    else:
        editor = shutil.which("nano") or shutil.which("vi")
        if not editor:
            raise ValueError("Install nano or vi to edit the saved tunnel configuration.")
        console.print(Text(
            "Edit the JSON in the text editor. Keep the name, engine and direction. "
            "Save and exit to review before applying.", style=MUTED))
        with tempfile.TemporaryDirectory(prefix="kerov-edit-") as directory:
            draft = Path(directory) / "tunnel.json"
            draft.write_text(json.dumps(current["configuration"], indent=2) + "\n", encoding="utf-8")
            subprocess.run([editor, str(draft)], check=True)
            proposed = json.loads(draft.read_text(encoding="utf-8"))
        from kerov_web import validate_tunnel_update
        request = {"configuration": validate_tunnel_update(current["configuration"], proposed)}
        changed = sorted(field for field in current["configuration"].keys() | proposed.keys()
                         if current["configuration"].get(field) != proposed.get(field))
        if not changed:
            console.print(Text("No settings changed.", style=MUTED))
            return False
        console.print(Text("Changed fields: " + ", ".join(changed), style=CREAM))
    if not Confirm.ask("Apply now? The tunnel service may restart briefly.", default=False):
        return False
    result = edit_tunnel_configuration(tunnel, request)
    if not result["changed"]:
        console.print(Text("The tunnel already has these settings.", style=MUTED))
        return False
    console.print(Text("Tunnel configuration applied.", style=OK_C))
    if not apply_link and tunnel["engine"] != "tailscale":
        print_copyable_link("UPDATED SYNC LINK", result["link"],
                            "For shared changes, open the same tunnel on the peer and select Apply Updated Sync Link.")
    return True


# ==============================================================================
#  SMART BENCHMARK ENGINE (ALL 6 CORES + BROKENNODE IP-SPOOFING)
# ==============================================================================

DAGGER_TUN_BENCH_CASES = [("dagger", f"tun/{profile}", "reverse") for profile in DAGGER_TUN_PROFILES]

BASE_BENCH_CASES = [
    # BrokenNode (11 standard transports; 12th 'spoof' is added when user provides White IPs)
    ("brokennode", "tcp", "reverse"),
    ("brokennode", "tcpobf", "reverse"),
    ("brokennode", "mtcp", "reverse"),
    ("brokennode", "mtcpobf", "reverse"),
    ("brokennode", "ws", "reverse"),
    ("brokennode", "wsobf", "reverse"),
    ("brokennode", "tcpnomux", "reverse"),
    ("brokennode", "kcp", "reverse"),
    ("brokennode", "rawmux", "reverse"),
    ("brokennode", "quic", "reverse"),
    ("brokennode", "quicd", "reverse"),
    # DaggerConnect (All transports: tcp, ws, wss, http, https, quantum, quantum+, quantum-gaming, xhttp, xhttps, nova, tun/ipx)
    ("dagger", "tcp", "reverse"),
    ("dagger", "ws", "reverse"),
    ("dagger", "wss", "reverse"),
    ("dagger", "http", "reverse"),
    ("dagger", "https", "reverse"),
    ("dagger", "quantum", "reverse"),
    ("dagger", "quantum+", "reverse"),
    ("dagger", "quantum-gaming", "reverse"),
    ("dagger", "xhttp", "reverse"),
    ("dagger", "xhttps", "reverse"),
    ("dagger", "nova", "reverse"),
    *DAGGER_TUN_BENCH_CASES,
    # Backhaul Premium (All 10 transports: tcp, tcpmux, xtcpmux, ws, wss, wsmux, wssmux, xwsmux, anytls, tun/tcp & tun/ipx)
    ("backhaul", "tcp", "reverse"),
    ("backhaul", "tcpmux", "reverse"),
    ("backhaul", "xtcpmux", "reverse"),
    ("backhaul", "ws", "reverse"),
    ("backhaul", "wss", "reverse"),
    ("backhaul", "wsmux", "reverse"),
    ("backhaul", "wssmux", "reverse"),
    ("backhaul", "xwsmux", "reverse"),
    ("backhaul", "anytls", "reverse"),
    ("backhaul", "tun/tcp", "reverse"),
    ("backhaul", "tun/ipx-tcp", "reverse"),
    ("backhaul", "tun/ipx-udp", "reverse"),
    ("backhaul", "tun/ipx-icmp", "reverse"),
    ("backhaul", "tun/ipx-gre", "reverse"),
    ("backhaul", "tun/ipx-ipip", "reverse"),
    ("backhaul", "tun/ipx-bip", "reverse"),
    # paqet-plus (All 4 KCP modes)
    ("paqet", "normal", "direct"),
    ("paqet", "fast", "direct"),
    ("paqet", "fast2", "direct"),
    ("paqet", "fast3", "direct"),
    # Kerov-UDP (udp2raw FakeTCP + WireGuard)
    ("kerov-udp", "faketcp+wireguard", "direct"),
]

BENCH_CHUNK = 65536
BENCH_PAYLOAD_SIZE = 48 * BENCH_CHUNK
BENCH_PEER_WAIT = 300
BENCH_CONTROL_TIMEOUT = 300
BENCH_IO_TIMEOUT = 25
BENCH_TRANSFER_LIMIT = 100
TIMED_BLOCK = 4 * BENCH_CHUNK
ECHO_COUNT = 12


def _bench_chunks():
    # Distinct high-entropy chunks. Keep allocation off the hot path after warmup.
    if not hasattr(_bench_chunks, "blocks"):
        _bench_chunks.blocks = tuple(secrets.token_bytes(BENCH_CHUNK)
                                     for _ in range(BENCH_PAYLOAD_SIZE // BENCH_CHUNK))
    return _bench_chunks.blocks


def _bench_transfer_timeout(conn, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Benchmark transfer exceeded its time budget.")
    conn.settimeout(min(remaining, BENCH_IO_TIMEOUT))


def _bench_read_exact(conn, size, *, deadline=None):
    data = bytearray()
    while len(data) < size:
        if deadline is not None:
            _bench_transfer_timeout(conn, deadline)
        chunk = conn.recv(size - len(data))
        if not chunk:
            raise EOFError("Benchmark connection closed before the response was complete.")
        data.extend(chunk)
    return bytes(data)


def _bench_request(conn, command, key):
    if key is None:
        conn.sendall(command)
    else:
        nonce = secrets.token_bytes(16)
        digest = hmac.digest(key, nonce + command, "sha256")
        conn.sendall(command + nonce + digest)


def _handle_bench_echo(conn, key=None, *, timed_stop=None):
    with conn:
        try:
            conn.settimeout(4 if timed_stop is not None else BENCH_IO_TIMEOUT)
            command = _bench_read_exact(conn, 4)
            if key is not None:
                nonce = _bench_read_exact(conn, 16)
                digest = _bench_read_exact(conn, 32)
                if not hmac.compare_digest(digest, hmac.digest(key, nonce + command, "sha256")):
                    return False
            deadline = time.monotonic() + BENCH_TRANSFER_LIMIT
            if command == b"PING":
                conn.sendall(b"PONG")
            elif timed_stop is not None and key is not None and command == b"TDWN":
                conn.sendall(secrets.token_bytes(TIMED_BLOCK))
            elif timed_stop is not None and key is not None and command == b"TUPL":
                _bench_read_exact(conn, TIMED_BLOCK)
                conn.sendall(b"DONE")
            elif timed_stop is not None and key is not None and command == b"STOP":
                timed_stop.set()
                conn.sendall(b"DONE")
            elif command == b"BULK":
                for chunk in _bench_chunks():
                    _bench_transfer_timeout(conn, deadline)
                    conn.sendall(chunk)
            elif command == b"UPLD":
                for _ in range(BENCH_PAYLOAD_SIZE // BENCH_CHUNK):
                    _bench_transfer_timeout(conn, deadline)
                    _bench_read_exact(conn, BENCH_CHUNK, deadline=deadline)
                conn.sendall(b"DONE")
                return True
        except (OSError, EOFError):
            pass
    return False


def _start_echo_sink(port: int, stop_ev: threading.Event):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", port))
        srv.listen(16)
        srv.settimeout(0.5)
        while not stop_ev.is_set():
            try:
                conn, _ = srv.accept()
                threading.Thread(target=_handle_bench_echo, args=(conn,), daemon=True).start()
            except socket.timeout:
                continue


def _balance_speed_exchange(conn, key, command, payload=None):
    from kerov_balance import SAMPLE, signature
    mode = {b"PING": b"P", b"TDWN": b"S", b"TUPL": b"U"}[command]
    nonce = _bench_read_exact(conn, 16)
    conn.sendall(mode + signature(key, nonce + mode))
    if mode == b"U":
        conn.sendall(payload)
    data = _bench_read_exact(conn, SAMPLE) if mode == b"S" else b""
    proof = _bench_read_exact(conn, 32)
    if not hmac.compare_digest(proof, signature(key, nonce + b"R" + mode + data)):
        raise OSError("Invalid group probe response.")


def _measure_echo(dial, key, on_progress=None, on_echo_error=None, *, exchange=None):
    rtts = []
    lost = 0
    if on_progress:
        on_progress("ECHO", 0)
    for attempt in range(ECHO_COUNT):
        if attempt >= 4 and not rtts:
            break
        t0 = time.perf_counter()
        try:
            with dial(6) as conn:
                if exchange:
                    exchange(conn, key, b"PING")
                else:
                    _bench_request(conn, b"PING", key)
                    if _bench_read_exact(conn, 4) != b"PONG":
                        raise OSError("Invalid benchmark response.")
                rtts.append((time.perf_counter() - t0) * 1000.0)
        except (OSError, EOFError) as error:
            lost += 1
            if on_echo_error:
                on_echo_error(error)
        if on_progress:
            on_progress("ECHO", len(rtts))
        if attempt + 1 < ECHO_COUNT:
            time.sleep(0.05)
    return rtts, lost


def speed_measurement(data):
    if not isinstance(data, dict) or set(data) - {"mode", "duration", "streams"}:
        raise ValueError("Invalid throughput settings.")
    if data.get("mode") == "classic":
        return None
    duration = data.get("duration", 10)
    streams = data.get("streams", 8)
    if (data.get("mode", "timed") != "timed" or type(duration) is not int or not 5 <= duration <= 30
            or type(streams) is not int or not 1 <= streams <= 32):
        raise ValueError("Select 5–30 seconds and 1–32 connections.")
    return duration, streams


def _timed_benchmark_phase(dial, key, phase, seconds, streams, on_speed, *, exchange=None):
    command = b"TDWN" if phase == "DOWNLOAD" else b"TUPL"
    started = time.monotonic()
    stop_at = started + seconds
    warm_until = started + min(3, seconds / 4)
    mutex = threading.Lock()
    total = observed = 0
    payload = secrets.token_bytes(TIMED_BLOCK) if command == b"TUPL" else None

    def transfer():
        nonlocal total, observed
        while (remaining := stop_at - time.monotonic()) > 0.02:
            block_started = time.monotonic()
            try:
                with dial(min(3, remaining)) as conn:
                    _bench_transfer_timeout(conn, stop_at)
                    if exchange:
                        exchange(conn, key, command, payload)
                    else:
                        _bench_request(conn, command, key)
                        if payload is None:
                            _bench_read_exact(conn, TIMED_BLOCK, deadline=stop_at)
                        else:
                            conn.sendall(payload)
                            _bench_transfer_timeout(conn, stop_at)
                            if _bench_read_exact(conn, 4, deadline=stop_at) != b"DONE":
                                raise OSError("Unacknowledged upload block.")
                now = time.monotonic()
                if now <= stop_at:
                    with mutex:
                        observed += TIMED_BLOCK
                        if block_started >= warm_until:
                            total += TIMED_BLOCK
            except (OSError, EOFError):
                if time.monotonic() >= stop_at:
                    break
                time.sleep(0.08)

    with ThreadPoolExecutor(max_workers=streams) as pool:
        transfers = [pool.submit(transfer) for _ in range(streams)]
        previous, last = 0, started
        while (remaining := stop_at - time.monotonic()) > 0:
            time.sleep(min(0.4, remaining))
            now = time.monotonic()
            with mutex:
                sample = observed
            if on_speed is not None:
                on_speed(phase, 8e-6 * (sample - previous) / max(0.001, now - last),
                         min(1, (now - started) / seconds), now < warm_until)
            previous, last = sample, now
        for future in transfers:
            future.result()
    return 8e-6 * total / (stop_at - warm_until) if total else None


def _probe_timed(dial, key, measurement, *, on_progress=None, on_speed=None, on_echo_error=None, exchange=None):
    duration, streams = measurement
    try:
        rtts, lost = _measure_echo(dial, key, on_progress, on_echo_error, exchange=exchange)
        if not rtts:
            return None
        if on_progress:
            on_progress("DOWNLOAD", len(rtts))
        down = _timed_benchmark_phase(dial, key, "DOWNLOAD", duration, streams, on_speed, exchange=exchange)
        if on_progress:
            on_progress("UPLOAD", len(rtts), down)
        up = _timed_benchmark_phase(dial, key, "UPLOAD", duration, streams, on_speed, exchange=exchange)
        return {**echo_stats(rtts, lost), "mbps": down or 0, "ul_mbps": up or 0,
                "duration": duration, "streams": streams,
                **({"reason": "Timed data transfer did not complete in both directions."} if down is None or up is None else {})}
    finally:
        if exchange is None:
            try:
                with dial(2) as conn:
                    _bench_request(conn, b"STOP", key)
                    _bench_read_exact(conn, 4)
            except (OSError, EOFError):
                pass


def _probe_local_port(port: int, *, dial=None, key=None, on_progress=None, on_echo_error=None, on_speed=None):
    if dial is None:
        def dial(timeout):
            return socket.create_connection(("127.0.0.1", port), timeout=timeout)

    rtts, lost = _measure_echo(dial, key, on_progress, on_echo_error)
    if not rtts:
        return None

    dl_mbps = 0.0
    ul_mbps = 0.0
    commands = (b"BULK", b"UPLD")
    for command, phase in zip(commands, ("DOWNLOAD", "UPLOAD")):
        if on_progress:
            on_progress(phase, len(rtts), dl_mbps if phase == "UPLOAD" else None)
        try:
            t0 = time.perf_counter()
            with dial(10) as conn:
                deadline = time.monotonic() + BENCH_TRANSFER_LIMIT
                _bench_transfer_timeout(conn, deadline)
                _bench_request(conn, command, key)
                if command == b"BULK":
                    last_sample = time.perf_counter()
                    last_bytes = 0
                    for offset in range(BENCH_CHUNK, BENCH_PAYLOAD_SIZE + 1, BENCH_CHUNK):
                        _bench_transfer_timeout(conn, deadline)
                        _bench_read_exact(conn, BENCH_CHUNK, deadline=deadline)
                        if on_speed is not None:
                            sampled = time.perf_counter()
                            elapsed = sampled - last_sample
                            if elapsed >= 0.25 or offset == BENCH_PAYLOAD_SIZE:
                                mbps = (offset - last_bytes) * 8 / (max(0.001, elapsed) * 1_000_000)
                                on_speed(phase, mbps, offset / BENCH_PAYLOAD_SIZE)
                                last_bytes, last_sample = offset, sampled
                else:
                    for payload in _bench_chunks():
                        _bench_transfer_timeout(conn, deadline)
                        conn.sendall(payload)
                    _bench_transfer_timeout(conn, deadline)
                    if _bench_read_exact(conn, 4) != b"DONE":
                        raise OSError("The peer did not acknowledge the upload.")
            rate = (BENCH_PAYLOAD_SIZE * 8.0) / (max(time.perf_counter() - t0, 0.001) * 1_000_000.0)
            if phase == "DOWNLOAD":
                dl_mbps = rate
            else:
                ul_mbps = rate
                if on_speed is not None:
                    on_speed(phase, rate, 1)
        except (OSError, EOFError) as error:
            if on_echo_error:
                on_echo_error(error)

    return {
        **echo_stats(rtts, lost), "mbps": dl_mbps, "ul_mbps": ul_mbps,
    }


def _spawn_bench_proc(
    engine: str, transport: str, side: str, iran_ip: str, foreign_ip: str,
    tport: int, fport: int, secret: str, tmpdir: Path, spoof_opts=None, direction="reverse"
):
    if engine == "brokennode":
        if not os.path.exists(core_executable("brokennode")):
            return None
        server_side = "foreign" if direction == "direct" else "iran"
        role = "server" if side == server_side else "client"
        if transport.startswith("spoof/"):
            cproto = transport.split("/", 1)[1]
            if not spoof_opts or not spoof_opts.get("w1") or not spoof_opts.get("w2"):
                return None
            run_cmd("ip link del kspbench0 2>/dev/null || true; ip link del bhbench0 2>/dev/null || true; ip link del dcbench0 2>/dev/null || true")
            local_ip, peer_ip = (iran_ip, foreign_ip) if side == "iran" else (foreign_ip, iran_ip)
            s_src, s_dst = (spoof_opts["w1"], spoof_opts["w2"]) if side == "iran" else (spoof_opts["w2"], spoof_opts["w1"])
            tl, trr = ("10.10.29.1", "10.10.29.2") if role == "server" else ("10.10.29.2", "10.10.29.1")
            cfg = {
                "mode": role, "transport": "spoof", "log_level": "error",
                "spoof_local_ip": local_ip, "spoof_peer_ip": peer_ip,
                "spoof_src": s_src, "spoof_dst": s_dst,
                "carrier_proto": cproto, "carrier_port": tport,
                "tun_name": "kspbench0", "tun_local": tl, "tun_remote": trr, "mtu": 1320,
            }
            if role == "server":
                cfg["ports"] = [f"{fport}={fport}/tcp"]
            p = tmpdir / f"bn-spoof-{cproto}.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            return subprocess.Popen([core_executable("brokennode"), "-c", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        cfg = {
            "mode": role, "transport": transport, "token": secret[:24],
            "keepalive": 10, "kcp_mode": "fast", "kcp_data": 10, "kcp_parity": 3, "log_level": "error"
        }
        if role == "server":
            cfg["bind_addr"] = f"0.0.0.0:{tport}"
            cfg["ports"] = [f"{fport}={fport}/tcp"]
        else:
            cfg["remote_addr"] = f"{iran_ip}:{tport}"
            cfg["target_host"] = "127.0.0.1"
        p = tmpdir / f"bn-{transport}.json"
        p.write_text(json.dumps(cfg), encoding="utf-8")
        return subprocess.Popen([core_executable("brokennode"), "-c", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if engine == "dagger":
        if not os.path.exists(BINS["dagger"]):
            return None
        role = "server" if side == "iran" else "client"
        is_tun = transport.startswith("tun/")
        tun_prof = transport.split("/", 1)[1] if is_tun else ""
        actual_tr = "tun" if is_tun else ("quantum" if transport == "quantum-gaming" else transport)
        cfg = {"mode": role, "transport": actual_tr, "psk": secret, "profile_id": "kerov-bench", "log_level": "error"}

        if role == "server":
            listener = {
                "addr": f"0.0.0.0:{tport}",
                "transport": actual_tr,
                "maps": [{"type": "tcp", "bind": f"0.0.0.0:{fport}", "target": f"127.0.0.1:{fport}"}],
            }
            if actual_tr in ("wss", "https", "xhttps"):
                cert, key = gen_self_signed_cert("dc-bench", "daggerconnect.local")
                if actual_tr == "xhttps":
                    cfg["cert_file"], cfg["key_file"] = cert, key
                else:
                    listener["cert_file"], listener["key_file"] = cert, key
            cfg["listeners"] = [listener]
            cfg["socks5"] = {"enabled": False, "bind": ""}
        else:
            if actual_tr == "tun":
                cfg["paths"] = [{"transport": "tun", "addr": f"{iran_ip}:{tport}", "retry_interval": 1, "dial_timeout": 8}]
            else:
                cfg["paths"] = [{"transport": actual_tr, "addr": f"{iran_ip}:{tport}", "connection_pool": 4, "retry_interval": 1, "dial_timeout": 4}]

        if actual_tr in ("ws", "wss"):
            cfg["ws_settings"] = {"path": "/ws"}
        elif actual_tr in ("http", "https"):
            cfg["http_settings"] = {"fake_domain": "www.google.com", "path": "/search"}
        elif actual_tr == "quantum":
            cfg["quantum"] = {"mtu": 1350, "block": "aes"}
            if transport == "quantum-gaming":
                cfg["quantum"]["profile"] = "gaming"
        elif actual_tr in ("xhttp", "xhttps"):
            xh = {
                "path": "/api/v2", "mode": "auto", "up_max_bytes": 65536, "up_concurrency": 2,
                "buffer_bytes": 32768, "separate_conns": True, "probe_ms": 4000, "socket_buf_bytes": 131072,
            }
            if role == "client":
                xh["allow_insecure_tls"] = True
            cfg["xhttp"] = xh
        elif actual_tr == "tun":
            run_cmd("ip link del dcbench0 2>/dev/null || true")
            tl, trr = ("10.90.9.1", "10.90.9.2") if role == "server" else ("10.90.9.2", "10.90.9.1")
            lip = iran_ip if role == "server" else get_public_ip()
            dip = foreign_ip if role == "server" else iran_ip
            cfg["tun"] = {
                "encapsulation": "ipx", "name": "dcbench0",
                "local_addr": tl, "remote_addr": trr,
                "encrypt": True, "heartbeat_sec": 10, "idle_timeout_sec": 60,
            }
            ipx = {"mode": role, "profile": tun_prof, "listen_ip": lip, "dst_ip": dip, "sock_buf": 0}
            if tun_prof in ("tcp", "udp"):
                ipx["l4_port"] = tport
            cfg["ipx"] = ipx

        safe_name = transport.replace("/", "-")
        p = tmpdir / f"dc-{safe_name}.json"
        p.write_text(json.dumps(cfg), encoding="utf-8")
        env = os.environ.copy()
        env.update({"DC_CHANNEL": "offline", "DC_VERSION": "v4.3.1", "DC_SERVER_PUBLIC_IP": iran_ip})
        return subprocess.Popen([BINS["dagger"], "-c", str(p)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if engine == "backhaul":
        if not os.path.exists(core_executable("backhaul")):
            return None
        role = "server" if side == "iran" else "client"
        is_tun = transport.startswith("tun/")
        is_ipx = transport.startswith("tun/ipx-")
        ipx_prof = transport.split("tun/ipx-", 1)[1] if is_ipx else ""
        actual_tr = "tun" if is_tun else transport

        lines = []
        if not is_ipx:
            if role == "server":
                lines += ["[listener]", f'bind_addr = ":{tport}"', ""]
            else:
                lines += ["[dialer]", f'remote_addr = "{iran_ip}:{tport}"', "dial_timeout = 5", "retry_interval = 1", ""]

        lines += ["[transport]", f'type = "{actual_tr}"']
        if not is_ipx:
            lines += ["nodelay = true", "keepalive_period = 40"]
            if role == "client" and not is_tun:
                lines.append("connection_pool = 4")
        lines += ["heartbeat_interval = 10", "heartbeat_timeout = 25", ""]

        if is_tun:
            run_cmd("ip link del bhbench0 2>/dev/null || true")
            tl, trr = ("10.10.28.1/24", "10.10.28.2/24") if role == "server" else ("10.10.28.2/24", "10.10.28.1/24")
            lines += [
                "[tun]",
                f'encapsulation = "{"ipx" if is_ipx else "tcp"}"',
                'name = "bhbench0"',
                f'local_addr = "{tl}"',
                f'remote_addr = "{trr}"',
                f'health_port = {tport + 1000}',
                f'mtu = {1320 if is_ipx else 1500}',
                "",
            ]

        if is_ipx:
            net = detect_net_info()
            lip = iran_ip if role == "server" else net["ip"]
            dip = foreign_ip if role == "server" else iran_ip
            lines += [
                "[ipx]",
                f'mode = "{role}"',
                f'profile = "{ipx_prof}"',
                f'listen_ip = "{lip}"',
                f'dst_ip = "{dip}"',
                f'interface = "{net["iface"]}"',
            ]
            if ipx_prof == "icmp":
                lines += ["icmp_type = 0", "icmp_code = 0"]
            lines.append("")

        if actual_tr.endswith("mux"):
            lines += ["[mux]", "mux_version = 2", "mux_framesize = 32768", "mux_recievebuffer = 4194304", "mux_streambuffer = 2097152", "mux_concurrency = 8", ""]

        lines.append("[security]")
        if is_ipx:
            psk_b64 = base64.b64encode(secret[:32].encode("ascii")).decode("ascii")
            lines += [
                "enable_encryption = true",
                'algorithm = "aes-256-gcm"',
                f'psk = "{psk_b64}"',
                "kdf_iterations = 10000",
            ]
        else:
            lines.append(f'token = "{secret[:24]}"')
        lines.append("")

        if actual_tr in ("anytls", "wss", "wssmux"):
            lines.append("[tls]")
            if actual_tr == "anytls":
                lines.append('sni = "www.digikala.com"')
            if role == "server":
                cert, key = gen_self_signed_cert("bh-bench", "www.digikala.com")
                lines += [f'tls_cert = "{cert}"', f'tls_key = "{key}"']
            lines.append("")

        lines += [
            "[tuning]", "auto_tuning = true", 'tuning_profile = "balanced"', "workers = 0",
            f'channel_size = {10000 if is_tun else 4096}',
        ]
        if is_ipx:
            lines += ["batch_size = 2048", "so_sndbuf = 0"]
        else:
            lines += ["tcp_mss = 0", "so_rcvbuf = 0", "so_sndbuf = 0"]
        if not is_tun and not is_ipx:
            lines += ['buffer_profile = "balanced"', "read_timeout = 120"]
        lines.append("")

        lines += ["[logging]", 'log_level = "error"', ""]
        if role == "server":
            lines.append("[ports]")
            if is_tun:
                lines.append('forwarder = "backhaul"')
            lines += [f'mapping = ["{fport}={fport}"]', ""]

        safe_name = transport.replace("/", "-")
        p = tmpdir / f"bh-{safe_name}.toml"
        p.write_text("\n".join(lines), encoding="utf-8")
        return subprocess.Popen([core_executable("backhaul"), "-c", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if engine == "paqet":
        if not os.access(BINS["paqet"], os.X_OK):
            raise FileNotFoundError(f"paqet-plus core missing or not executable: {BINS['paqet']}")
        role = "client" if side == "iran" else "server"
        net = detect_net_info()
        cfg = {
            "role": role, "log": {"level": "error"},
            "network": {"interface": net["iface"], "ipv4": {"addr": f"{net['ip']}:{tport if role == 'server' else 0}", "router_mac": net["mac"]}, "pcap": {"sockbuf": 16777216}},
            "transport": {"protocol": "kcp", "conn": 4, "kcp": {"mode": transport, "mtu": 1250, "key": secret[:32], "block": "aes-128-gcm", "sndwnd": 1024, "rcvwnd": 1024, "smuxbuf": 16777216, "streambuf": 4194304, "dshard": 0, "pshard": 0}}
        }
        if role == "client":
            cfg["server"] = {"addr": f"{foreign_ip}:{tport}"}
            cfg["forward"] = [{"listen": f"127.0.0.1:{fport}", "target": f"127.0.0.1:{fport}", "protocol": "tcp"}]
        else:
            run_cmd(f"iptables -t raw -C PREROUTING -p tcp --dport {tport} -j NOTRACK 2>/dev/null || iptables -t raw -A PREROUTING -p tcp --dport {tport} -j NOTRACK 2>/dev/null || true")
            run_cmd(f"iptables -t raw -C OUTPUT -p tcp --sport {tport} -j NOTRACK 2>/dev/null || iptables -t raw -A OUTPUT -p tcp --sport {tport} -j NOTRACK 2>/dev/null || true")
            run_cmd(f"iptables -t mangle -C OUTPUT -p tcp --sport {tport} --tcp-flags RST RST -j DROP 2>/dev/null || iptables -t mangle -A OUTPUT -p tcp --sport {tport} --tcp-flags RST RST -j DROP 2>/dev/null || true")
        p = tmpdir / f"pq-{transport}.yaml"
        p.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
        return subprocess.Popen([BINS["paqet"], "run", "-c", str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    return None

def _load_watchdog_cfg() -> dict:
    if WATCHDOG_CFG.exists():
        try:
            config = json.loads(WATCHDOG_CFG.read_text(encoding="utf-8"))
            if isinstance(config, dict):
                return config
        except (OSError, ValueError):
            pass
    return {"interval": 30, "tg_token": "", "tg_chat_id": ""}


def _save_watchdog_cfg(cfg: dict):
    WATCHDOG_CFG.parent.mkdir(parents=True, exist_ok=True)
    _write_private_json(WATCHDOG_CFG, cfg)


def send_telegram_alert(text: str) -> bool:
    cfg = _load_watchdog_cfg()
    token, chat_id = cfg.get("tg_token", "").strip(), cfg.get("tg_chat_id", "").strip()
    if not token or not chat_id:
        return False
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status == 200
    except Exception:
        return False


def _save_bench_history(entry: dict):
    BENCH_HISTORY.parent.mkdir(parents=True, exist_ok=True)
    with (BENCH_HISTORY.parent/".history.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        hist = read_history()
        _write_private_json(BENCH_HISTORY, [entry,*hist][:100])


def read_history():
    try:
        raw = json.loads(BENCH_HISTORY.read_text())
        if not isinstance(raw,list):
            return []
        return [row for row in raw if isinstance(row,dict)
                and isinstance(row.get("winner") or row.get("measurement"),dict)][:100]
    except (ValueError,OSError):
        return []


def _show_bench_history():
    render_header()
    if not BENCH_HISTORY.exists():
        console.print("[yellow]No benchmark history recorded yet.[/]")
        pause()
        return
    hist = read_history()
    if not hist:
        console.print(Text("No readable results yet.", style=WARN_C))
        pause()
        return
    if console.width < 94 or _compact():
        for record in hist:
            m = record.get("winner") or record["measurement"]
            console.print(Text(f"{record.get('ts','—')} · {record.get('mode','—')}",style=ACCENT))
            console.print(Text(f"{record.get('foreign_ip','—')} · {m.get('engine','—')} / {m.get('transport','—')}"))
            if m.get("mbps") or m.get("ul_mbps"):
                console.print(_rate_pair(m.get("mbps"), m.get("ul_mbps"), "Mbps"))
            console.print(Text(f"RTT {m.get('rtt',0):.1f} ms · Loss {m.get('loss',0):.1f}%",style=MUTED))
        pause()
        return
    tbl = _cli_table(title=_section_title("BENCHMARK HISTORY · LAST 100"), box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}", expand=True)
    tbl.add_column("Date & Time", style="dim")
    tbl.add_column("Peer IP", style="white")
    tbl.add_column("Mode", style="yellow")
    tbl.add_column("Engine / Transport", style="bold green")
    tbl.add_column("DL / UL", style="cyan")
    tbl.add_column("RTT", style="white")
    for h in hist:
        w = h.get("winner") or h.get("measurement", {})
        method = Text(f"{w.get('engine', '-')} / {w.get('transport', '-')}")
        if w.get("engine") == "kerov-udp" and w.get("display_status", "ESTIMATE") == "ESTIMATE":
            method.append(" · estimate", style=WARN_C)
        tbl.add_row(
            h.get("ts", "-"),
            h.get("foreign_ip", "-"),
            h.get("mode", "full"),
            method,
            _rate_pair(w.get("mbps"), w.get("ul_mbps"), "Mbps"),
            f"{w.get('rtt',0):.1f} ms",
        )
    console.print(tbl)
    pause()


def _quick_deploy_winner(best: dict, iran_ip: str, foreign_ip: str, spoof_opts=None):
    eng = best["engine"]
    tr = best["transport"]
    console.print(_cli_panel(
        f"[bold green]1-CLICK DEPLOY WINNER:[/] [bold white]{eng.upper()}[/] → [bold cyan]{tr}[/]\n"
        f"[dim]Iran IP: {iran_ip}   Foreign IP: {foreign_ip}[/]",
        border_style="green", box=box.ROUNDED
    ))
    name = Prompt.ask("Tunnel Instance Name", default=f"win-{eng[:2]}{secrets.randbelow(90)+10}").strip()
    name = "".join(c for c in name if c.isalnum() or c in "-_") or "winner"
    _protect_instance_name(name)
    if eng == "overal":
        from kerov_overal import deploy, pair_ssh
        cfg = wizard_overal(name, iran_ip, transport=tr)
        target = cfg.pop("_overal_ssh_target", None)
        bundle = cfg.pop("_overal_ssh_bundle", "")
        link = iran_sync_link(cfg)
        service = deploy(cfg, "iran", link)
        console.print(Text(f"Started {service}", style=OK_C))
        if target:
            try:
                console.print(Text(pair_ssh(cfg, target, bundle), style=OK_C))
            except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
                console.print(Text(f"Foreign setup failed. Use the sync link to pair manually. {operation_error(error)}", style=WARN_C))
        print_copyable_link("WINNER AUTO-SYNC LINK READY", link, "Apply this link on Foreign via Create Tunnel.")
        return
    if eng == "rakhsh":
        from kerov_rakhsh import deploy
        addresses = best.get("ipv6") or (iran_ip,foreign_ip)
        cfg = wizard_rakhsh(name, *addresses, best["direction"], transport=tr)
        link = iran_sync_link(cfg)
        service = deploy(cfg, "iran", link)
        console.print(Text(f"Started {service}", style=OK_C))
        print_copyable_link("WINNER AUTO-SYNC LINK READY", link, "Apply this link on Foreign via Create Tunnel.")
        return
    if eng in ADDED_ENGINES:
        cfg = wizard_icmp(name, iran_ip, foreign_ip)
        link = encode_link("kerov", cfg)
        service = deploy_added_engine(cfg, "iran", link)
        console.print(Text(f"Started {service}", style=OK_C))
        print_copyable_link("WINNER AUTO-SYNC LINK READY", link, "Apply this link on Foreign via Create Tunnel.")
        return
    ports = ask_port_mappings()

    if eng == "brokennode":
        if tr.startswith("spoof/"):
            cproto = tr.split("/", 1)[1]
            cfg = {
                "name": name, "engine": "brokennode", "direction": best["direction"], "transport": "spoof",
                "iran_ip": iran_ip, "foreign_ip": foreign_ip,
                "spoof_w1": spoof_opts["w1"], "spoof_w2": spoof_opts["w2"],
                "carrier_proto": cproto, "carrier_port": 6262, "mtu": 1320, "ttl_jitter": False,
                "ports": ports, "passkey": ""
            }
        else:
            tport = IntPrompt.ask("Tunnel Listen Port on Iran", default=8443)
            cfg = {
                "name": name, "engine": "brokennode", "direction": "reverse", "transport": tr,
                "iran_ip": iran_ip, "tunnel_port": tport, "token": secrets.token_hex(12),
                "preset": [10, "fast", 10, 3], "extra": {"links": 4} if tr in ("mtcp", "mtcpobf") else {},
                "ports": ports, "passkey": ""
            }
        slink = encode_link("kerov", cfg)
        svc = deploy_brokennode(cfg, "iran", slink)
    elif eng == "dagger":
        tport = IntPrompt.ask("Tunnel Port", default=8443)
        if tr.startswith("tun/"):
            prof = tr.split("/", 1)[1]
            extra = {"pool": 6, "tun_profile": prof, "tun_l4_port": tport, "foreign_ip": foreign_ip, "tun_name": device_name("dc", name), "heartbeat_sec": 10, "idle_timeout_sec": 90}
            actual_tr = "tun"
        else:
            extra = {"pool": 6}
            actual_tr = tr
        cfg = {
            "name": name, "engine": "dagger", "direction": "reverse", "transport": actual_tr,
            "iran_ip": iran_ip, "tunnel_port": tport,
            "psk": secrets.token_hex(32), "profile_id": f"kerov-{name}",
            "extra": extra, "ports": ports, "socks5_enabled": False, "socks5_bind": ""
        }
        slink = encode_link("kerov", cfg)
        svc = deploy_dagger(cfg, "iran", slink)
    elif eng == "backhaul":
        tport = IntPrompt.ask("Tunnel Listen Port on Iran", default=8443)
        oct3 = secrets.randbelow(200) + 20
        extra = {"nodelay": True, "connection_pool": 8, "mux_version": 2, "mux_concurrency": 8, "tls_sni": "www.digikala.com", "tuning_profile": "balanced", "buffer_profile": "balanced"}
        actual_tr = tr
        if tr.startswith("tun/"):
            actual_tr = "tun"
            is_ipx = tr.startswith("tun/ipx-")
            extra.update({
                "tun_encapsulation": "ipx" if is_ipx else "tcp",
                "tun_name": device_name("bh", name),
                "tun_iran_cidr": f"10.10.{oct3}.1/24",
                "tun_foreign_cidr": f"10.10.{oct3}.2/24",
                "tun_health_port": 1234,
                "tun_mtu": 1320 if is_ipx else 1500,
                "forwarder": "backhaul",
            })
            if is_ipx:
                extra.update({"ipx_profile": tr.split("tun/ipx-", 1)[1], "foreign_ip": foreign_ip, "enable_encryption": True, "algorithm": "aes-256-gcm", "kdf_iterations": 100000})
        cfg = {
            "name": name, "engine": "backhaul", "direction": "reverse", "transport": actual_tr,
            "iran_ip": iran_ip, "tunnel_port": tport,
            "token": secrets.token_hex(16), "psk": base64.b64encode(secrets.token_bytes(32)).decode("ascii"),
            "extra": extra, "ports": ports
        }
        slink = encode_link("kerov", cfg)
        svc = deploy_backhaul(cfg, "iran", slink)
    elif eng == "paqet":
        tport = IntPrompt.ask("Foreign Server Listen Port", default=9999)
        key = run_cmd(f"{BINS['paqet']} secret").stdout.strip() or secrets.token_hex(32)
        cfg = {
            "name": name, "engine": "paqet", "direction": "direct",
            "transport": f"raw-kcp/{tr}", "iran_ip": iran_ip, "foreign_ip": foreign_ip,
            "tunnel_port": tport, "kcp_mode": tr, "block": "aes-128-gcm", "mtu": 1250,
            "conn": 8, "fec": False, "key": key, "ports": ports, "socks5_addr": ""
        }
        slink = encode_link("kerov", cfg)
        svc = deploy_paqet(cfg, "iran", slink)
    else:
        cfg = wizard_kerov_udp(name, iran_ip, foreign_ip)
        slink = encode_link("kerov", cfg)
        svc = deploy_kerov_udp(cfg, "iran", slink)

    time.sleep(1.5)
    st = run_cmd(["systemctl", "is-active", svc]).stdout.strip()
    console.print(f"\n[bold green]✔ Winner '{name}' deployed on Iran![/]  Service: [cyan]{svc}[/]  Status: [bold]{st.upper()}[/]")
    print_copyable_link(
        "WINNER AUTO-SYNC LINK READY",
        slink,
        "Paste this exact single line on your FOREIGN server (Create Tunnel -> Option 2):"
    )


def _socks_bench_connection(local_port, address, port, timeout, *, proxy_host="127.0.0.1"):
    conn = socket.create_connection((proxy_host, local_port), timeout=timeout)
    try:
        conn.sendall(b"\x05\x01\x00")
        if _bench_read_exact(conn, 2) != b"\x05\x00":
            raise OSError("The tunnel SOCKS5 listener declined unauthenticated negotiation.")
        conn.sendall(b"\x05\x01\x00\x01" + ipaddress.IPv4Address(address).packed + port.to_bytes(2, "big"))
        header = _bench_read_exact(conn, 4)
        if header[:3] != b"\x05\x00\x00":
            raise OSError(f"SOCKS5 CONNECT to {address}:{port} failed (reply {header[1]}).")
        if header[3] == 3:
            address_size = _bench_read_exact(conn, 1)[0]
        else:
            address_size = {1: 4, 4: 16}.get(header[3])
            if address_size is None:
                raise OSError("Invalid reply from the tunnel SOCKS5 listener.")
        _bench_read_exact(conn, address_size + 2)
        return conn
    except (Exception, KeyboardInterrupt):
        conn.close()
        raise


def _bind_bench_device(sock, device):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,15}", device):
        raise ValueError("Invalid TUN interface name.")
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, os.fsencode(device) + b"\0")


def _dial_bench_tun(device, source, target, port, timeout):
    conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        _bind_bench_device(conn, device)
        conn.settimeout(timeout)
        conn.bind((source, 0))
        conn.connect((target, port))
        return conn
    except (OSError, ValueError, KeyboardInterrupt):
        conn.close()
        raise


def _managed_speed_case(tunnel, cfg):
    from kerov_balance_auto import CASES
    case = (cfg.get("engine"), cfg.get("kcp_mode", cfg.get("transport")) if cfg.get("engine") == "paqet"
            else cfg.get("transport"), cfg.get("direction"))
    entry_role = {"ctunnel":"iran", "rakhsh":"iran", "overal":"iran", "paqet":"client"}.get(tunnel["engine"], "server")
    return case if (case in CASES and tunnel["role"] == entry_role
                    and tunnel["engine"] != "gretap-ipsec" and cfg.get("iran_ip")) else None


def _speed_trial_config(spec, port, key):
    from kerov_balance_auto import TRIAL_PORTS, route_config
    if not isinstance(spec, dict) or spec.get("carrier") not in TRIAL_PORTS:
        raise ValueError("Invalid isolated speed-test carrier port.")
    from kerov_rakhsh import DATAGRAMS
    transport, engine = spec["transport"], spec["engine"]
    ipv6 = (spec["iran"],spec["foreign"]) if (engine,transport) == ("rakhsh","shabdiz-gre6") else None
    return route_config(transport, f"kb-{key[:12]}-1", spec["iran"], spec["foreign"],
                        spec["carrier"], spec["bind"], port, None, None, key,
                        engine=engine, direction=spec["direction"], ipv6=ipv6,
                        protocol="udp" if engine == "rakhsh" and transport in DATAGRAMS else "tcp")


def _isolated_speed_trial(tunnel, cfg, port, key):
    from kerov_balance_auto import TRIAL_PORTS, free_port, has_carrier_port
    engine, transport, direction = _managed_speed_case(tunnel, cfg)
    start = secrets.randbelow(len(TRIAL_PORTS))
    candidates = tuple(TRIAL_PORTS)[start:] + tuple(TRIAL_PORTS)[:start]
    carrier = next((value for value in candidates if has_carrier_port(value)), None)
    if carrier is None:
        raise ValueError("No temporary carrier port available in 49200–49263.")
    foreign = cfg.get("foreign_ip") or Prompt.ask("Foreign server public IPv4").strip()
    if (engine, transport) == ("rakhsh", "shabdiz-gre6"):
        from kerov_rakhsh import peer_ip
        iran, foreign = peer_ip(cfg["iran_ip"], transport), peer_ip(foreign, transport)
    else:
        iran, foreign = _added_ipv4(cfg["iran_ip"]), _added_ipv4(foreign)
    spec = dict(engine=engine, transport=transport, direction=direction, carrier=carrier,
                bind=free_port({carrier, port}, guarded=True), iran=iran, foreign=foreign)
    _speed_trial_config(spec, port, key)
    return spec


def _managed_speed_config(tunnel):
    from kerov_balance import configured_forwards
    try:
        cfg = decode_link(tunnel.get("sync_link", ""), "kerov")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zlib.error):
        cfg = {key:tunnel[key] for key in ("name", "engine", "direction", "transport")}
    try:
        installed = configured_forwards(sys.modules[__name__], tunnel)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError):
        installed = None
    if installed is not None:
        cfg["ports"] = installed
    return cfg


def _managed_bench_path(tunnel, cfg, *, dagger_tun=None):
    engine, role = tunnel["engine"], tunnel["role"]
    if dagger_tun is not None:
        source = str(ipaddress.IPv4Interface(dagger_tun["local_addr"]).ip)
        target = str(ipaddress.IPv4Interface(dagger_tun["remote_addr"]).ip)
        echo_port = _added_port({"port": IntPrompt.ask("Unused peer TUN echo TCP port", default=49500)}, "port")
        return target, echo_port, lambda timeout: _dial_bench_tun(dagger_tun["name"], source, target, echo_port, timeout)
    if engine == "icmp":
        if role != "client":
            raise ValueError("Start the benchmark from this tunnel's SOCKS5 client.")
        echo_port = _added_port({"port": IntPrompt.ask("Unused peer echo TCP port", default=49500)}, "port")
        proxy_port = _added_port(cfg, "socks_port")
        return "127.0.0.1", echo_port, (
            lambda timeout: _socks_bench_connection(proxy_port, "127.0.0.1", echo_port, timeout)
        )
    if engine == "tailscale":
        from kerov_tailscale import address as tailnet_ip, connect_tcp
        target = tailnet_ip(cfg["foreign_ip"])
        echo_port = _added_port({"port": IntPrompt.ask("Unused peer Tailnet echo TCP port", default=49500)}, "port")
        return target, echo_port, lambda timeout: connect_tcp(target, echo_port, timeout)
    if engine == "ctunnel" and cfg["transport"] not in CTUNNEL_L4:
        peer = "foreign" if role == "iran" else "iran"
        address = _added_ipv4(cfg.get(f"ct_{peer}_tun") or f"10.77.{int(cfg['ct_index'])}.{1 if peer == 'iran' else 2}")
        echo_port = _added_port({"port": IntPrompt.ask("Unused peer echo TCP port", default=49500)}, "port")
        return address, echo_port, lambda timeout: socket.create_connection((address, echo_port), timeout=timeout)
    if engine in ("gretap-ipsec", "kerov-udp") and not cfg.get("balance_local"):
        field = "wg_ip" if engine == "kerov-udp" else "tun_ip"
        device = tunnel.get("interface") or ("kwg" if engine == "kerov-udp" else "kgt") + tunnel["name"][:8]
        side = "iran" if role == "client" else "foreign"
        peer = "foreign" if side == "iran" else "iran"
        local, address = _added_ipv4(cfg[f"{side}_{field}"]), _added_ipv4(cfg[f"{peer}_{field}"])
        echo_port = _added_port({"port": IntPrompt.ask("Unused peer tunnel echo TCP port", default=49500)}, "port")
        return address, echo_port, lambda timeout: _dial_bench_tun(device, local, address, echo_port, timeout)
    if engine == "ctunnel" and role != "iran":
        raise ValueError("Start the C-Tunnel Layer 4 benchmark on Iran, where the ports are forwarded.")
    from kerov_balance import tunnel_forwards
    mappings = [row for row in tunnel_forwards(tunnel, cfg) if row["proto"] in ("tcp", "both")]
    if not mappings:
        raise ValueError("Create a TCP mapping to an unused peer port for this benchmark.")
    for number, mapping in enumerate(mappings, 1):
        console.print(f"  {number}. TCP {mapping['bind']} → peer TCP {mapping['target']}")
    choices = [str(i) for i in range(1, len(mappings) + 1)]
    choice = Prompt.ask("Select a mapping with an unused target port", choices=choices, default="1")
    mapping = mappings[int(choice) - 1]
    return "127.0.0.1", mapping["target"], (
        lambda timeout: socket.create_connection(("127.0.0.1", mapping["bind"]), timeout=timeout)
    )


def _serve_managed_benchmark(cfg):
    if trial := cfg.get("isolated"):
        from kerov_balance_auto import temporary_route
        key = _added_secret(cfg["secret"], 64)
        port = _added_port(cfg, "echo_port")
        path = _speed_trial_config(trial, port, key)
        if cfg.get("echo_ip") != "127.0.0.1" or cfg.get("echo_iface"):
            raise ValueError("The isolated speed test must use peer loopback.")
        testing_udp = path["ports"][0]["proto"] == "udp"
        if (cfg.get("udp") is True) != testing_udp:
            raise ValueError("The test protocol does not match the isolated carrier.")
        with tempfile.TemporaryDirectory(prefix="kerov-speed-") as directory, temporary_route(path, "foreign", Path(directory)):
            _serve_managed_benchmark({k:v for k,v in cfg.items() if k != "isolated"})
        return
    address = ipaddress.IPv4Address(cfg["echo_ip"])
    if cfg.get("tailnet") is True:
        from kerov_tailscale import address as tailnet_ip, status
        local = status()
        if local["state"] != "Running" or tailnet_ip(str(address)) not in local["addresses"] or cfg.get("echo_iface"):
            raise ValueError("The peer echo address must be a local, connected Tailscale IPv4 address.")
    elif address != ipaddress.IPv4Address("127.0.0.1") and not any(address in net for net in PRIVATE_V4_NETWORKS):
        raise ValueError("The managed benchmark echo endpoint must use loopback or private TUN IPv4.")
    port = _added_port(cfg, "echo_port")
    key = bytes.fromhex(_added_secret(cfg["secret"], 64))
    if cfg.get("udp") is True:
        from kerov_balance_auto import udp_trial_echo
        if str(address) != "127.0.0.1" or cfg.get("echo_iface") or cfg.get("timed"):
            raise ValueError("The authenticated UDP echo uses peer loopback.")
        with udp_trial_echo(port, key, allow_finish=True, sample=True) as stopped:
            console.print(Text(f"UDP peer echo ready on {address}:{port}. Waiting up to five minutes."))
            stopped.wait(BENCH_PEER_WAIT)
        return
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if cfg.get("echo_iface"):
            _bind_bench_device(server, cfg["echo_iface"])
        try:
            server.bind((str(address), port))
        except OSError as error:
            if error.errno == errno.EADDRINUSE:
                raise ValueError(f"Peer echo port {address}:{port} is already in use. Choose an unused echo port or an isolated speed test.") from error
            raise
        timed = cfg.get("timed") is True
        server.listen(64 if timed else 8)
        console.print(f"[green]Peer echo ready on {address}:{port}.[/] Waiting up to 5 minutes.")
        deadline = time.monotonic() + BENCH_PEER_WAIT
        if timed:
            _serve_timed_echo(server, key, deadline)
            return
        while (remaining := deadline - time.monotonic()) > 0:
            server.settimeout(remaining)
            try:
                conn, _ = server.accept()
            except socket.timeout:
                break
            if _handle_bench_echo(conn, key):
                console.print("[green]Benchmark traffic complete. Results are on the probing server.[/]")
                return
        console.print("[yellow]Peer echo session expired.[/]")


def _serve_timed_echo(server, key, deadline):
    stop = threading.Event()
    slots = threading.BoundedSemaphore(36)

    def serve(conn):
        try:
            _handle_bench_echo(conn, key, timed_stop=stop)
        finally:
            slots.release()

    server.settimeout(0.25)
    with ThreadPoolExecutor(max_workers=36) as pool:
        while not stop.is_set() and time.monotonic() < deadline:
            try:
                conn, _ = server.accept()
            except socket.timeout:
                continue
            if slots.acquire(blocking=False):
                pool.submit(serve, conn)
            else:
                conn.close()
    console.print("[green]Benchmark traffic complete.[/]" if stop.is_set()
                  else "[yellow]Peer echo session expired.[/]")


ADDED_BENCH_CASES = [("icmp", "icmp", "direct"), *RAKHSH_BENCH_CASES, *OVERAL_CASES]

MATRIX_BENCH_CASES = BASE_BENCH_CASES + ADDED_BENCH_CASES
SYNCHRONIZED_BENCH_CASES = [
    case for case in BASE_BENCH_CASES
    if case[0] in ("backhaul", "paqet", "kerov-udp") or case[:2] in (("brokennode", "quic"), ("brokennode", "quicd"))
]

BENCH_SETUP_ERRORS = (OSError, EOFError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError)


def _temporary_bench_config(case, iran_ip, foreign_ip, tport, fport, secret, *, ipv6=None):
    if case not in ADDED_BENCH_CASES and case not in DAGGER_TUN_BENCH_CASES and case not in SYNCHRONIZED_BENCH_CASES:
        raise ValueError("Unsupported temporary test case.")
    engine, transport, direction = case
    tport = _added_port({"port": tport}, "port")
    fport = _added_port({"port": fport}, "port")
    if not (49200 <= tport < 49500 and 49500 <= fport < 49800 and fport - tport == 300):
        raise ValueError("The temporary benchmark ports are outside the session range.")
    digest = hmac.digest(bytes.fromhex(secret), f"{engine}/{transport}/{direction}/{tport}".encode(), "sha256")
    cfg = dict(name=f"bench-{digest.hex()[:16]}", engine=engine, transport=transport,
               direction=direction, iran_ip=_added_ipv4(iran_ip), foreign_ip=_added_ipv4(foreign_ip),
               tunnel_port=tport)
    probe_side = "iran"
    if engine == "rakhsh":
        import kerov_rakhsh as rakhsh
        if transport == "shabdiz-gre6":
            cfg["iran_ip"], cfg["foreign_ip"] = (rakhsh.peer_ip((ipv6 or (None,None))[i], transport) for i in (0,1))
        protocol = "udp" if transport in rakhsh.DATAGRAMS else "tcp"
        cfg.update(psk=digest.hex(), balance_local=True, ports=[{"bind":fport, "target":fport, "proto":protocol}])
    elif engine == "overal":
        cfg.update(psk=digest.hex(), balance_local=True, overal_mode="medium",
                   ports=[{"bind":fport, "target":fport, "proto":"tcp"}])
    elif engine in ("brokennode", "backhaul", "paqet"):
        cfg["ports"] = [{"bind": fport, "target": fport, "proto": "tcp"}]
        cfg["token"] = digest.hex()[:32]
        cfg["extra"] = {"foreign_ip": cfg["foreign_ip"]}
        if engine == "brokennode":
            cfg.update(preset=(10, "fast", 10, 3))
            cfg["extra"]["alpn"] = "h3"
        if engine == "paqet":
            cfg["key"] = digest.hex()
        if transport.startswith("tun/"):
            subnet = f"10.248.{digest[16]}"
            host = digest[17] & 252
            profile = transport.removeprefix("tun/ipx-") if transport.startswith("tun/ipx-") else ""
            cfg.update(transport="tun", iran_tun=f"{subnet}.{host + 1}", foreign_tun=f"{subnet}.{host + 2}",
                       psk=base64.b64encode(digest).decode("ascii"), ports=[])
            cfg["extra"].update(tun_name=f"bhb{digest.hex()[:12]}", tun_encapsulation="ipx" if profile else "tcp",
                                ipx_profile=profile, tun_iran_cidr=cfg["iran_tun"] + "/30",
                                tun_foreign_cidr=cfg["foreign_tun"] + "/30", tun_health_port=tport + 1000)
    elif engine == "kerov-udp":
        prefix = f"10.249.{digest[16]}"
        host = digest[17] & 252
        cfg.update(
            iran_tun=f"{prefix}.{host + 1}", foreign_tun=f"{prefix}.{host + 2}",
            wg_port=tport + 1000, mtu=1280,
            psk=hmac.digest(digest, b"udp2raw", "sha256").hex()[:32],
            extra={"tun_name": f"kwb{digest.hex()[:12]}"},
        )
    elif engine == "dagger":
        prefix = f"10.247.{digest[16]}"
        host = digest[17] & 252
        cfg.update(transport="tun", psk=digest.hex(), profile_id=cfg["name"], ports=[],
                   iran_tun=f"{prefix}.{host + 1}", foreign_tun=f"{prefix}.{host + 2}",
                   extra=dict(tun_name=f"dcb{digest.hex()[:12]}", foreign_ip=cfg["foreign_ip"],
                              tun_profile=transport.split("/")[1], tun_l4_port=tport))
    else:
        cfg.update(socks_port=fport + 1000, api_port=tport + 1000,
                   key=10000000 + int.from_bytes(digest[:4], "big") % 90000000, psk=digest.hex()[:32])
    return cfg, probe_side, digest


@contextmanager
def _bench_echo_listener(address, port, key, *, device=None):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        deadline = time.monotonic() + (5 if device else 3)
        while True:
            try:
                if device:
                    _bind_bench_device(listener, device)
                listener.bind((address, port))
                break
            except OSError as error:
                if error.errno not in (errno.ENODEV, errno.EADDRNOTAVAIL) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.15)
        listener.listen(8)
        listener.settimeout(0.25)
        stop = threading.Event()
        slots = threading.BoundedSemaphore(8)

        def handle(conn):
            try:
                _handle_bench_echo(conn, key)
            finally:
                slots.release()

        def echo():
            while not stop.is_set():
                try:
                    conn, _ = listener.accept()
                except socket.timeout:
                    continue
                except OSError:
                    return
                if slots.acquire(blocking=False):
                    threading.Thread(target=handle, args=(conn,), daemon=True).start()
                else:
                    conn.close()

        worker = threading.Thread(target=echo, daemon=True)
        worker.start()
        try:
            yield
        finally:
            stop.set()
            worker.join(timeout=0.4)


@contextmanager
def _temporary_bench_endpoint(cfg, side, probe_side, fport, key, tmpdir):
    if cfg["engine"] == "kerov-udp":
        with _kerov_udp_bench_endpoint(cfg, side, fport, key, tmpdir) as detail:
            yield detail
        return
    if cfg["engine"] == "overal":
        from kerov_overal import trial
        with ExitStack() as stack:
            if side != probe_side:
                stack.enter_context(_bench_echo_listener("127.0.0.1", fport, key))
            yield stack.enter_context(trial(cfg, side, tmpdir))
        return
    if cfg["engine"] in ("dagger", "backhaul", "brokennode", "paqet", "rakhsh"):
        with _process_bench_endpoint(cfg, side, fport, key, tmpdir) as log_path:
            yield lambda: _bench_core_log(log_path, cfg)
        return
    with tempfile.TemporaryDirectory(prefix="endpoint-", dir=tmpdir) as directory:
        service = deploy_added_engine(cfg, side, "", benchmark_directory=Path(directory))
        try:
            def detail():
                journal = run_cmd(["journalctl", "-u", service, "-n", "6", "--no-pager", "-o", "cat"])
                return _bench_log_excerpt(journal.stdout, cfg)
            if side == probe_side:
                yield detail
                return
            with _bench_echo_listener("127.0.0.1", fport, key):
                yield detail
        finally:
            run_cmd(["systemctl", "stop", service])
            (BENCH_RUNTIME_DIR / f"{service}.service").unlink(missing_ok=True)
            run_cmd(["systemctl", "daemon-reload"])


def _kerov_udp_bench_command(command, label, *, input_text=None):
    try:
        result = subprocess.run(command, input=input_text, capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"{label}: timed out.") from error
    if result.returncode:
        detail = result.stderr.strip().splitlines()
        raise RuntimeError(f"{label}: {detail[0] if detail else f'exit code {result.returncode}'}")
    return result.stdout.strip()


def _validate_bench_wg_key(key):
    if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9+/]{43}=", key)
            or len(base64.b64decode(key, validate=True)) != 32):
        raise ValueError("Invalid WireGuard benchmark key.")
    return key


def _kerov_udp_bench_keys():
    wg = BINS["wg"]
    if not os.access(wg, os.X_OK):
        raise FileNotFoundError("wireguard-tools (wg) is required on both servers.")
    private = _validate_bench_wg_key(_kerov_udp_bench_command([wg, "genkey"], "WireGuard key generation failed"))
    public = _validate_bench_wg_key(
        _kerov_udp_bench_command([wg, "pubkey"], "WireGuard public key generation failed", input_text=private + "\n")
    )
    return private, public


@contextmanager
def _kerov_udp_bench_endpoint(cfg, side, fport, key, tmpdir):
    binary = BINS["udp2raw"]
    if not os.access(binary, os.X_OK):
        raise FileNotFoundError(f"udp2raw core missing or not executable on {side}: {binary}")
    ip = shutil.which("ip")
    firewall = shutil.which("iptables")
    if not ip or not firewall:
        raise FileNotFoundError(f"iproute2 and iptables are required on {side} for the Kerov-UDP benchmark.")
    private = _validate_bench_wg_key(cfg["wg_private"])
    public = _validate_bench_wg_key(cfg["wg_peer"])
    server = side == "foreign"
    peer_side = "iran" if server else "foreign"
    source, peer = cfg[f"{side}_tun"], cfg[f"{peer_side}_tun"]
    device = cfg["extra"]["tun_name"]
    port, wg_port = cfg["tunnel_port"], cfg["wg_port"]
    listeners = [("udp", wg_port)]
    if server:
        listeners.append(("tcp", port))
    _check_added_listeners(listeners)
    if server:
        carrier = ["-s", f"-l 0.0.0.0:{port}", f"-r 127.0.0.1:{wg_port}"]
        packet_match = ["--dport", str(port)]
    else:
        carrier = ["-c", f"-l 127.0.0.1:{wg_port}", f"-r {cfg['foreign_ip']}:{port}"]
        packet_match = ["--sport", str(port)]
    # Let udp2raw receive raw packets while preventing kernel TCP resets for this case only.
    rule = ["INPUT", "-p", "tcp", "-s", f"{cfg[f'{peer_side}_ip']}/32", *packet_match,
            "-m", "comment", "--comment", cfg["name"], "-j", "DROP"]
    carrier.extend([f"-k {cfg['psk']}", "--raw-mode faketcp", "--cipher-mode aes128cbc", "--auth-mode hmac_sha1"])
    with tempfile.TemporaryDirectory(prefix="wireguard-", dir=tmpdir) as directory, ExitStack() as cleanup:
        directory = Path(directory)
        private_path, raw_path, log_path = (directory / name for name in ("private.key", "udp2raw.conf", "udp2raw.log"))
        _write_private(private_path, private)
        _write_private(raw_path, "\n".join(carrier))
        _write_private(log_path, "")
        _kerov_udp_bench_command([ip, "link", "add", "dev", device, "type", "wireguard"],
                                 f"Cannot create kernel WireGuard interface on {side}")
        cleanup.callback(run_cmd, [ip, "link", "delete", "dev", device])
        command = [BINS["wg"], "set", device, "private-key", str(private_path)]
        if server:
            command.extend(["listen-port", str(wg_port)])
        command.extend(["peer", public, "allowed-ips", f"{peer}/32"])
        if not server:
            command.extend(["endpoint", f"127.0.0.1:{wg_port}", "persistent-keepalive", "5"])
        _kerov_udp_bench_command(command, f"Cannot configure WireGuard on {side}")
        _kerov_udp_bench_command([ip, "address", "add", f"{source}/32", "dev", device],
                                 f"Cannot assign WireGuard address on {side}")
        _kerov_udp_bench_command([firewall, "-w", "5", "-I", *rule],
                                 f"Cannot add temporary udp2raw firewall rule on {side}")
        cleanup.callback(run_cmd, [firewall, "-w", "5", "-D", *rule])
        with log_path.open("wb") as log:
            proc = subprocess.Popen([binary, "--conf-file", str(raw_path)], stdout=log, stderr=subprocess.STDOUT)
        try:
            time.sleep(0.45)
            if proc.poll() is not None:
                raise RuntimeError(f"udp2raw exited on {side} (code {proc.returncode}). {_bench_core_log(log_path, cfg)}")
            _kerov_udp_bench_command([ip, "link", "set", "dev", device, "mtu", str(cfg["mtu"]), "up"],
                                     f"Cannot bring up WireGuard on {side}")
            _kerov_udp_bench_command([ip, "route", "add", f"{peer}/32", "dev", device],
                                     f"Cannot add WireGuard peer route on {side}")

            def detail():
                handshakes = run_cmd([BINS["wg"], "show", device, "latest-handshakes"])
                established = any(re.search(r"\s[1-9][0-9]*$", line) for line in handshakes.stdout.splitlines())
                state = "WireGuard handshake seen" if established else "No WireGuard handshake"
                return f"{state}. {_bench_core_log(log_path, cfg)}".strip()

            if server:
                with _bench_echo_listener(source, fport, key, device=device):
                    yield detail
            else:
                yield detail
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def _paqet_bench_route(peer):
    route = run_cmd(["ip", "-j", "-4", "route", "get", peer], check=True)
    routes = json.loads(route.stdout)
    info = routes[0] if routes else {}
    device = info.get("dev", "")
    if not re.fullmatch(r"[A-Za-z0-9_.:@-]{1,15}", device) or device == "lo" or not info.get("prefsrc"):
        raise RuntimeError(f"paqet-plus needs an IPv4 Ethernet route to {peer}.")
    next_hop = info.get("gateway", peer)
    for attempt in range(2):
        neighbors = run_cmd(["ip", "-j", "-4", "neigh", "show", "to", next_hop, "dev", device], check=True)
        for entry in json.loads(neighbors.stdout):
            mac = entry.get("lladdr", "")
            if re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", mac) and mac != "00:00:00:00:00:00":
                return device, info["prefsrc"], mac
        if attempt == 0:
            run_cmd(["ping", "-4", "-c", "1", "-W", "1", "-I", device, next_hop])
    raise RuntimeError(f"paqet-plus could not find the Ethernet MAC of {next_hop} on {device}.")


def _paqet_bench_config(cfg, side, fport, cleanup):
    server = side == "foreign"
    peer = cfg["iran_ip"] if server else cfg["foreign_ip"]
    interface, source, mac = _paqet_bench_route(peer)
    port = cfg["tunnel_port"]
    document = {
        "role": "server" if server else "client", "log": {"level": "info"},
        "network": {"interface": interface, "ipv4": {
            "addr": f"{source}:{port if server else 0}", "router_mac": mac,
        }, "pcap": {"sockbuf": 16777216}},
        "transport": {"protocol": "kcp", "conn": 4, "kcp": {
            "mode": cfg["transport"], "mtu": 1250, "key": cfg["key"], "block": "aes-128-gcm",
            "sndwnd": 1024, "rcvwnd": 1024, "dshard": 0, "pshard": 0,
        }},
    }
    if not server:
        document["server"] = {"addr": f"{peer}:{port}"}
        document["forward"] = [{"listen": f"127.0.0.1:{fport}", "target": f"127.0.0.1:{fport}", "protocol": "tcp"}]
        return document

    _check_added_listeners([("tcp", port)])
    if not shutil.which("iptables"):
        raise FileNotFoundError("iptables is required on Foreign for the paqet-plus benchmark.")
    for table, chain, peer_match, port_match, flags, target in (
        ("raw", "PREROUTING", "-s", "--dport", [], "NOTRACK"),
        ("raw", "OUTPUT", "-d", "--sport", [], "NOTRACK"),
        ("mangle", "OUTPUT", "-d", "--sport", ["--tcp-flags", "RST", "RST"], "DROP"),
    ):
        command = ["iptables", "-w", "5", "-t", table]
        rule = [chain, "-p", "tcp", peer_match, f"{peer}/32", port_match, str(port), *flags,
                "-m", "comment", "--comment", cfg["name"], "-j", target]
        result = run_cmd([*command, "-I", *rule])
        if result.returncode:
            detail = result.stderr.strip().splitlines()
            raise RuntimeError(f"paqet-plus firewall setup failed on {side}: {detail[0] if detail else table + ' ' + chain}")
        cleanup.callback(run_cmd, [*command, "-D", *rule])
    return document


def _bench_log_excerpt(contents, cfg, *, limit=180):
    contents = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", contents)
    for field in ("psk", "key", "token", "license_key"):
        if cfg.get(field):
            contents = contents.replace(str(cfg[field]), "<redacted>")
    return " · ".join(contents.strip().splitlines()[-(7 if limit > 180 else 2):])[-limit:]


def _bench_core_log(log_path, cfg):
    with log_path.open("rb") as log:
        log.seek(max(0, log_path.stat().st_size - 4096))
        return _bench_log_excerpt(log.read().decode(errors="replace"), cfg)


@contextmanager
def _process_bench_endpoint(cfg, side, fport, key, tmpdir):
    engine = cfg["engine"]
    binary = BINS[engine]
    if not os.access(binary, os.X_OK):
        raise FileNotFoundError(f"{engine} core missing or not executable on {side}: {binary}")
    tun = cfg["transport"] == "tun"
    device = cfg["extra"]["tun_name"] if tun else None
    if tun and not os.access("/dev/net/tun", os.R_OK | os.W_OK):
        raise OSError(f"{engine} TUN requires /dev/net/tun on {side}.")
    if device and Path("/sys/class/net", device).exists():
        raise RuntimeError(f"Benchmark TUN interface {device} already exists on {side}.")
    with ExitStack() as cleanup:
        env = None
        extra_args = []
        extension = "json"
        if engine == "dagger":
            other = "foreign" if side == "iran" else "iran"
            role, doc = _dagger_config(cfg, side, tun_addresses=(cfg[f"{side}_tun"], cfg[f"{other}_tun"]))
            contents = json.dumps(doc)
            env = dict(os.environ, DC_CHANNEL="offline", DC_VERSION="v4.3.1")
            if role == "server":
                env["DC_SERVER_PUBLIC_IP"] = cfg["iran_ip"]
        elif engine == "brokennode":
            _, doc = _brokennode_config(cfg, side)
            contents = json.dumps(doc)
        elif engine == "backhaul":
            _, contents = _backhaul_config(cfg, side, tls_directory=tmpdir)
            extension = "toml"
        elif engine == "rakhsh":
            import kerov_rakhsh as rakhsh
            if problem := rakhsh.raw_problem(cfg["transport"]):
                raise RuntimeError(problem)
            _, _, contents, _ = rakhsh.config(cfg, side, local=True, status_socket=tmpdir / f"{cfg['name']}.sock")
            extension, extra_args = "toml", ["run"]
        else:
            contents = yaml.safe_dump(_paqet_bench_config(cfg, side, fport, cleanup), sort_keys=False)
            extra_args = ["run"]
            extension = "yaml"
        path = tmpdir / f"{cfg['name']}.{extension}"
        log_path = path.with_suffix(".log")
        _write_private(path, contents)
        _write_private(log_path, "")
        with log_path.open("wb") as log:
            proc = subprocess.Popen([binary, *extra_args, "-c", str(path)], env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 15
            if not tun:
                time.sleep(0.45)
            while True:
                if proc.poll() is not None:
                    raise RuntimeError(f"{engine} exited on {side} (code {proc.returncode}).")
                if not tun or Path("/sys/class/net", device).exists():
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"{engine} did not create {device} on {side}.")
                time.sleep(0.15)
            if side == "foreign":
                address = cfg[f"{side}_tun"] if tun else "127.0.0.1"
                if engine == "rakhsh" and cfg["ports"][0]["proto"] == "udp":
                    from kerov_balance_auto import udp_trial_echo
                    with udp_trial_echo(fport, key, sample=True):
                        yield log_path
                else:
                    with _bench_echo_listener(address, fport, key, device=device):
                        yield log_path
            else:
                yield log_path
        except (OSError, RuntimeError) as error:
            raise RuntimeError(f"{error} {_bench_core_log(log_path, cfg)}".strip()) from error
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            if device and Path("/sys/class/net", device).exists():
                run_cmd(["ip", "link", "delete", "dev", device, "type", "tun"])


def _probe_temporary_bench(cfg, side, fport, key, progress, on_echo_error=None):
    address = "127.0.0.1"
    engine = cfg["engine"]
    if engine == "rakhsh" and cfg["ports"][0]["proto"] == "udp":
        from kerov_balance_auto import udp_trial
        result = udp_trial(fport, key)
        if result:
            try:
                result.update(udp_sample(fport, key))
            except OSError:
                pass
            return {**result, "udp":result, "mbps":0, "ul_mbps":0}
        if on_echo_error:
            on_echo_error("No authenticated UDP reply.")
        return None
    if cfg["transport"] == "tun" or engine == "kerov-udp":
        peer = "foreign" if side == "iran" else "iran"
        source, address = cfg[f"{side}_tun"], cfg[f"{peer}_tun"]
        device = cfg["extra"]["tun_name"]

        def dial(timeout):
            return _dial_bench_tun(device, source, address, fport, timeout)
    elif engine == "icmp":
        def dial(timeout):
            return _socks_bench_connection(cfg["socks_port"], address, fport, timeout)
    else:
        def dial(timeout):
            return socket.create_connection((address, fport), timeout=timeout)

    if not _await_benchmark_echo(dial, key, 35 if engine == "kerov-udp" else 25, on_echo_error):
        return None
    return _probe_local_port(fport, dial=dial, key=key, on_progress=progress,
                             on_echo_error=on_echo_error)


def _await_benchmark_echo(dial, key, seconds, on_error=None):
    deadline = time.monotonic() + seconds
    while True:
        try:
            with dial(min(3, max(0.1, deadline - time.monotonic()))) as conn:
                _bench_request(conn, b"PING", key)
                if _bench_read_exact(conn, 4) != b"PONG":
                    raise OSError("Unexpected benchmark echo reply.")
            return True
        except (OSError, EOFError) as error:
            if time.monotonic() >= deadline:
                if on_error:
                    on_error(error)
                return False
            time.sleep(0.25)


def _send_bench_message(conn, payload):
    conn.sendall((json.dumps(payload) + "\n").encode())


def _read_bench_line(conn, limit=4096):
    line = bytearray()
    while len(line) < limit:
        char = _bench_read_exact(conn, 1)
        if char == b"\n":
            return line.decode().strip()
        line.extend(char)
    raise ValueError("Invalid benchmark peer response.")


def _read_bench_message(conn, *, limit=4096):
    message = json.loads(_read_bench_line(conn, limit=limit))
    if not isinstance(message, dict):
        raise ValueError("Invalid benchmark peer response.")
    return message


def _read_peer_bench_metrics(conn, board, idx, *, on_failure=None):
    while True:
        message = _read_bench_message(conn)
        if "result" in message:
            metrics = message["result"]
            if metrics is None and on_failure and isinstance(message.get("detail"), str):
                on_failure(message["detail"][:240])
            break
        phase, echoes = message.get("phase"), message.get("echoes")
        if phase not in ("ECHO", "DOWNLOAD", "UPLOAD") or type(echoes) is not int or not 0 <= echoes <= ECHO_COUNT:
            raise ValueError("Invalid benchmark progress from peer.")
        down = message.get("down")
        if down is not None and (type(down) not in (int, float) or not 0 <= down <= 1000000):
            raise ValueError("Invalid download sample from peer.")
        board.probe(idx, phase, echoes, down)
    fields = ("mbps", "ul_mbps", "rtt", "jitter", "loss")
    if metrics is None:
        return None
    required = set(fields)
    optional = {"attempts","replies","p95"}
    if not isinstance(metrics,dict):
        raise ValueError("Invalid benchmark result from peer.")
    udp = metrics.get("udp")
    if udp is not None:
        if not isinstance(udp,dict) or metrics.get("mbps") != 0 or metrics.get("ul_mbps") != 0:
            raise ValueError("Invalid UDP result.")
        required |= {"authenticated", "attempts","replies","p95"}
        optional |= {"sampleDown","sampleUp","samplePackets","sampleSent"}
    flat = {k:v for k,v in metrics.items() if k!="udp"}
    if (not required <= set(flat) <= required | optional
            or any(type(v) not in (int,float) or not 0 <= v <= 1000000 for v in flat.values())
            or flat["loss"] > 100 or "udp" in metrics and udp is None):
        raise ValueError("Invalid benchmark result from peer.")
    if {"attempts","replies","p95"} & flat.keys():
        n, ok = flat.get("attempts"),flat.get("replies")
        if (type(n) is not int or type(ok) is not int or not 1 <= ok <= n <= ECHO_COUNT
                or "p95" not in flat or flat["p95"] < flat["rtt"]
                or abs(flat["loss"]-100*(n-ok)/n) > .001):
            raise ValueError("Inconsistent echo summary.")
    if udp is not None:
        if flat["authenticated"] != flat["replies"] or udp != {k:v for k,v in flat.items() if k not in ("mbps","ul_mbps")}:
            raise ValueError("Inconsistent UDP summary.")
        metrics["udp"] = {k:v for k,v in flat.items() if k not in ("mbps","ul_mbps")}
    return metrics


def _brokennode_direct_echo_key(secret, fport):
    return hmac.digest(bytes.fromhex(secret), f"brokennode/direct/{fport}".encode(), "sha256")


def _run_brokennode_direct_bench(conn, transport, iran_ip, foreign_ip, tport, fport, secret, tmpdir, spoof_opts, board, idx):
    proc = None
    peer_started = False
    try:
        with _bench_echo_listener("127.0.0.1", fport, _brokennode_direct_echo_key(secret, fport)):
            proc = _spawn_bench_proc("brokennode", transport, "iran", iran_ip, foreign_ip, tport, fport,
                                     secret, tmpdir, spoof_opts=spoof_opts, direction="direct")
            if not proc:
                return None, "START FAIL", "BrokenNode core missing on Iran or source addresses unavailable."
            _send_bench_message(conn, {"action": "start-brokennode-direct", "transport": transport,
                                       "tport": tport, "fport": fport})
            peer_started = True
            ready = _read_bench_message(conn)
            if not ready.get("ready"):
                return None, "SKIPPED", str(ready.get("error", "Foreign setup failed."))[:240]
            board.mark(idx, "WARMUP")
            time.sleep(3)
            if proc.poll() is not None:
                return None, "START FAIL", "BrokenNode exited on Iran during warmup."
            _send_bench_message(conn, {"action": "probe-brokennode-direct"})
            metrics = _read_peer_bench_metrics(conn, board, idx)
            return metrics, _bench_outcome(metrics) if metrics else "NO ECHO", ""
    except BENCH_SETUP_ERRORS as error:
        return None, "START FAIL", str(error).splitlines()[0][:240]
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if proc:
            run_cmd(["ip", "link", "del", "kspbench0"])
        if peer_started:
            _send_bench_message(conn, {"action": "stop"})
            _read_bench_line(conn, limit=128)


def _run_added_bench(conn, case, iran_ip, foreign_ip, tport, fport, secret, tmpdir, board, idx, *, ipv6=None):
    import kerov_rakhsh as rakhsh
    if case[:2] == ("rakhsh","shabdiz-gre6") and (not ipv6 or not all(ipv6)):
        return None, "SKIPPED", "IPv6 GRE needs global IPv6 on both servers."
    if case[0] == "rakhsh" and (problem := rakhsh.raw_problem(case[1])):
        return None, "SKIPPED", problem
    if case[0] == "overal":
        from kerov_overal import problem as overal_problem
        if issue := overal_problem(case[1]):
            return None, "SKIPPED", f"Iran: {issue}"
    cfg, probe_side, key = _temporary_bench_config(case, iran_ip, foreign_ip, tport, fport, secret, ipv6=ipv6)
    peer_options = {}
    wireguard = cfg["engine"] == "kerov-udp"
    if wireguard:
        try:
            cfg["wg_private"], peer_options["wg_public"] = _kerov_udp_bench_keys()
        except FileNotFoundError as error:
            return None, "SKIPPED", f"Iran: {error}"
        except BENCH_SETUP_ERRORS as error:
            return None, "START FAIL", f"Iran: {error}"
    _send_bench_message(conn, {"action": "start-temporary", "case": case, "foreign_ip": foreign_ip,
                               "tport": tport, "fport": fport, "options": peer_options, "ipv6":ipv6})
    with ExitStack() as local:
        ready = _read_bench_message(conn) if wireguard else None
        setup_error = ""
        local_detail = None
        try:
            if wireguard and ready.get("ready"):
                cfg["wg_peer"] = _validate_bench_wg_key(ready.get("wg_public"))
            if not wireguard or ready.get("ready"):
                local_detail = local.enter_context(_temporary_bench_endpoint(cfg, "iran", probe_side, fport, key, tmpdir))
        except FileNotFoundError as error:
            setup_error = str(error).splitlines()[0][:240]
            local_status = "SKIPPED"
        except BENCH_SETUP_ERRORS as error:
            setup_error = str(error).splitlines()[0][:240]
            local_status = "START FAIL"
        if not wireguard:
            ready = _read_bench_message(conn)
        if not ready.get("ready"):
            return None, "SKIPPED" if ready.get("missing") else "START FAIL", str(ready.get("error", "Peer setup failed."))[:240]
        try:
            if setup_error:
                return None, local_status, setup_error
            board.mark(idx, "WARMUP")
            time.sleep(2.2)
            echo_errors = []
            if probe_side == "iran":
                metrics = _probe_temporary_bench(
                    cfg, "iran", fport, key, lambda *event: board.probe(idx, *event),
                    on_echo_error=echo_errors.append,
                )
            else:
                _send_bench_message(conn, {"action": "probe-temporary"})
                metrics = _read_peer_bench_metrics(conn, board, idx, on_failure=echo_errors.append)
            note = ""
            if not metrics and echo_errors:
                error = echo_errors[-1]
                protocol = "UDP" if cfg.get("ports") and cfg["ports"][0]["proto"] == "udp" else "TCP"
                note = f"{case[0]}/{case[1]} echo at {protocol} {fport} failed: {error}"
                info = local_detail() if local_detail else ""
                if info:
                    note += f" · Iran core: {info}"
                _send_bench_message(conn, {"action": "temporary-diagnostics"})
                peer_detail = _read_bench_message(conn).get("detail", "")
                if isinstance(peer_detail, str) and peer_detail:
                    note += f" · Foreign core: {peer_detail[:180]}"
            if metrics and metrics.get("udp"):
                note = udp_note(metrics)
            return metrics, _bench_outcome(metrics) if metrics else "NO ECHO", note
        except BENCH_SETUP_ERRORS as error:
            return None, "START FAIL", str(error).splitlines()[0][:240]
        finally:
            _send_bench_message(conn, {"action": "stop-temporary"})
            _read_bench_message(conn)


def _bench_status(label):
    return ui.badge(console, label, accent=ACCENT, muted=MUTED, ok=OK_C, bad=BAD_C,
                    warn=WARN_C, down=DOWN_C, up=UP_C)


def _bench_rate(rate):
    return "—" if rate is None else f"{rate:.1f}"


def _bench_outcome(metrics):
    if metrics.get("udp") and not metrics["mbps"] and not metrics["ul_mbps"]:
        return "OK" if metrics["loss"] == 0 else "UNSTABLE"
    return "OK" if metrics["loss"] == 0 and metrics["mbps"] > 0 and metrics["ul_mbps"] > 0 else "UNSTABLE"


BENCH_TERMINAL_STATES = {"OK", "UNSTABLE", "NO ECHO", "START FAIL", "SKIPPED", "TCP ONLY", "UDP ONLY"}


def workflow_stage(stage):
    output = getattr(console, "workflow_stage", None)
    if output:
        output(stage)


def workflow_note(title, rows):
    output = getattr(console, "workflow_note", None)
    if output:
        output(title, rows)
    else:
        console.print(Text(title, style=CREAM))
        for row in rows:
            console.print(Text("  " + row))


def workflow_diagnostics(report):
    output = getattr(console, "workflow_diagnostics", None)
    if output:
        output(report)
    else:
        console.print(Text(report))


class BenchmarkBoard:
    def __init__(self, title, cases):
        self.title = title
        self.cases = cases
        self.rows = [{"status": "QUEUED"} for _ in cases]
        self.current = 0
        self.completed = 0
        self.recent_indices = []
        self.live = Live(console=console, auto_refresh=False, transient=True, redirect_stdout=False, redirect_stderr=False)

    def __enter__(self):
        self.live.update(self.render())
        self.live.start(refresh=True)
        return self

    def __exit__(self, *exc):
        self.live.stop()

    def mark(self, index, status, **data):
        self.record(index, status, **data)
        self.live.update(self.render(), refresh=True)

    def record(self, index, status, **data):
        self.current = index
        # A re-run must never present the previous round's measurements as its current values.
        if status == "SETUP" and data.get("round"):
            self.rows[index].clear()
        elif self.rows[index].get("status") != status:
            for field in ("livePhase", "liveRate", "liveProgress", "warming"):
                self.rows[index].pop(field, None)
        self.rows[index].update(status=status, **data)
        self.completed = sum(row["status"] in BENCH_TERMINAL_STATES for row in self.rows)
        if status in BENCH_TERMINAL_STATES:
            if index in self.recent_indices:self.recent_indices.remove(index)
            self.recent_indices.append(index)

    def probe(self, index, phase, echoes, down=None):
        current_round = self.rows[index].get("round",1)
        prefix = f"×{current_round} · " if current_round>1 else ""
        data = {"echo": f"{prefix}{echoes}/{ECHO_COUNT}"}
        if down is not None:
            data["mbps"] = down
        self.mark(index, phase, **data)

    def speed(self, phase, mbps, progress, warming=False):
        """Display genuine throughput samples when the existing speed-test hook supplies them."""
        if phase not in ("DOWNLOAD","UPLOAD") or not isinstance(mbps,(int,float)) or not math.isfinite(mbps) or mbps<0:return
        self._collect_speed_sample(phase,mbps,progress,warming)
        self.mark(self.current, phase, livePhase=phase, liveRate=mbps,
                  liveProgress=max(0.0, min(1.0, progress)), warming=warming)

    def _collect_speed_sample(self,phase,mbps,progress,warming=False):
        """Collect existing probe samples without rendering in a timed transfer."""
        if phase not in ("DOWNLOAD","UPLOAD") or not isinstance(mbps,(int,float)) or not math.isfinite(mbps) or mbps<0:return
        key="downloadSamples" if phase=="DOWNLOAD" else "uploadSamples"
        series=self.rows[self.current].setdefault(key,[]);series.append(mbps)
        del series[:-120]

    def render(self):
        return ui.benchmark_board(console, self.title, self.cases, self.rows, self.current,
                                  self.completed, BENCH_TERMINAL_STATES, version=KEROV_VERSION,
                                  accent=ACCENT, divider=DIVIDER, cream=CREAM, muted=MUTED,
                                  ok=OK_C, bad=BAD_C, warn=WARN_C, down=DOWN_C, up=UP_C,
                                  compact=_compact(), recent_indices=self.recent_indices)


def _render_bench_results(results, title="BENCHMARK RESULTS"):
    successful=sum(row.get("display_status")=="OK" for row in results)
    if results:
        summary = Text(f"{successful}/{len(results)} OK  ", style=f"bold {OK_C}")
        summary.append_text(ui.progress(console, successful, len(results), accent=OK_C, muted=MUTED, width=12))
        console.print(_cli_panel(summary, border_style=ACCENT, title=title))
    if _compact():
        console.print(_cli_rule(_section_title(title),style=DIVIDER))
        peak=max([1]+[r.get("mbps") or 0 for r in results])
        for i,row in enumerate(results,1):
            if row.get("mbps"):
                console.print(ui.progress(console, row["mbps"], peak, accent=DOWN_C, muted=MUTED, width=14))
            console.print(Text(f"{i:02}  {row['engine']} / {row['transport']}",style=f"bold {CREAM}"))
            status = row["display_status"]
            line = Text(f"{row['direction']} · ", style=MUTED)
            line.append_text(_bench_status(status))
            console.print(line)
            if row.get("mbps") or row.get("ul_mbps"):
                console.print(_rate_pair(row["mbps"], row.get("ul_mbps"), "Mbps"))
            if row.get("rtt") is not None and row.get("loss",100)<100:
                console.print(Text(f"RTT {row['rtt']:.1f} ms · Loss {row['loss']:.1f}%"))
                if row.get("p95") is not None:
                    console.print(Text(f"P95 {row['p95']:.1f} ms · {row.get('replies',0)}/{row.get('attempts',0)} replies",style=MUTED))
            if row.get("reason"):
                console.print(Text(str(row["reason"]),style=MUTED))
        return
    wide = console.width >= 104
    max_speed = max((row["mbps"] for row in results), default=1) or 1
    table = _cli_table(title=_section_title(title), box=box.SIMPLE_HEAD, expand=True, border_style=DIVIDER,
                  header_style=f"bold {CREAM}", padding=(0, 1))
    table.add_column("#", justify="right", no_wrap=True, style=MUTED)
    table.add_column("Engine / Transport", min_width=18 if wide else 12, ratio=2, overflow="fold")
    if wide:
        table.add_column("Mode", style=MUTED)
        table.add_column("Status")
        table.add_column("↓ / ↑ Mbps", justify="right")
        table.add_column("Speed")
        table.add_column("RTT / Jitter", justify="right")
        table.add_column("Echo loss", justify="right")
        table.add_column("Grade", justify="right")
    else:
        table.add_column("Measurement", ratio=3)
    for index, row in enumerate(results, 1):
        name = Text(f"{row['engine']} / {row['transport']}", style=CREAM)
        if row.get("p95") is not None:
            name.append(f"\nP95 {row['p95']:.1f} ms · {row['replies']}/{row['attempts']} · ×{row.get('rounds',1)}", style=MUTED)
        status = row["display_status"]
        grade = "—" if status in ("SKIPPED", "START FAIL") else _grade_badge(row["mbps"], row["rtt"], row["loss"])
        failed = row["loss"] == 100
        down, up = row["mbps"], row.get("ul_mbps", 0)
        udp_only = bool(row.get("udp") and not down and not up)
        rate = "—" if failed or udp_only else " / ".join(_bench_rate(value) if value else "Failed" for value in (down, up))
        if udp_only or status != "OK":
            grade = "—"
        elif row.get("p95") is not None:
            grade = _grade_badge(min(down, up), row["p95"], row["loss"])
        timing = "—" if failed else f"{row['rtt']:.1f} / {row['jitter']:.1f} ms"
        bar = _speed_bar(row["mbps"], max_speed, 8)
        loss = "—" if status in ("SKIPPED", "START FAIL", "NO ECHO") else f"{row['loss']:.0f}%"
        if wide:
            table.add_row(str(index), name, row["direction"].upper(), _bench_status(status),
                          _rate_pair(down, up) if not failed and not udp_only and down and up else rate, bar, timing, loss, grade)
        else:
            name.append(f"\n{row['direction'].upper()}", style=MUTED)
            measurement = _bench_status(status)
            stats = f"↓/↑ {rate} Mbps · RTT/jitter {timing} · Echo loss {loss}" if not failed else f"Echo loss {loss}"
            measurement.append(f"\n{stats}\n", style=CREAM)
            measurement.append_text(Text.from_markup(f"{bar}  {grade}"))
            table.add_row(str(index), name, measurement)
    console.print(table)
    reasons = {}
    for result in results:
        if reason := result.get("reason"):
            reasons[reason] = reasons.get(reason, 0) + 1
    for reason, count in reasons.items():
        console.print(Text(f"{count} case(s) · {reason}", style=MUTED))


def _managed_bench_eligible(tunnel):
    if tunnel["status"] != "active":
        return False
    engine = tunnel["engine"]
    if engine in ("icmp", "tailscale"):
        return tunnel["role"] == ("iran" if engine == "tailscale" else "client")
    if engine == "ctunnel" and tunnel["transport"] not in CTUNNEL_L4:
        return True
    if engine in ("gretap-ipsec", "kerov-udp") and not is_balance_route(tunnel):
        return True
    if engine == "dagger" and tunnel["transport"].split("/", 1)[0] == "tun":
        return True
    from kerov_balance import tunnel_forwards
    try:
        cfg = _managed_speed_config(tunnel)
        return _managed_speed_case(tunnel, cfg) is not None or any(
            row["proto"] in ("tcp", "both") for row in tunnel_forwards(tunnel, cfg))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zlib.error):
        return False


def _benchmark_managed_tunnel(measurement=None, *, tunnel_name=None):
    tunnels = [item for item in list_tunnels() if _managed_bench_eligible(item)]
    if tunnel_name is not None:
        tunnel = next((item for item in tunnels if item["name"] == tunnel_name), None)
        if tunnel is None:
            raise ValueError("The selected tunnel is stopped or no longer supports speed testing.")
    else:
        tunnel = _select_managed_test_tunnel(tunnels)
        if tunnel is None:
            return
    _measure_managed_tunnel(tunnel, measurement)


def _select_managed_test_tunnel(tunnels):
    if not tunnels:
        console.print("[yellow]Start a managed tunnel with a TCP forward, or a supported TUN/SOCKS5 instance, on this server.[/]")
        pause()
        return None
    if options := getattr(console, "benchmark_choices", None):
        options(tunnels)
    else:
        for number, tunnel in enumerate(tunnels, 1):
            console.print(Text(f"  {number}. {tunnel['name']} · {tunnel['engine']} / {tunnel['transport']} ({tunnel['role']})"))
    choices = [str(i) for i in range(len(tunnels) + 1)]
    selection = Prompt.ask("Select running tunnel (0 = Back)", choices=choices, default="0")
    return None if selection == "0" else tunnels[int(selection) - 1]


def _measure_rakhsh_udp(tunnel, cfg):
    from kerov_balance import settings
    from kerov_balance_auto import temporary_route, udp_trial
    case = ("rakhsh", cfg["transport"], cfg["direction"])
    group = settings("entry")
    row = next((item for item in group.get("routes", []) if item["name"] == tunnel["name"]
                and item.get("probe") and "udp" in item.get("probeProtocols", ())), None)
    if row:
        port, key, trial = row["probe"], group["key"], None
        workflow_note("Authenticated UDP group probe", [f'{tunnel["name"]} · UDP {port}'])
    else:
        key = secrets.token_hex(32)
        port = _added_port({"port":IntPrompt.ask("Unused peer echo UDP port", default=49500)}, "port")
        trial = _isolated_speed_trial(tunnel, cfg, port, key)
        link = encode_link("kerov-test", {"kind":"managed","echo_ip":"127.0.0.1","echo_port":port,
                                        "secret":key,"udp":True,"isolated":trial})
        print_copyable_link("Rakhsh UDP benchmark", link, "Start the peer responder on the exit server.")
        if not Confirm.ask("Peer echo ready. Start the measurements?", default=False):
            return
    with ExitStack() as cleanup, BenchmarkBoard(f"UDP TEST · {tunnel['name']}", [case]) as board:
        if trial:
            directory = Path(cleanup.enter_context(tempfile.TemporaryDirectory(prefix="kerov-speed-")))
            cleanup.enter_context(temporary_route(_speed_trial_config(trial, port, key), "iran", directory))
        local_port = trial["bind"] if trial else port
        secret = bytes.fromhex(key)
        board.mark(0, "UDP ECHO")
        try:
            result = udp_trial(local_port, secret)
            if result and trial:
                try:
                    result.update(udp_sample(local_port,secret))
                except OSError:
                    pass
        finally:
            if trial:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
                    client.sendto(hmac.digest(secret, b"kerov/udp-test/done", "sha256"), ("127.0.0.1",local_port))
        if result:
            metrics = {**result, "udp":result, "mbps":0, "ul_mbps":0}
            board.mark(0, _bench_outcome(metrics), **metrics)
        else:
            board.mark(0, "NO ECHO")
            raise ValueError("No authenticated UDP echo. Check the peer responder and the path.")
    _render_bench_results([dict(engine=case[0], transport=case[1], direction=case[2],
                                display_status=_bench_outcome(metrics), **metrics,
                                reason=udp_note(metrics))],
                          title="MANAGED TUNNEL RESULT")


def _measure_managed_tunnel(tunnel, measurement):
    try:
        cfg = _managed_speed_config(tunnel)
        from kerov_rakhsh import DATAGRAMS
        if tunnel["engine"] == "rakhsh" and cfg["transport"] in DATAGRAMS:
            _measure_rakhsh_udp(tunnel, cfg)
            pause()
            return
        dagger_tun = None
        transport = tunnel["transport"]
        if tunnel["engine"] == "dagger" and cfg["transport"] == "tun":
            doc = json.loads(Path(tunnel["config"]).read_text(encoding="utf-8"))
            dagger_tun = doc["tun"]
            transport = f"tun/{doc['ipx']['profile']}"
        from kerov_balance import live_speed_probe
        from kerov_balance_auto import temporary_route
        live_probe = live_speed_probe(tunnel["name"]) if measurement is not None else None
        if live_probe:
            port, key = live_probe
            address = "127.0.0.1"
            dial = lambda timeout: socket.create_connection((address, port), timeout=timeout)
            trial = None
            workflow_note("Testing the running tunnel through its existing group probe.", [
                f"{tunnel['name']} · TCP {port}"])
        else:
            address, port, dial, key, trial = _prepare_managed_speed(tunnel, cfg, measurement, dagger_tun)
            if dial is None:
                return
        case = (tunnel["engine"], transport, tunnel["direction"])
        echo_errors = []
        with ExitStack() as cleanup, BenchmarkBoard(f"MANAGED TEST · {tunnel['name']}", [case]) as board:
            if trial is not None:
                directory = cleanup.enter_context(tempfile.TemporaryDirectory(prefix="kerov-speed-"))
                cleanup.enter_context(temporary_route(_speed_trial_config(trial, port, key), "iran", Path(directory)))
            hooks = dict(on_progress=lambda *event: board.probe(0, *event),
                         on_echo_error=echo_errors.append, on_speed=getattr(board, "speed", None))
            secret = bytes.fromhex(key)
            board.mark(0, "WAITING ECHO", carrierPort=trial["carrier"] if trial else None)
            if live_probe:
                duration, streams = measurement
                metrics = _probe_timed(dial, secret, (duration, min(8, streams)),
                                       exchange=_balance_speed_exchange, **hooks)
                if metrics and metrics["mbps"] and not metrics["ul_mbps"]:
                    metrics["reason"] = "Upload did not complete. Verify the path and the running exit probe version."
            elif not _await_benchmark_echo(dial, secret, 25, echo_errors.append):
                metrics = None
            elif measurement is None:
                metrics = _probe_local_port(port, dial=dial, key=secret, **hooks)
            else:
                metrics = _probe_timed(dial, secret, measurement, **hooks)
            board.mark(0, _bench_outcome(metrics) if metrics else "NO ECHO", **(metrics or {}))
        if metrics is None:
            reason = echo_errors[-1] if echo_errors else "No authenticated reply"
            if live_probe:
                raise ValueError(f"{transport} group probe at {address}:{port} failed: {reason}. "
                                 "Check the route and its exit responder in Load Balancing.")
            location = f"Carrier {trial['carrier']}. " if trial else ""
            raise ValueError(f"{location}{transport} echo to {address}:{port} failed: {reason}. "
                             "Start the peer responder first and verify the selected path and ports.")
        else:
            issue = metrics.get("reason") or (str(echo_errors[-1]) if echo_errors and _bench_outcome(metrics) != "OK" else "")
            _render_bench_results([{
                "engine": tunnel["engine"], "transport": transport, "direction": tunnel["direction"],
                "display_status": _bench_outcome(metrics), **metrics, "reason":issue,
            }], title="MANAGED TUNNEL RESULT")
            iran = (tunnel["role"] == "iran" if tunnel["engine"] in ("ctunnel","rakhsh","tailscale","overal")
                    else (tunnel["role"] == "server") == (cfg["direction"] == "reverse"))
            peer = cfg.get("foreign_ip" if iran else "iran_ip")
            _save_bench_history({
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "foreign_ip": peer or address,
                "mode": "managed",
                "measurement": {"engine": tunnel["engine"], "transport": transport, **metrics},
            })
    except BENCH_SETUP_ERRORS as error:
        if getattr(console, "workflow_stage", None):
            raise
        console.print(Text(f"Benchmark failed: {error}", style="red"))
    pause()


def _prepare_managed_speed(tunnel, cfg, measurement, dagger_tun):
    from kerov_balance import tunnel_forwards
    has_mapping = any(row["proto"] in ("tcp", "both") for row in tunnel_forwards(tunnel, cfg))
    isolated = _managed_speed_case(tunnel, cfg)
    use_trial = isolated and (
        not has_mapping or Prompt.ask("Speed test path (isolated carrier or existing TCP forward)",
                                      choices=["isolated", "existing"], default="isolated") == "isolated")
    key = secrets.token_hex(32)
    trial = None
    if use_trial:
        address, port = "127.0.0.1", _added_port(
            {"port":IntPrompt.ask("Unused peer echo TCP port", default=49500)}, "port")
        trial = _isolated_speed_trial(tunnel, cfg, port, key)
        dial = lambda timeout: socket.create_connection(("127.0.0.1", trial["bind"]), timeout=timeout)
    else:
        address, port, dial = _managed_bench_path(tunnel, cfg, dagger_tun=dagger_tun)
    payload = {"kind": "managed", "echo_ip": address, "echo_port": port, "secret": key}
    if tunnel["engine"] == "tailscale":
        payload["tailnet"] = True
        console.print(Text("Measuring the Tailnet carrier on a temporary echo port on the peer."))
    if trial is not None:
        payload["isolated"] = trial
        console.print(Text(f"Isolated TCP measurement on carrier {trial['carrier']}. Existing user connections stay on their own tunnel."))
    if measurement is not None:
        payload["timed"] = True
    if dagger_tun is not None:
        payload["echo_iface"] = dagger_tun["name"]
    link = encode_link("kerov-test", payload)
    print_copyable_link("MANAGED TUNNEL BENCHMARK", link,
                        "On the peer select Speed test peer or Smart Benchmark → Peer Agent and paste this private link.")
    if not Confirm.ask("Peer echo ready. Start the measurements?", default=False):
        dial = None
    return address, port, dial, key, trial


def _run_ctunnel_benchmark(conn, iran_ip, *, peer_test=None):
    if not _ctunnel_ready():
        return "C-Tunnel core missing on Iran. Run the Kerov installer first."
    listener = subprocess.Popen([BINS["ctunnel"], "conntest-server", iran_ip],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 20
        output = bytearray()
        match = None
        while not match and time.monotonic() < deadline:
            if not select.select([listener.stdout], [], [], max(0, deadline - time.monotonic()))[0]:
                break
            data = os.read(listener.stdout.fileno(), 4096)
            if not data:
                break
            output.extend(data)
            match = re.search(rb"ctunnel-test://[A-Za-z0-9_-]+(?=['\s])", output)
        if not match:
            detail = re.sub(r"ctunnel-test://[A-Za-z0-9_-]*", "<test link>", output.decode(errors="replace"))
            return "C-Tunnel responder did not start. " + detail.strip()[-320:]
        link = match.group().decode()
        if peer_test is not None:
            return peer_test(conn, link)
        _send_bench_message(conn, {"action": "benchmark-ctunnel", "link": link})
        conn.settimeout(570)
        try:
            result = _read_bench_message(conn, limit=131072)
        finally:
            conn.settimeout(BENCH_CONTROL_TIMEOUT)
        return str(result.get("report", "No C-Tunnel report was returned."))[:48000]
    finally:
        if listener.poll() is None:
            listener.terminate()
        try:
            listener.wait(timeout=5)
        except subprocess.TimeoutExpired:
            listener.kill()
            listener.wait()
        listener.stdout.close()


def _run_ctunnel_peer_test(link):
    if not _ctunnel_ready():
        return "C-Tunnel core missing on Foreign. Run the Kerov installer first."
    if not isinstance(link, str) or not re.fullmatch(r"ctunnel-test://[A-Za-z0-9_-]{1,2048}", link):
        return "Invalid C-Tunnel benchmark link."
    try:
        result = subprocess.run([BINS["ctunnel"], "conntest", link], capture_output=True, text=True, timeout=515)
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"C-Tunnel peer test could not finish: {type(error).__name__}."
    if result.returncode:
        return "C-Tunnel peer test failed. " + result.stderr.strip()[:240]
    return result.stdout.strip()[:48000]


def parse_selection(value, options, minimum, maximum):
    picked = list(dict.fromkeys(part.strip() for part in value.split(",") if part.strip()))
    if minimum <= len(picked) <= maximum and all(key in options for key in picked):
        return picked
    raise ValueError(f"Select {minimum} to {maximum} of the listed options.")


def choose_many(label, options, *, defaults=(), minimum=1, maximum=None, cancel=False):
    choices = {str(i): key for i, (key, _, _) in enumerate(options, 1)}
    for (number, _), (_, title, detail) in zip(choices.items(), options):
        console.print(_menu_cell(number, title, detail))
    default = ",".join(number for number, key in choices.items() if key in defaults)
    while True:
        hint = ", 0 = Cancel" if cancel else ""
        value = Prompt.ask(f"{label} (comma-separated numbers{hint}, @ picker)", default=default).strip()
        if value=="@":
            marked=set(default.split(","))-{""}
            while True:
                pick=_pick_menu([("done","Apply selection",", ".join(sorted(marked)) or "Empty")]+
                    [(n,("● " if n in marked else "○ ")+title,detail) for n,(_,title,detail) in zip(choices,options)])
                if not pick or pick=="done":
                    break
                marked.symmetric_difference_update({pick})
            if not pick:
                continue
            value=",".join(n for n in choices if n in marked)
        if cancel and value == "0":
            return None
        try:
            return [choices[number] for number in parse_selection(value, choices, minimum, maximum or len(choices))]
        except ValueError as error:
            console.print(Text(str(error), style=BAD_C))


def _custom_benchmark_cases():
    directions = [("both", "Direct and Reverse", ""), ("reverse", "Reverse Only", ""), ("direct", "Direct Only", "")]
    _print_cli_options("CUSTOM BENCHMARK · DIRECTION", directions)
    direction = Prompt.ask("Custom benchmark direction", choices=[item[0] for item in directions], default="both")
    cases = [case for case in MATRIX_BENCH_CASES if direction in ("both", case[2])]
    cores = list(dict.fromkeys(engine for engine, _, _ in cases))
    if direction == "both":
        cores.append("ctunnel")
    selected = choose_many("Select benchmark cores", [(key, key, "Native Direct and Reverse suite" if key == "ctunnel" else "")
                                                      for key in cores], defaults=("backhaul", "brokennode"))
    candidates = [case for case in cases if case[0] in selected]
    if candidates:
        modes = [("all","All matching transports",""),("choose","Choose transports","")]
        _print_cli_options("CUSTOM BENCHMARK · TRANSPORTS", modes)
        if Prompt.ask("Custom benchmark transports", choices=["all","choose"], default="all") == "choose":
            candidates = choose_many("Select benchmark transports",
                                     [(case, f"{case[0]} / {case[1]}", case[2]) for case in candidates])
    return candidates, "ctunnel" in selected


def speed_test_menu():
    _print_cli_options("SPEED TEST", (
        ("1", "Measure a local tunnel", "Create a test link on the server with the forward"),
        ("2", "Start the peer responder", "Paste the test link on the other server"),
        ("0", "Back to Main Menu", ""),
    ))
    action = Prompt.ask("Select", choices=["0", "1", "2"], default="0")
    if action == "2":
        try:
            link = read_sync_link("Paste the speed-test peer link:")
            if not link:
                return
            cfg = decode_link(link, "kerov-test")
            if cfg.get("kind") != "managed":
                raise ValueError("Use the link generated by Speed Test for a managed tunnel.")
            _serve_managed_benchmark(cfg)
        except BENCH_SETUP_ERRORS as error:
            console.print(Text(f"Speed test peer failed: {error}", style="red"))
        pause()
    elif action == "1":
        speed_test_measure()


def speed_test_measure():
    tunnels = [item for item in list_tunnels() if _managed_bench_eligible(item)]
    selected = _select_managed_test_tunnel(tunnels)
    if selected is None:
        return
    mode = Prompt.ask("Speed test mode", choices=["timed", "classic"], default="timed")
    settings = {"mode": mode}
    if mode == "timed":
        settings.update(duration=IntPrompt.ask("Seconds per direction (5–30)", default=10),
                        streams=IntPrompt.ask("Parallel TCP connections (1–32)", default=4))
    try:
        _measure_managed_tunnel(selected, speed_measurement(settings))
    except BENCH_SETUP_ERRORS as error:
        console.print(Text(f"Speed test failed: {operation_error(error)}", style="red"))
        pause()


def _verify_finalists(results, run_case, board):
    finalists = sorted((i for i,r in enumerate(results) if bench_rank(r) >= 0),
                       key=lambda i: bench_rank(results[i]), reverse=True)[:3]
    samples = {i:[results[i]] for i in finalists}
    for repeat in (2, 3):
        board.title = f"VERIFY TOP PATHS · ROUND {repeat}/3"
        for i in finalists:
            if len(samples[i]) != repeat-1:
                continue
            test = run_case(i, repeat)
            if bench_rank(test) < 0:
                results[i].update(display_status="UNSTABLE", rounds=repeat-1,
                    reason=f"Verification {repeat}/3 failed: " + (test["reason"] or test["display_status"]))
                continue
            samples[i].append(test)
            results[i] = combine_runs(samples[i])


def benchmark_menu():
    render_header()
    _print_cli_options("SMART BENCHMARK", (
        ("1", "Iran Server (Coordinator)", "Create a test link and compare transports"),
        ("2", "Peer Agent", "Join with a kerov-test:// link"),
        ("3", "Benchmark History", "Past rankings and measurements"),
        ("4", "Speed Test / Managed Tunnel", "Measure upload and download through a running supported tunnel"),
        ("0", "Back to Main Menu", ""),
    ))
    c = Prompt.ask("Benchmark action", choices=["0", "1", "2", "3", "4"], default="0")
    if c == "0":
        return
    if c == "3":
        _show_bench_history()
        return
    if c == "4":
        speed_test_measure()
        return

    if c == "1":
        iran_ip = Prompt.ask("Iran Server Public IP", default=get_public_ip())
        ctrl_port = IntPrompt.ask("Benchmark Control Port (TCP)", default=49150)

        console.print(_cli_rule(_section_title("BENCHMARK PROFILE"), style=DIVIDER, align="left"))
        for option in (
            ("1", "Quick Mode", "8 selected transports"),
            ("2", "Full Mode", f"{len(MATRIX_BENCH_CASES)} matrix cases + C-Tunnel native tests"),
            ("3", "Reverse Only", "All Reverse cases"),
            ("4", "Direct Only", "All Direct cases"),
            ("5", "Custom Cores", "Choose which cores to test"),
            ("6", "C-Tunnel Native", "Direct and Reverse suite"),
        ):
            console.print(_menu_cell(*option))
        mode_c = Prompt.ask("Profile", choices=["1", "2", "3", "4", "5", "6"], default="2")
        run_ctunnel_bench = mode_c in ("2", "6")
        if mode_c == "1":
            mode_name = "quick"
            bench_cases = [
                ("backhaul", "tcpmux", "reverse"), ("backhaul", "anytls", "reverse"),
                ("brokennode", "mtcpobf", "reverse"), ("brokennode", "quic", "reverse"),
                ("dagger", "quantum", "reverse"), ("dagger", "xhttp", "reverse"),
                ("paqet", "fast", "direct"), ("kerov-udp", "faketcp+wireguard", "direct"),
            ]
        elif mode_c == "3":
            mode_name = "reverse"
            bench_cases = [x for x in MATRIX_BENCH_CASES if x[2] == "reverse"]
        elif mode_c == "4":
            mode_name = "direct"
            bench_cases = [x for x in MATRIX_BENCH_CASES if x[2] == "direct"]
        elif mode_c == "5":
            mode_name = "custom"
            bench_cases, run_ctunnel_bench = _custom_benchmark_cases()
        elif mode_c == "6":
            mode_name = "ctunnel"
            bench_cases = []
        else:
            mode_name = "full"
            bench_cases = list(MATRIX_BENCH_CASES)

        selected_engines = {engine for engine, _, _ in bench_cases}
        spoof_opts = None
        if (mode_c in ("2", "3", "4") or (mode_c == "5" and "brokennode" in selected_engines)) and Confirm.ask(
            "Include BrokenNode IP-Spoofing (spoof) in benchmark?", default=False
        ):
            w1 = Prompt.ask("  White IP #1 (Iran spoof source)").strip()
            w2 = Prompt.ask("  White IP #2 (Foreign spoof source)").strip()
            carriers_raw = Prompt.ask("  Spoof carriers (comma-separated)", default="udp,tcp,icmp,gre")
            carriers = [x.strip().lower() for x in carriers_raw.split(",") if x.strip().lower() in ("udp", "tcp", "icmp", "gre")]
            if w1 and w2 and carriers:
                spoof_opts = {"w1": _added_ipv4(w1), "w2": _added_ipv4(w2)}
                directions = (tuple(dict.fromkeys(case[2] for case in bench_cases if case[0] == "brokennode"))
                              if mode_c == "5" else ("reverse", "direct") if mode_c == "2" else (mode_name,))
                for direction in directions:
                    for carrier in dict.fromkeys(carriers):
                        bench_cases.append(("brokennode", f"spoof/{carrier}", direction))
                console.print(f"  [green]✔ Added BrokenNode IP-Spoofing: {', '.join('spoof/' + x for x in carriers)}[/]")

        secret = secrets.token_hex(32)
        test_payload = {"iran_ip": iran_ip, "ctrl_port": ctrl_port, "secret": secret}
        if any(case in DAGGER_TUN_BENCH_CASES for case in bench_cases):
            test_payload["dagger_tun_matrix"] = True
        if (any(case in ADDED_BENCH_CASES for case in bench_cases) or test_payload.get("dagger_tun_matrix")
                or any(case in SYNCHRONIZED_BENCH_CASES for case in bench_cases)):
            test_payload["temporary_matrix"] = True
            test_payload["synchronized_cases"] = True
        if "overal" in selected_engines:
            test_payload["overal_matrix"] = True
        if "rakhsh" in selected_engines:
            test_payload["rakhsh_matrix"] = True
        if "kerov-udp" in selected_engines:
            test_payload["kerov_udp_matrix"] = True
        if run_ctunnel_bench:
            test_payload["ctunnel_matrix"] = True
        if spoof_opts:
            test_payload["spoof"] = spoof_opts
            if any(engine == "brokennode" and tr.startswith("spoof/") and direction == "direct"
                   for engine, tr, direction in bench_cases):
                test_payload["brokennode_direct"] = True
        test_link = encode_link("kerov-test", test_payload)

        print_copyable_link(
            "BENCHMARK LINK READY",
            test_link,
            f"Paste this exact single line on your FOREIGN server (Smart Benchmark -> Option 2). Waiting on TCP {ctrl_port}..."
        )

        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", ctrl_port))
        srv.listen(1)
        srv.settimeout(BENCH_PEER_WAIT)
        try:
            conn, addr = srv.accept()
        except socket.timeout:
            console.print("[red]✗ Timed out waiting for Foreign server.[/]")
            srv.close()
            pause()
            return
        srv.close()
        conn.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        conn.settimeout(15)
        auth = b""
        try:
            while not auth.endswith(b"\n") and len(auth) < 512:
                ch = conn.recv(1)
                if not ch:
                    break
                auth += ch
        except socket.timeout:
            pass
        expected = hmac.new(secret.encode(), b"kerov-bench", "sha256").hexdigest()
        auth_line = auth.decode(errors="ignore").strip()
        auth_expected = f"AUTH {expected}"
        if test_payload.get("temporary_matrix") and hmac.compare_digest(auth_line, auth_expected):
            console.print("[red]Update the Foreign server to Kerov v2.3.6 or later for this matrix.[/]")
            conn.close()
            pause()
            return
        if test_payload.get("temporary_matrix"):
            auth_expected += " TEMP1"
        if test_payload.get("ctunnel_matrix"):
            if hmac.compare_digest(auth_line, auth_expected):
                console.print("[red]Update the Foreign server to Kerov v2.3.10 for C-Tunnel testing.[/]")
                conn.close()
                pause()
                return
            auth_expected += " CT1"
        if test_payload.get("brokennode_direct"):
            if hmac.compare_digest(auth_line, auth_expected):
                console.print("[red]Update the Foreign server to Kerov v2.3.11 for BrokenNode Direct testing.[/]")
                conn.close()
                pause()
                return
            auth_expected += " BD1"
        if test_payload.get("dagger_tun_matrix"):
            if hmac.compare_digest(auth_line, auth_expected):
                console.print("[red]Update the Foreign server to Kerov v2.3.12 for native Dagger TUN testing.[/]")
                conn.close()
                pause()
                return
            auth_expected += " DT1"
        if test_payload.get("synchronized_cases"):
            if hmac.compare_digest(auth_line, auth_expected):
                console.print("[red]Update Foreign to Kerov v2.3.13 for the synchronized transport cases.[/]")
                conn.close()
                pause()
                return
            auth_expected += " MX1"
        if test_payload.get("kerov_udp_matrix"):
            if hmac.compare_digest(auth_line, auth_expected):
                console.print("[red]Update Foreign to Kerov v2.3.14 or later for the real WireGuard benchmark.[/]")
                conn.close()
                pause()
                return
            auth_expected += " KW1"
        if test_payload.get("rakhsh_matrix"):
            if hmac.compare_digest(auth_line, auth_expected):
                console.print("[red]Update both servers to the same Kerov version for the complete Rakhsh benchmark.[/]")
                conn.close()
                pause()
                return
            auth_expected += " RK1"
        if test_payload.get("overal_matrix"):
            if hmac.compare_digest(auth_line, auth_expected):
                console.print("[red]Update Foreign to Kerov 5.0.0 or later for Overal-Tun tests.[/]")
                conn.close()
                pause()
                return
            auth_expected += " OT1"
        if not hmac.compare_digest(auth_line, auth_expected):
            console.print(f"[red]✗ Rejected unauthenticated connection from {addr[0]}.[/]")
            conn.close()
            pause()
            return
        conn.settimeout(BENCH_CONTROL_TIMEOUT)
        foreign_ip = addr[0]
        rakhsh_ipv6 = None
        if test_payload.get("rakhsh_matrix"):
            from kerov_rakhsh import global_ipv6
            try:
                setup = _read_bench_message(conn)
                rakhsh_ipv6 = (global_ipv6(), setup.get("rakhsh_ipv6"))
            except BENCH_SETUP_ERRORS as error:
                conn.close()
                raise ValueError(f"Rakhsh benchmark setup failed: {error}") from error
        console.print(f"[bold green]✔ Foreign server connected from {foreign_ip}! Starting {mode_name.upper()} matrix ({len(bench_cases)} tests)...[/]\n")

        results = []
        completed_matrix = False
        ctunnel_report = ""
        tmpdir = Path(tempfile.mkdtemp(prefix="kerov-bench-"))
        try:
            if bench_cases:
                with BenchmarkBoard(f"CONNECTION TEST · {mode_name.upper()}", bench_cases) as board:
                    def run_case(idx, repeat):
                        eng, tr, direction = bench_cases[idx]
                        tport = 49200 + idx
                        fport = 49500 + idx
                        board.mark(idx, "SETUP", round=repeat)

                        note = ""
                        if ((eng, tr, direction) in ADDED_BENCH_CASES or (eng, tr, direction) in DAGGER_TUN_BENCH_CASES
                                or (eng, tr, direction) in SYNCHRONIZED_BENCH_CASES):
                            metrics, display_status, note = _run_added_bench(
                                conn, (eng, tr, direction), iran_ip, foreign_ip, tport, fport, secret,
                                tmpdir, board, idx, ipv6=rakhsh_ipv6 if tr == "shabdiz-gre6" else None,
                            )
                        elif eng == "brokennode" and direction == "direct" and tr.startswith("spoof/"):
                            metrics, display_status, note = _run_brokennode_direct_bench(
                                conn, tr, iran_ip, foreign_ip, tport, fport, secret, tmpdir, spoof_opts, board, idx,
                            )
                        else:
                            cmd = {"action": "start", "engine": eng, "transport": tr, "tport": tport, "fport": fport}
                            conn.sendall((json.dumps(cmd) + "\n").encode())
                            resp = _read_bench_line(conn, limit=128)

                            display_status = "SKIPPED" if resp == "SKIP" else "START FAIL"
                            if eng == "paqet" and resp == "SKIP":
                                note = "paqet-plus could not start on Foreign. Check Peer Agent output and the installed core."
                            metrics = None
                            proc = None
                            try:
                                if resp == "OK":
                                    proc = _spawn_bench_proc(eng, tr, "iran", iran_ip, foreign_ip, tport, fport,
                                                             secret, tmpdir, spoof_opts=spoof_opts)
                                if proc:
                                    board.mark(idx, "WARMUP")
                                    time.sleep(3.0 if (tr.startswith("spoof/") or tr.startswith("tun/")) else 2.2)
                                    if proc.poll() is not None:
                                        note = f"{eng}/{tr} exited on Iran during startup (code {proc.returncode})."
                                    else:
                                        errors = []
                                        metrics = _probe_local_port(
                                            fport, on_progress=lambda *event: board.probe(idx, *event),
                                            on_echo_error=errors.append, on_speed=board._collect_speed_sample if console.is_terminal else None,
                                        )
                                        display_status = _bench_outcome(metrics) if metrics else "NO ECHO"
                                        if not metrics and errors:
                                            note = f"{eng}/{tr} echo through local port {fport} failed: {errors[-1]}"
                            except BENCH_SETUP_ERRORS as error:
                                note = str(error).splitlines()[0][:240]
                            finally:
                                if proc:
                                    proc.terminate()
                                    try:
                                        proc.wait(timeout=3)
                                    except subprocess.TimeoutExpired:
                                        proc.kill()
                                        proc.wait()
                                if tr.startswith("spoof/"):
                                    run_cmd("ip link del kspbench0 2>/dev/null || true; ip link del bhbench0 2>/dev/null || true; ip link del dcbench0 2>/dev/null || true")
                                elif tr.startswith("tun/"):
                                    run_cmd("ip link del bhbench0 2>/dev/null || true; ip link del dcbench0 2>/dev/null || true")
                                _send_bench_message(conn, {"action": "stop"})
                                _read_bench_line(conn, limit=128)
                        board.mark(idx, display_status, **(metrics or {}))
                        if not metrics:
                            metrics = {"rtt": 9999, "jitter": 0, "loss": 100, "mbps": 0, "ul_mbps": 0}
                        row = {"engine": eng, "transport": tr, "direction": direction, **metrics,
                                        "display_status": display_status, "reason": note}
                        if tr == "shabdiz-gre6" and rakhsh_ipv6 and all(rakhsh_ipv6):
                            row["ipv6"] = rakhsh_ipv6
                        return row

                    for idx in range(len(bench_cases)):
                        results.append(run_case(idx, 1))
                    _verify_finalists(results, run_case, board)

            if run_ctunnel_bench:
                console.print(_cli_rule(_section_title("C-TUNNEL / NATIVE BENCHMARK"), style=DIVIDER, align="left"))
                with console.status("Testing the C-Tunnel Direct and Reverse catalog. Allow up to 9 minutes."):
                    ctunnel_report = _run_ctunnel_benchmark(conn, iran_ip)
            conn.sendall((json.dumps({"action": "done"}) + "\n").encode())
            completed_matrix = len(results) == len(bench_cases)
        except Exception as e:
            console.print(f"\n[yellow]! Benchmark interrupted ({e}). Showing results collected so far...[/]\n")
        finally:
            try:
                conn.close()
            except Exception:
                pass
            shutil.rmtree(tmpdir, ignore_errors=True)

        for row in results:
            row["score"] = bench_rank(row)
            row["partial"] = not completed_matrix
            row["winnerEligible"] = completed_matrix and row.get("rounds") == 3 and row["score"] >= 0
        results.sort(key=lambda x: (x["winnerEligible"], x["score"]), reverse=True)
        if results:
            _render_bench_results(results, title="BENCHMARK RESULTS" if completed_matrix else "PARTIAL RESULTS · NO WINNER")
        if ctunnel_report:
            console.print(_cli_rule(_section_title("C-TUNNEL / NATIVE RESULTS"), style=DIVIDER, align="left"))
            console.print(Text(ctunnel_report))
        if results and results[0]["winnerEligible"]:
            best = results[0]
            _save_bench_history({
                "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "foreign_ip": foreign_ip,
                "mode": mode_name,
                "winner": best,
            })
            performance = (f"Authenticated UDP echo · RTT {best['rtt']:.1f} ms · loss {best['loss']:.0f}%"
                           if best.get("udp") and not best["mbps"] else
                           f"↓{best['mbps']:.1f} / ↑{best.get('ul_mbps',0):.1f} Mbps | RTT {best['rtt']:.1f} ms")
            send_telegram_alert(
                f"<b>Kerov Benchmark Complete</b> ({mode_name})\n"
                f"Winner: <b>{best['engine'].upper()} / {best['transport']}</b>\n{performance}"
            )
            console.print(_cli_panel(
                f"[bold green]BENCHMARK WINNER[/] [bold white]{best['engine'].upper()}[/] → [bold cyan]{best['transport']}[/] "
                f"([yellow]{best['direction'].upper()}[/]) • {performance}\n\n"
                "[bold yellow]Press [D] for 1-Click Deploy Winner on this server, or [Enter] to return.[/]",
                border_style="green", box=box.ROUNDED
            ))
            flush_stdin()
            act = input("  Choice [D = Deploy Winner / Enter = Back]: ").strip().lower()
            if act == "d":
                _quick_deploy_winner(best, iran_ip, foreign_ip, spoof_opts=spoof_opts)
                pause()
        else:
            pause()

    else:
        link = read_sync_link("Paste kerov-test:// link from the probing server:")
        if not link:
            return
        try:
            cfg = decode_link(link, "kerov-test")
        except Exception as e:
            console.print(f"\n[red]✗ Invalid test link: {e}[/]")
            pause()
            return

        if isinstance(cfg, dict) and cfg.get("kind") == "managed":
            try:
                _serve_managed_benchmark(cfg)
            except (ValueError, TypeError, KeyError, OSError) as error:
                console.print(Text(f"Peer echo failed: {error}", style="red"))
            except KeyboardInterrupt:
                console.print("[yellow]Peer echo stopped.[/]")
            pause()
            return

        iran_ip = cfg["iran_ip"]
        ctrl_port = cfg["ctrl_port"]
        secret = cfg["secret"]
        spoof_opts = cfg.get("spoof")
        foreign_ip = get_public_ip()
        console.print(f"[cyan]Connecting to Iran benchmark coordinator {iran_ip}:{ctrl_port}...[/]")

        tmpdir = Path(tempfile.mkdtemp(prefix="kerov-bench-agent-"))
        proc = None
        stop_ev = None
        temporary = ExitStack()
        test_endpoint = None
        direct_probe_port = None
        try:
            with socket.create_connection((iran_ip, ctrl_port), timeout=15) as s:
                auth_line = "AUTH " + hmac.new(secret.encode(), b"kerov-bench", "sha256").hexdigest()
                if cfg.get("temporary_matrix"):
                    auth_line += " TEMP1"
                if cfg.get("ctunnel_matrix"):
                    auth_line += " CT1"
                if cfg.get("brokennode_direct"):
                    auth_line += " BD1"
                if cfg.get("dagger_tun_matrix"):
                    auth_line += " DT1"
                if cfg.get("synchronized_cases"):
                    auth_line += " MX1"
                if cfg.get("kerov_udp_matrix"):
                    auth_line += " KW1"
                if cfg.get("rakhsh_matrix"):
                    auth_line += " RK1"
                if cfg.get("overal_matrix"):
                    auth_line += " OT1"
                s.sendall((auth_line + "\n").encode())
                if cfg.get("rakhsh_matrix"):
                    from kerov_rakhsh import global_ipv6
                    _send_bench_message(s, {"rakhsh_ipv6":global_ipv6()})
                s.settimeout(BENCH_CONTROL_TIMEOUT)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                console.print("[bold green]✔ Connected! Running synchronized tests (watch results on Iran)...[/]")
                f = s.makefile("r")
                for line in f:
                    msg = json.loads(line.strip())
                    act = msg["action"]
                    if act == "benchmark-ctunnel":
                        console.print(Text("C-Tunnel native test running…", style=ACCENT))
                        report = _run_ctunnel_peer_test(msg["link"])
                        _send_bench_message(s, {"report": report})
                    elif act == "start-temporary":
                        temporary.close()
                        test_endpoint = None
                        try:
                            case, fport = tuple(msg["case"]), int(msg["fport"])
                            config, probe_side, case_key = _temporary_bench_config(
                                case, iran_ip, msg["foreign_ip"], msg["tport"], fport, secret,
                                ipv6=msg.get("ipv6")
                            )
                            ready = {"ready": True}
                            if config["engine"] == "overal" and not cfg.get("overal_matrix"):
                                raise ValueError("This benchmark link does not support Overal-Tun.")
                            if config["engine"] == "kerov-udp":
                                if not cfg.get("kerov_udp_matrix"):
                                    raise ValueError("This benchmark link does not support WireGuard key exchange.")
                                config["wg_peer"] = _validate_bench_wg_key(msg["options"].get("wg_public"))
                                config["wg_private"], ready["wg_public"] = _kerov_udp_bench_keys()
                            detail = temporary.enter_context(_temporary_bench_endpoint(
                                config, "foreign", probe_side, fport, case_key, tmpdir))
                            test_endpoint = (config, probe_side, fport, case_key, detail)
                            _send_bench_message(s, ready)
                            console.print(Text(f"● READY  {case[0]} / {case[1]}", style=OK_C))
                        except BENCH_SETUP_ERRORS as error:
                            temporary.close()
                            _send_bench_message(s, {"ready": False, "missing": isinstance(error, FileNotFoundError),
                                                    "error": str(error).splitlines()[0][:240]})
                    elif act == "probe-temporary":
                        if test_endpoint is None or test_endpoint[1] != "foreign":
                            raise ValueError("No Foreign probe endpoint is ready.")
                        config, _, fport, case_key, _ = test_endpoint

                        def progress(phase, echoes, down=None):
                            _send_bench_message(s, {"phase": phase, "echoes": echoes, "down": down})

                        errors = []
                        measured = _probe_temporary_bench(config, "foreign", fport, case_key, progress, errors.append)
                        _send_bench_message(s, {"result": measured, "detail": str(errors[-1])[:240] if errors else ""})
                    elif act == "temporary-diagnostics":
                        detail = test_endpoint[4] if test_endpoint else None
                        _send_bench_message(s, {"detail": detail() if detail else ""})
                    elif act == "stop-temporary":
                        temporary.close()
                        test_endpoint = None
                        _send_bench_message(s, {"stopped": True})
                    elif act == "start-brokennode-direct":
                        try:
                            if not cfg.get("brokennode_direct") or not spoof_opts or proc is not None:
                                raise ValueError("No BrokenNode Direct case can be started.")
                            tport, fport = msg["tport"], msg["fport"]
                            if (type(tport) is not int or type(fport) is not int or
                                    not 49200 <= tport < 49500 or fport != tport + 300):
                                raise ValueError("Invalid BrokenNode Direct benchmark ports.")
                            if msg["transport"] not in ("spoof/udp", "spoof/tcp", "spoof/icmp", "spoof/gre"):
                                raise ValueError("Invalid BrokenNode Direct carrier.")
                            _check_added_listeners([("tcp", fport)])
                            proc = _spawn_bench_proc(
                                "brokennode", msg["transport"], "foreign", iran_ip, foreign_ip,
                                tport, fport, secret, tmpdir, spoof_opts=spoof_opts, direction="direct",
                            )
                            if not proc:
                                raise FileNotFoundError("BrokenNode core missing on Foreign.")
                            direct_probe_port = fport
                            _send_bench_message(s, {"ready": True})
                        except BENCH_SETUP_ERRORS as error:
                            _send_bench_message(s, {"ready": False, "error": str(error).splitlines()[0][:240]})
                    elif act == "probe-brokennode-direct":
                        if direct_probe_port is None:
                            raise ValueError("No BrokenNode Direct endpoint is ready.")

                        def progress(phase, echoes, down=None):
                            _send_bench_message(s, {"phase": phase, "echoes": echoes, "down": down})

                        key = _brokennode_direct_echo_key(secret, direct_probe_port)
                        measured = (_probe_local_port(direct_probe_port, key=key, on_progress=progress)
                                    if proc.poll() is None else None)
                        _send_bench_message(s, {"result": measured})
                    elif act == "start":
                        stop_ev = threading.Event()
                        threading.Thread(target=_start_echo_sink, args=(msg["fport"], stop_ev), daemon=True).start()
                        try:
                            proc = _spawn_bench_proc(
                                msg["engine"], msg["transport"], "foreign", iran_ip, foreign_ip,
                                msg["tport"], msg["fport"], secret, tmpdir, spoof_opts=spoof_opts
                            )
                        except BENCH_SETUP_ERRORS as error:
                            proc = None
                            console.print(Text(str(error).splitlines()[0], style=WARN_C))
                        state = Text("● READY" if proc else "○ SKIPPED", style=OK_C if proc else MUTED)
                        state.append(f"  {msg['engine']} / {msg['transport']}", style=CREAM)
                        console.print(state)
                        s.sendall(b"OK\n" if proc else b"SKIP\n")
                    elif act == "stop":
                        direct_probe_port = None
                        if proc:
                            proc.terminate()
                            try:
                                proc.wait(timeout=3)
                            except subprocess.TimeoutExpired:
                                proc.kill()
                            proc = None
                        run_cmd("ip link del kspbench0 2>/dev/null || true; ip link del bhbench0 2>/dev/null || true; ip link del dcbench0 2>/dev/null || true")
                        if stop_ev:
                            stop_ev.set()
                            stop_ev = None
                        s.sendall(b"STOPPED\n")
                    elif act == "done":
                        console.print("[bold green]✔ Benchmark finished! Check ranked results on Iran server.[/]")
                        break
        except Exception as e:
            console.print(f"[red]✗ Benchmark error: {e}[/]")
        finally:
            temporary.close()
            if proc:
                proc.terminate()
            shutil.rmtree(tmpdir, ignore_errors=True)
        pause()


# ==============================================================================
#  LIVE MONITOR HUD (REAL-TIME SPARKLINES + TUNNEL HEALTH)
# ==============================================================================

def tunnel_device(tunnel, counters):
    name, engine = tunnel["name"], tunnel["engine"]
    defaults = {"gretap-ipsec": f"kgt{name[:8]}", "kerov-udp": f"kwg{name[:8]}"}
    if engine in defaults:
        candidate = tunnel.get("interface") or defaults[engine]
    elif engine in ("dagger", "backhaul") and tunnel["transport"].startswith("tun"):
        candidate = {"dagger": f"dc{name[:8]}", "backhaul": ""}[engine]
        if engine == "backhaul":
            try:
                text = Path(tunnel["config"]).read_text()
            except OSError:
                text = ""
            match = re.search(r'(?m)^\[tun\]\s*\n[^\[]*?^name\s*=\s*"([A-Za-z0-9_-]{1,15})"', text)
            candidate = match[1] if match else f"bh{name[:6]}"
        if engine == "dagger":
            try:
                candidate = json.loads(Path(tunnel["config"]).read_text())["tun"]["name"]
            except (OSError, TypeError, KeyError, ValueError):
                pass
    elif engine == "ctunnel":
        candidate = "ct-" + (tunnel.get("native_name") or tunnel["name"])
    elif engine == "brokennode" and tunnel["transport"] == "spoof":
        candidate = tunnel.get("interface") or f"sp{name[:6]}"
    else:
        candidate = ""
    return candidate if candidate in counters else ""


def traffic_rate(before, after, seconds):
    if not before or not after or seconds <= 0:
        return None
    return [round(max(0, new - old) * 8e-6 / seconds, 3)
            for old, new in zip((before.bytes_recv, before.bytes_sent), (after.bytes_recv, after.bytes_sent))]


InterfaceBytes = namedtuple("InterfaceBytes", "bytes_recv bytes_sent")


def network_counters():
    counters = psutil.net_io_counters(pernic=True)
    for device in Path("/run/ctunnel/l4").glob("ct-*"):
        try:
            stats = device / "statistics"
            counters.setdefault(device.name, InterfaceBytes(
                int((stats / "rx_bytes").read_text()), int((stats / "tx_bytes").read_text())))
        except (OSError, ValueError):
            continue
    return counters


TCP_CARRIERS = {
    "backhaul": {name for name, _ in BACKHAUL_TRANSPORTS if name != "tun"},
    "brokennode": {"tcp", "tcpobf", "mtcp", "mtcpobf", "ws", "wsobf", "tcpnomux"},
    "dagger": {"tcp", "ws", "wss", "http", "https", "xhttp", "xhttps", "dc6"},
}


def tcp_carrier(tunnel):
    pid = tunnel.get("traffic_fields", {}).get("MainPID", "")
    if not pid.isdecimal() or not int(pid) or tunnel["transport"] not in TCP_CARRIERS.get(tunnel["engine"], ()):
        return None
    _, _, port = tunnel.get("endpoint", "").rpartition(":")
    if not port.isdecimal() or not 1 <= int(port) <= 65535:
        return None
    return int(pid), tunnel["role"] == "server", int(port)


def read_tcp_carriers(targets):
    """Read TCP_INFO for carrier sockets owned by the service, excluding forward sockets."""
    try:
        result = subprocess.run(["ss", "-HtinpeO", "state", "established"],
                                capture_output=True, text=True, timeout=1.5)
        if result.returncode:
            return None
    except (OSError, subprocess.TimeoutExpired):
        return None
    samples = {key: {} for key in targets}
    for line in result.stdout.splitlines():
        fields = line.split(maxsplit=6)
        if len(fields) < 4:
            continue
        # With one protocol and an explicit state filter, ss may omit State and Netid.
        index = 0
        while index < len(fields) and not fields[index].isdigit():
            index += 1
        if index + 3 >= len(fields):
            continue
        local, peer = fields[index + 2:index + 4]
        ports = [(server, port) for server, address in ((True, local), (False, peer))
                 if (port := address.rsplit(":", 1)[-1]).isdigit()]
        matching = {(int(pid), server, int(port)) for pid in re.findall(r"\bpid=(\d+)", line)
                    for server, port in ports} & targets
        if not matching:
            continue
        cookie = re.search(r"\bsk:([\da-f]+)", line)
        rx = re.search(r"\bbytes_received:(\d+)", line)
        tx = re.search(r"\bbytes_sent:(\d+)", line) or re.search(r"\bbytes_acked:(\d+)", line)
        for key in matching:
            samples[key][(cookie[1] if cookie else "", local, peer)] = InterfaceBytes(
                int(rx[1]) if rx else 0, int(tx[1]) if tx else 0)
    return samples


class TunnelTraffic:
    def __init__(self):
        self.previous = {}
        self.socket_samples = {}
        self.accounting_attempted = {}
        self.next_accounting_attempt = 0
        self.sampled = time.monotonic()

    def service_counter(self, tunnel, now):
        fields = tunnel.get("traffic_fields", {})
        if (fields.get("IPAccounting") == "no" and now >= self.next_accounting_attempt
                and now >= self.accounting_attempted.get(tunnel["service"], 0)):
            self.accounting_attempted[tunnel["service"]] = now + 300
            self.next_accounting_attempt = now + 1
            try:
                subprocess.run(["systemctl", "set-property", "--runtime", "--no-block", "--",
                                  tunnel["service"] + ".service", "IPAccounting=yes"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                pass
        counters = [fields.get(prop, "") for prop in ("IPIngressBytes", "IPEgressBytes")]
        if fields.get("IPAccounting") == "yes" and all(c.isdecimal() and int(c) < 2**64 - 1 for c in counters):
            generation = fields.get("ActiveEnterTimestampMonotonic", "")
            return f"service:{tunnel['service']}:{generation}", InterfaceBytes(*map(int, counters))
        return None

    def sample(self, tunnels, counters):
        now = time.monotonic()
        devices = {row["name"]: tunnel_device(row, counters) for row in tunnels}
        carriers = {row["name"]: target for row in tunnels
                    if not devices[row["name"]] and row["status"] == "active"
                    and (target := tcp_carrier(row))}
        socket_samples = read_tcp_carriers(set(carriers.values())) if carriers else {}
        current = {}
        for name, device in devices.items():
            if device:
                current[name] = (device, counters[device])
        if socket_samples is not None:
            for name, target in carriers.items():
                source = f"tcp:{target[0]}:{target[2]}"
                previous_source, total = self.previous.get(name, ("", InterfaceBytes(0, 0)))
                if source != previous_source:
                    total = InterfaceBytes(0, 0)
                elif target in self.socket_samples:
                    delta_rx = delta_tx = 0
                    for key, counts in socket_samples[target].items():
                        old = self.socket_samples[target].get(key, InterfaceBytes(0, 0))
                        delta_rx += max(0, counts.bytes_recv - old.bytes_recv)
                        delta_tx += max(0, counts.bytes_sent - old.bytes_sent)
                    total = InterfaceBytes(total.bytes_recv + delta_rx, total.bytes_sent + delta_tx)
                current[name] = (source, total)
        for row in tunnels:
            if row["name"] not in current and row["status"] == "active":
                counter = self.service_counter(row, now)
                if counter:
                    current[row["name"]] = counter
        output = {}
        for name, (source, counts) in current.items():
            old_source, old = self.previous.get(name, ("", None))
            output[name] = (source, counts, traffic_rate(old, counts, now - self.sampled)
                            if old_source == source else None)
        self.previous, self.socket_samples, self.sampled = current, socket_samples or {}, now
        return output


def live_monitor_menu():
    _ui_width()
    window=24
    cpu_hist,mem_hist=deque(maxlen=120),deque(maxlen=120)
    rx_hist,tx_hist=deque(maxlen=120),deque(maxlen=120)
    prev = psutil.net_io_counters()
    prev_t = time.monotonic()
    tunnel_traffic = TunnelTraffic()

    def build_view():
        nonlocal prev, prev_t
        now_c = psutil.net_io_counters()
        now_t = time.monotonic()
        dt = max(now_t - prev_t, 0.1)
        rx = ((now_c.bytes_recv - prev.bytes_recv) * 8.0) / (dt * 1_000_000.0)
        tx = ((now_c.bytes_sent - prev.bytes_sent) * 8.0) / (dt * 1_000_000.0)
        prev, prev_t = now_c, now_t
        rx_hist.append(max(0.0, rx))
        tx_hist.append(max(0.0, tx))

        cpu = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()
        cpu_hist.append(cpu)
        mem_hist.append(mem.percent)
        def series(history,width):
            values=list(history)[-window:]
            width=min(width,len(values))
            return [max(values[i*len(values)//width:(i+1)*len(values)//width]) for i in range(width)]
        def percent_graph(history):
            width=max(5,min(26,console.width//2-8))
            return "".join(SPARK_CHARS[max(0,min(7,round(v*7/100)))] for v in series(history,width))
        graphs=f"CPU {percent_graph(cpu_hist)}  RAM {percent_graph(mem_hist)}"
        try:
            conns = str(len(psutil.net_connections(kind="inet")))
        except psutil.AccessDenied:
            conns = "—"
        tunnels = list_tunnels(traffic=True)
        tunnel_samples = tunnel_traffic.sample(tunnels, network_counters())

        if _compact() or console.width<88:
            panel=Text(f"CPU {cpu:.0f}% · RAM {mem.percent:.0f}% · {conns} conns\n",style=CREAM)
            panel.append(graphs+"\n",style=ACCENT)
            for arrow,val,hist in (("↓",rx,rx_hist),("↑",tx,tx_hist)):
                panel.append(f"{arrow} {max(0,val):.2f} Mbps  ",style=DOWN_C if arrow == "↓" else UP_C)
                panel.append("".join(SPARK_CHARS[min(7,round(7*x/max(.001,max(hist))))] for x in series(hist,max(3,console.width-23)))+"\n",style=MUTED)
            for row in tunnels:
                sample=tunnel_samples.get(row["name"])
                rates=sample[2] if sample else None
                panel.append(row["name"]+" · "+row["status"]+"\n",style=CREAM)
                panel.append((f"↓ {rates[0]:.2f} ↑ {rates[1]:.2f} Mbps" if rates else "No rate sample")+"\n",style=MUTED)
            return _cli_panel(panel,title=f"LIVE {window}s · +/- · Q")
        net_panel = _cli_panel(
            f"[bold cyan]↓ RX (Download):[/] [bold white]{rx:6.2f} Mbps[/]   {_sparkline(series(rx_hist,34), 'cyan', 34)}\n"
            f"[bold magenta]↑ TX (Upload):  [/] [bold white]{tx:6.2f} Mbps[/]   {_sparkline(series(tx_hist,34), 'magenta', 34)}\n\n"
            f"[bold cyan]CPU:[/] {_mini_bar(cpu, 14, 'cyan')} {cpu:4.1f}%   "
            f"[bold cyan]RAM:[/] {_mini_bar(mem.percent, 14, 'magenta')} {mem.used/1e9:.1f}/{mem.total/1e9:.1f} GB   "
            f"[bold cyan]Conns:[/] [white]{conns}[/]\n{graphs}",
            title=f"[bold cyan]LIVE · {window}s · +/- Zoom · Q Exit[/]",
            border_style="cyan", box=box.ROUNDED
        )

        tbl = _cli_table(title=_section_title("ACTIVE TUNNEL HEALTH"), box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}", expand=True)
        tbl.add_column("Name", style="bold white")
        tbl.add_column("Engine", style="magenta")
        tbl.add_column("Transport", style="cyan")
        tbl.add_column("Endpoint", style="dim")
        tbl.add_column("↓ / ↑ Mbps", justify="right")
        tbl.add_column("Counter", style="dim")
        tbl.add_column("Health", style="bold")
        for t in tunnels:
            label = _instance_status(t["engine"], t["status"], "ONLINE")
            badge = f"[bold green]● {label}[/]" if t["status"] == "active" else f"[bold red]○ {label}[/]"
            sample = tunnel_samples.get(t["name"])
            rates = sample[2] if sample else None
            speed = _rate_pair(rates[0], rates[1]) if rates is not None else "—"
            source = sample[0] if sample else ""
            counter = "TCP" if source.startswith("tcp:") else "Service IP" if source.startswith("service:") else source or "—"
            tbl.add_row(t["name"], t["engine"], t["transport"], t.get("endpoint", "-"), speed, counter, badge)
        if not tunnels:
            tbl.add_row("[dim]No tunnels[/]", "-", "-", "-", "-", "-", "[dim]-[/]")

        grid = Table.grid(expand=True)
        grid.add_row(net_panel)
        grid.add_row(tbl)
        return grid

    console.clear()
    try:
        import tty
        fd=sys.stdin.fileno() if sys.stdin.isatty() else None
        old=termios.tcgetattr(fd) if fd is not None else None
        try:
            if old:
                tty.setcbreak(fd,termios.TCSANOW)
            with Live(build_view(), refresh_per_second=1, console=console) as live:
                while True:
                    until=time.monotonic()+1
                    if not old:
                        time.sleep(1)
                    while old and time.monotonic()<until and select.select([fd],[],[],max(0,until-time.monotonic()))[0]:
                        key=os.read(fd,1)
                        if key in (b"q",b"Q",b""):
                            return
                        if key in (b"+",b"="):
                            window=max(6,window//2)
                        if key==b"-":
                            window=min(120,window*2)
                    live.update(build_view())
        finally:
            if old:
                termios.tcsetattr(fd,termios.TCSADRAIN,old)
    except KeyboardInterrupt:
        pass


# ==============================================================================
#  SMART WATCHDOG & TELEGRAM ALERTS
# ==============================================================================

_watch = WatchState()


def _group_problems(state, now):
    if not 0 <= now-state["sample"] < 12:
        return {}
    issues = {}
    for route in state["routes"]:
        if route.get("draining"):
            issues[route["name"]] = ""
            continue
        problems = []
        if "tcp" in route.get("protocols",["tcp"]):
            if not route.get("healthy"):
                problems.append("TCP probe failed")
            elif route.get("routingBlock") == "destination" or route.get("destinationReady") is False:
                problems.append("TCP destination unavailable")
        if "udp" in route.get("protocols",[]) and not route.get("udpHealthy"):
            problems.append("UDP probe failed")
        issues[route["name"]] = ", ".join(problems)
    return issues


def _local_problems(catalog, ports):
    issues = {}
    for entry in catalog:
        missing = []
        for mapping in entry["ports"]:
            kinds = ("tcp","udp") if mapping["proto"] == "both" else (mapping["proto"],)
            for kind in kinds:
                if kind in ports and mapping["bind"] not in ports[kind]:
                    missing.append(f"{kind}/{mapping['bind']}")
        if missing:
            issues[entry["name"]] = "missing local listener " + ", ".join(missing[:5])
    return issues


def _watch_one(tunnel, groups, local, now):
    service, status, name = tunnel["service"], tunnel["status"], tunnel["name"]
    if not re.fullmatch(r"(?:kerov-|ctunnel(?:-engine)?@)[A-Za-z0-9_.@-]+",service):
        raise ValueError("Unknown service")
    problem = status if status in ("failed","activating","unknown") else ""
    if status == "active":
        problem = groups.get(name,local.get(name,""))
        if tunnel.get("interface") and not (Path("/sys/class/net") / tunnel["interface"]).exists():
            problem = "missing interface"
    record = dict(service=service,status=status,problem=problem,
                  source="group" if name in groups else "listener" if name in local else "service")
    if not _watch.ready(service,problem,now,0 if status=="failed" else 90):
        return record
    if status != "failed":
        message = f"Kerov watchdog: {service} · {problem}"
        print(message,flush=True)
        send_telegram_alert(message)
        return record
    def system(*args):
        return subprocess.run(["systemctl",*args,service],capture_output=True,text=True,timeout=25)
    if system("is-failed","--quiet").returncode:
        return record
    # Avoid repeated restart cycles when a dependency or configuration is broken.
    attempts = [at for at in _watch_attempts.get(service,[]) if now-at < 3600]
    if len(attempts) >= 3:
        record["action"] = "restart limit reached"
    else:
        _watch_attempts[service] = attempts+[now]
        wall=time.time()
        _write_private_json(WATCH_REPORT.parent/"restart-budget.json",
            {key:[wall-(now-t) for t in stamps if now-t<3600] for key,stamps in _watch_attempts.items()})
        result = system("restart")
        active = system("is-active").stdout.strip()
        record["action"] = "restart failed" if result.returncode else "restart: "+(active or "unknown")
    message = f"Kerov watchdog: {service} · {record['action']}"
    print(message,flush=True)
    if len(attempts)<3 or now-_watch_limits.get(service,-3600)>=3600:
        if len(attempts)>=3:
            _watch_limits[service]=now
        send_telegram_alert(message)
    return record


_watch_attempts = {}
_watch_limits = {}
WATCH_REPORT = Path("/run/kerov-watchdog/status.json")


def watchdog_recover():
    from kerov_balance import STATUS, scan_catalog
    groups, local, errors, records = {}, {}, [], []
    try:
        groups = _group_problems(json.loads(STATUS.read_text()), time.time())
        if not groups:
            errors.append("empty or stale group status")
    except FileNotFoundError:
        if (KEROV_ETC/"balance-entry.json").exists():
            errors.append("group status unavailable or group stopped")
    except (KeyError,OSError,ValueError,TypeError,AttributeError):
        errors.append("group status unavailable")
    try:
        catalog, _ = scan_catalog()
        if catalog:
            ports = {}
            for kind in ("tcp","udp"):
                try:
                    ports[kind] = _listening_ports(kind)
                except (OSError,subprocess.SubprocessError):
                    errors.append(kind+" listener check unavailable")
            local = _local_problems(catalog,ports)
            if len(ports)==2:
                for entry in catalog:
                    local.setdefault(entry["name"],"")
    except (OSError,ValueError,TypeError,KeyError,AttributeError,subprocess.SubprocessError):
        errors.append("local catalog unavailable")
    now = time.monotonic()
    watched=list_tunnels()
    for tunnel in watched:
        try:
            records.append(_watch_one(tunnel,groups,local,now))
        except (OSError,ValueError,TypeError,KeyError,AttributeError,subprocess.SubprocessError) as error:
            errors.append(f"{tunnel.get('name','?')}: {type(error).__name__}")
    if records:
        active={t.get("service") for t in watched}
        for mapping in (_watch_attempts,_watch_limits,_watch.last,_watch.since):
            for service in list(mapping):
                if service not in active:
                    mapping.pop(service,None)
    report = dict(sample=time.time(),checks=records,errors=errors)
    _write_private_json(WATCH_REPORT, report)
    return report


def watch_summary():
    try:
        data=json.loads(WATCH_REPORT.read_text())
        age=max(0,int(time.time()-data["sample"]))
        interval=int(_load_watchdog_cfg().get("interval",30))
        return dict(age=age,stale=age>max(90,interval*3),checks=data["checks"],errors=data["errors"])
    except (ValueError,TypeError,KeyError,OSError,OverflowError):
        return dict(age=None,stale=True,checks=[],errors=[])


def _resume_watch(now,wall):
    try:
        saved=json.loads((WATCH_REPORT.parent/"restart-budget.json").read_text())
        for name,stamps in saved.items():
            attempts=[now-(wall-at) for at in stamps if 0<=wall-at<3600]
            if attempts:
                _watch_attempts[name]=attempts
                _watch.last[name]=max(attempts)
    except (ValueError,OSError,TypeError,AttributeError):
        pass


def run_watchdog_daemon():
    _resume_watch(time.monotonic(),time.time())
    while True:
        cfg = _load_watchdog_cfg()
        try:
            interval = max(10, min(3600, int(cfg.get("interval", 30))))
        except (TypeError, ValueError):
            interval = 30
        try:
            watchdog_recover()
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
            print(f"Watchdog check failed: {type(error).__name__}", flush=True)
        time.sleep(interval)


def watchdog_menu():
    while True:
        render_header()
        cfg = _load_watchdog_cfg()
        active = run_cmd(["systemctl", "is-active", "kerov-watchdog"]).stdout.strip() == "active"
        st_str = "[bold green]● ACTIVE[/]" if active else "[bold red]○ STOPPED[/]"
        tg_str = "[green]CONFIGURED[/]" if (cfg.get("tg_token") and cfg.get("tg_chat_id")) else "[dim]Not Set[/]"

        console.print(f"Watchdog {st_str}  ·  Interval {cfg.get('interval', 30)}s  ·  Telegram {tg_str}")
        if active and WATCH_REPORT.is_file():
            try:
                report = json.loads(WATCH_REPORT.read_text())
                age = max(0,int(time.time()-report["sample"]))
                console.print(Text(f"Last check {age}s ago · {len(report['checks'])} services"))
                if watch_summary()["stale"]:
                    console.print(Text("Stale report. Review kerov-watchdog logs.",style=WARN_C))
                for item in report["checks"]:
                    if item.get("problem"):
                        console.print(Text(f"{item['service']} · {item['problem']} · {item.get('action','')}",style=BAD_C))
                for issue in report["errors"]:
                    console.print(Text(issue,style=BAD_C))
            except (ValueError,TypeError,OSError,KeyError,AttributeError):
                console.print(Text("Watchdog report unavailable."))
        _print_cli_options("WATCHDOG & ALERTS", (
            ("1", "Enable / Start Watchdog", ""),
            ("2", "Disable / Stop Watchdog", ""),
            ("3", "Set Check Interval", "seconds"),
            ("4", "Configure Telegram Bot Alerts", ""),
            ("5", "Send Test Telegram Alert", ""),
            ("0", "Back to Main Menu", ""),
        ))
        ch = Prompt.ask("Action", choices=["0", "1", "2", "3", "4", "5"], default="0")
        if ch == "0":
            return
        elif ch == "1":
            try:
                write_systemd("kerov-watchdog", "Smart Watchdog Daemon",
                              "/usr/bin/python3 /opt/kerov/kerov.py --watchdog", check=True)
            except subprocess.CalledProcessError as error:
                console.print(Text(error.stderr or "Could not start the watchdog.", style=BAD_C))
            else:
                console.print("[bold green]✔ Watchdog service enabled and started.[/]")
            pause()
        elif ch == "2":
            result = run_cmd(["systemctl", "disable", "--now", "kerov-watchdog"])
            if result.returncode:
                console.print(Text(result.stderr or "Could not stop the watchdog.", style=BAD_C))
            else:
                console.print("[yellow]✔ Watchdog stopped.[/]")
            pause()
        elif ch == "3":
            interval = IntPrompt.ask("Check interval in seconds (10–3600)", default=cfg.get("interval", 30))
            if not 10 <= interval <= 3600:
                console.print(Text("Enter an interval from 10 to 3600 seconds.", style=BAD_C))
            else:
                if not Confirm.ask(f"Change interval from {cfg.get('interval',30)} to {interval} seconds?",default=False):
                    continue
                cfg["interval"] = interval
                _save_watchdog_cfg(cfg)
                console.print("[green]✔ Interval updated.[/]")
            pause()
        elif ch == "4":
            token = Prompt.ask("Telegram Bot Token (from @BotFather)", default="", password=True).strip()
            if token:
                cfg["tg_token"] = token
            cfg["tg_chat_id"] = Prompt.ask("Telegram Chat ID", default=cfg.get("tg_chat_id", "")).strip()
            if not Confirm.ask("Save Telegram destination and credentials?",default=False):
                continue
            _save_watchdog_cfg(cfg)
            console.print("[green]✔ Telegram settings saved.[/]")
            pause()
        elif ch == "5":
            ok_tg = send_telegram_alert(f"✅ <b>Kerov Tunnel {KEROV_VERSION}</b> test alert from <code>{get_public_ip()}</code>!")
            console.print("[green]✔ Test message sent![/]" if ok_tg else "[red]✗ Failed to send (check token/chat_id or network).[/]")
            pause()


# ==============================================================================
#  NETWORK TOOLKIT (SMART MTU FINDER, BACKUP/RESTORE, FIREWALL/KERNEL)
# ==============================================================================

def _smart_mtu_finder():
    render_header()
    target = Prompt.ask("Target Server IP (e.g. Foreign IP)").strip()
    if not target:
        return
    try:
        address = ipaddress.ip_address(target)
    except ValueError:
        console.print(Text("Enter a valid IPv4 or IPv6 address.", style=BAD_C))
        pause()
        return
    overhead = 28 if address.version == 4 else 48
    ping = ["ping", f"-{address.version}", "-c", "1", "-W", "2", "-M", "do"]
    if run_cmd([*ping, "-s", "56", str(address)]).returncode:
        console.print(Text("No ICMP reply. Path MTU could not be measured.", style=WARN_C))
        pause()
        return
    console.print(Text(f"Finding path MTU to {address} with ICMP probes."))
    lo, hi, best = 57, 1500 - overhead, 56
    while lo <= hi:
        mid = (lo + hi) // 2
        res = run_cmd([*ping, "-s", str(mid), str(address)])
        if res.returncode == 0:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1
    path_mtu = best + overhead
    console.print(_cli_panel(
        f"[bold green]✔ Discovered Path MTU to {target}:[/] [bold white]{path_mtu} bytes[/] (max ICMP payload: {best})\n\n"
        f"  • [cyan]GRE / GRETAP over IPsec:[/] [bold white]{max(1200, path_mtu - 100)}[/]\n"
        f"  • [cyan]WireGuard / Kerov-UDP:[/]   [bold white]{max(1200, path_mtu - 140)}[/]\n"
        f"  • [cyan]paqet-plus / Quantum:[/]    [bold white]{max(1200, path_mtu - 150)}[/]\n"
        f"  • [cyan]Backhaul / BrokenNode:[/]   [bold white]{max(1200, path_mtu - 80)}[/]",
        title="[bold green]📏 SMART MTU RECOMMENDATIONS[/]", border_style="green", box=box.ROUNDED
    ))
    pause()


def backup_engine_configs(archive, tunnels):
    for tunnel in tunnels:
        if tunnel["engine"] == "kerov-udp":
            config = Path(tunnel["config"])
            if config.is_file() and re.fullmatch(r"kwg[A-Za-z0-9_-]{1,12}\.conf", config.name):
                archive.add(config, arcname=f"etc/wireguard/{config.name}")
        if tunnel["engine"] == "gretap-ipsec":
            for suffix in ("conf", "secrets"):
                config = Path("/etc/ipsec.d/kerov") / f'{tunnel["name"]}.{suffix}'
                if config.is_file():
                    archive.add(config, arcname=f"etc/ipsec.d/kerov/{config.name}")


def _direct_service_state(unit):
    active = run_cmd(["systemctl", "is-active", unit], timeout=15)
    enabled = run_cmd(["systemctl", "is-enabled", unit], timeout=15)
    active_state, enabled_state = active.stdout.strip(), enabled.stdout.strip()
    if active_state not in ("active", "inactive", "failed") or enabled_state not in ("enabled", "enabled-runtime", "disabled"):
        raise ValueError(f"Could not determine stable Direct-MultiTunnel state for {unit}. Try again after the service settles.")
    return {"active": active_state == "active",
            "enabled": enabled_state in ("enabled", "enabled-runtime")}


_RESOURCE_BUDGET_FILE = "90-kerov-doctor-resources.conf"
_RESOURCE_BUDGET_PATH = re.compile(
    r"etc/systemd/system/((?:kerov-(?:bn|bh|dc|pq|l2|ct|udp|icmp|rakhsh|overal|tailscale|leech|qs)-[A-Za-z0-9_-]{1,32}"
    r"|kerovdirect-(?:psiphon|tor|opera)-[a-z]{2})\.service)\.d/90-kerov-doctor-resources\.conf")


def _validate_backup_resource_budget(data):
    """Only restore the exact Doctor-generated limits, never arbitrary systemd directives."""
    match = re.fullmatch(
        rb"# Kerov Doctor resource budget \(managed\)\n\[Service\]\nCPUAccounting=yes\nMemoryAccounting=yes\n"
        rb"(?:CPUQuota=([1-9][0-9]{0,9})%\n)?(?:MemoryMax=([1-9][0-9]{0,9})M\n)?", data)
    if (not match or not any(match.groups())
            or match[1] is not None and int(match[1]) > 1_000_000
            or match[2] is not None and not 64 <= int(match[2]) <= 1_000_000_000):
        raise ValueError("Invalid Kerov Doctor resource budget in backup.")


def backup_resource_budget(archive, unit):
    folder = unit.with_name(unit.name + ".d")
    budget = folder / _RESOURCE_BUDGET_FILE
    if budget.exists() or budget.is_symlink():
        if folder.is_symlink() or budget.is_symlink() or not budget.is_file():
            raise ValueError("Unsafe Kerov Doctor resource budget path.")
        name = f"etc/systemd/system/{unit.name}.d/{_RESOURCE_BUDGET_FILE}"
        if not _RESOURCE_BUDGET_PATH.fullmatch(name):
            raise ValueError("Unexpected Kerov Doctor resource budget service.")
        _validate_backup_resource_budget(budget.read_bytes())
        archive.add(budget, arcname=name)


def backup_direct_configs(archive):
    """Include Direct's independent configuration and systemd state (not large runtime binaries)."""
    import io
    import kerov_direct as direct
    profiles_path = direct.ROOT / "profiles.json"
    if not profiles_path.exists():
        return
    if direct.ROOT.is_symlink() or profiles_path.is_symlink() or not profiles_path.is_file():
        raise ValueError("Invalid Direct-MultiTunnel profile path.")
    with direct.locked():
        direct.read_profiles()
        archive.add(profiles_path, arcname="etc/kerov-direct/profiles.json")
        states = {}
        for entry in direct.runtime_entries():
            key = entry["key"]
            record, config, unit = direct.paths(key)
            if any(not p.is_file() or p.is_symlink() for p in (record, config, unit)) or not direct.owned(unit):
                raise ValueError(f"Incomplete Direct-MultiTunnel location {key}. Repair it before backing up.")
            archive.add(record, arcname=f"etc/kerov-direct/{key}.json")
            archive.add(config, arcname=f"etc/kerov-direct/{key}.conf")
            archive.add(unit, arcname=f"etc/systemd/system/{unit.name}")
            backup_resource_budget(archive, unit)
            states[key] = _direct_service_state(unit.name)
        payload = json.dumps(states, sort_keys=True).encode()
        info = tarfile.TarInfo("kerov-backup/direct-state.json")
        info.size = len(payload)
        info.mode = 0o600
        archive.addfile(info, io.BytesIO(payload))


@contextmanager
def backup_output(path, *, passphrase=None):
    """Only publish complete private archives, without overwriting an existing backup."""
    from kerov_backup import seal
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".kerov-save-", delete=False) as handle:
        pending = Path(handle.name)
        try:
            if passphrase is None:
                with tarfile.open(fileobj=handle, mode="w:gz", dereference=False) as archive:
                    yield archive
                handle.flush()
                # Re-read all payloads before publishing an archive.
                with tarfile.open(pending, "r:gz") as archive:
                    _backup_plan(archive, Path("/"), False)
            else:
                # The plaintext lives in a private anonymous temporary file, not a named export.
                with tempfile.TemporaryFile(dir=path.parent) as plaintext:
                    with tarfile.open(fileobj=plaintext, mode="w:gz", dereference=False) as archive:
                        yield archive
                    plaintext.seek(0)
                    with tarfile.open(fileobj=plaintext, mode="r:gz") as archive:
                        _backup_plan(archive, Path("/"), False)
                    plaintext.seek(0)
                    seal(plaintext, handle, passphrase)
            handle.flush()
            os.fsync(handle.fileno())
            os.link(pending, path)
        finally:
            pending.unlink(missing_ok=True)


def _backup_plan(archive, root, panel):
    import kerov_direct as direct
    files, seen = [], set()
    states = None
    budget_units = set()
    direct_keys = {direct.key_for(engine, country) for engine, countries in direct.LOCATIONS.items() for country in countries}
    direct_files = {"etc/kerov-direct/profiles.json"}
    for key in direct_keys:
        direct_files.update((f"etc/kerov-direct/{key}.json", f"etc/kerov-direct/{key}.conf",
                             f"etc/systemd/system/kerovdirect-{key}.service"))
    total = 0
    for member in archive:
        total += member.size
        if len(seen) >= 20000 or member.size < 0 or member.size > 32*1024**2 or total > 128*1024**2:
            raise ValueError("Backup exceeds the supported file or size limit.")
        relative = Path(member.name)
        valid = (
            member.isdir() and member.name in ("etc/kerov", "etc/kerov-direct")
            or member.name in direct_files
            or _RESOURCE_BUDGET_PATH.fullmatch(member.name)
            or member.name == "kerov-backup/direct-state.json"
            or re.fullmatch(
                r"etc/(?:kerov/[A-Za-z0-9_./-]+|systemd/system/kerov-[A-Za-z0-9_@.-]+\.service"
                r"|wireguard/kwg[A-Za-z0-9_-]{1,12}\.conf|ipsec\.d/kerov/[A-Za-z0-9_-]+\.(?:conf|secrets))",
                member.name)
        )
        if relative in seen or relative.as_posix() != member.name:
            raise ValueError("Repeated or ambiguous archive path.")
        seen.add(relative)
        if relative.is_absolute() or ".." in relative.parts or not valid:
            raise ValueError("Unexpected path in the backup.")
        if (relative.is_relative_to("etc/kerov/core-recovery") or any(relative.is_relative_to("etc/kerov/web/"+folder)
                for folder in ("password-recovery","backups","backup-key","access.json",
                               "audit.jsonl","audit.jsonl.1","otp-replay.json",".audit.lock",".access.lock"))
                or panel and (relative.is_relative_to("etc/kerov/web") or relative.name == "kerov-web.service")):
            raise ValueError("Unexpected web credentials or service in the backup.")
        destination = root / relative
        if destination.resolve() != destination or not (member.isdir() or member.isfile()):
            raise ValueError("Unexpected file type in the backup.")
        if member.isdir():
            if (not (relative.is_relative_to("etc/kerov") or relative == Path("etc/kerov-direct"))
                    or destination.exists() and not destination.is_dir()):
                raise ValueError("Invalid backup directory.")
            continue
        if destination.exists() and not destination.is_file():
            raise ValueError("Expected a regular file at the restore destination.")
        with archive.extractfile(member) as source:
            data = source.read()
        if len(data) != member.size:
            raise ValueError("Incomplete backup member.")
        budget = _RESOURCE_BUDGET_PATH.fullmatch(member.name)
        if budget:
            _validate_backup_resource_budget(data)
            budget_units.add(root / "etc/systemd/system" / budget[1])
            if budget[1] == "kerov-web.service":
                raise ValueError("Unexpected panel resource budget.")
        if member.name == "kerov-backup/direct-state.json":
            states = json.loads(data)
            if not isinstance(states, dict) or set(states) - direct_keys or any(
                    not isinstance(state, dict) or set(state) != {"active", "enabled"}
                    or any(type(v) is not bool for v in state.values()) for state in states.values()):
                raise ValueError("Invalid Direct-MultiTunnel service state.")
            continue
        if relative.parent == Path("etc/kerov/meta") and relative.suffix == ".json":
            meta = json.loads(data)
            if not isinstance(meta, dict) or meta.get("name",relative.stem) != relative.stem:
                raise ValueError("Mismatched tunnel metadata.")
            if "service" in meta and not re.fullmatch(r"(?:kerov-|ctunnel(?:-engine)?@)[A-Za-z0-9_@.-]+",str(meta["service"])):
                raise ValueError("Unexpected tunnel service.")
        # Direct uses DynamicUser and reads world-readable (non-secret) profiles / configs.
        mode = 0o644 if destination.suffix == ".service" or member.name in direct_files or budget else 0o700 if member.mode & 0o100 else 0o600
        files.append((destination,data,mode))
    if not files:
        raise ValueError("No configuration files in backup.")
    names = {dest for dest,_,_ in files}
    if budget_units - names:
        raise ValueError("Resource budget does not have a matching archived service.")
    if any(ancestor in names for dest in names for ancestor in dest.parents):
        raise ValueError("Conflicting file and directory names.")
    direct_data = {dest.relative_to(root).as_posix(): data for dest,data,_ in files
                   if dest.relative_to(root).as_posix() in direct_files}
    profiles = []
    if direct_data or states is not None:
        if states is None or "etc/kerov-direct/profiles.json" not in direct_data:
            raise ValueError("Incomplete Direct-MultiTunnel backup metadata.")
        profiles = json.loads(direct_data["etc/kerov-direct/profiles.json"])
        if (not isinstance(profiles, list) or any(not isinstance(mode,str) or mode not in direct.MODES for mode in profiles)
                or len(profiles) != len(set(profiles))):
            raise ValueError("Invalid Direct-MultiTunnel profiles.")
        allowed_engines = {engine for mode in profiles for engine in direct.MODES[mode]}
        expected = {"etc/kerov-direct/profiles.json"}
        for key in states:
            engine, country = key.split("-", 1)
            if engine not in allowed_engines:
                raise ValueError("Direct-MultiTunnel location has no enabled profile.")
            rec, conf, unit = (f"etc/kerov-direct/{key}.json", f"etc/kerov-direct/{key}.conf",
                               f"etc/systemd/system/kerovdirect-{key}.service")
            expected.update((rec,conf,unit))
            if any(name not in direct_data for name in (rec,conf,unit)):
                raise ValueError("Incomplete Direct-MultiTunnel location.")
            entry = json.loads(direct_data[rec])
            if not isinstance(entry, dict) or entry != direct.specs(engine,country.upper(),entry.get("http") is not None):
                raise ValueError("Invalid Direct-MultiTunnel location metadata.")
            if direct.MARKER + f"{engine} {country.upper()}" not in direct_data[unit].decode("utf-8").split("[Service]",1)[0]:
                raise ValueError("Mismatched Direct-MultiTunnel service ownership.")
        if expected != set(direct_data):
            raise ValueError("Unexpected Direct-MultiTunnel files.")
    return files, states or {}, profiles


def restore_backup_files(archive, *, root=Path("/"), panel=False, reload_units=False, review=None, inspect_only=False):
    from kerov_balance import write_atomic
    files, direct_states, profiles = _backup_plan(archive, root, panel)
    # Read through the gzip trailer before replacing anything.
    while archive.fileobj.read(65536):
        if archive.fileobj.tell() > 192*1024**2:
            raise ValueError("Unexpected data after archive.")
    if review or inspect_only:
        summary=dict(files=len(files),replaced=sum(dest.exists() for dest,_,_ in files),
                     bytes=sum(len(data) for _,data,_ in files),units=sum(dest.suffix==".service" for dest,_,_ in files),
                     budgets=sum(dest.name == _RESOURCE_BUDGET_FILE for dest,_,_ in files))
        if inspect_only:
            return summary
        if not review(summary):
            return None
    direct_before = {}
    if reload_units and (direct_states or profiles):
        import kerov_direct as direct
        for key in direct_states:
            unit = f"kerovdirect-{key}.service"
            unit_path = root / "etc/systemd/system" / unit
            if unit_path.exists() and not direct.owned(unit_path):
                raise ValueError("A Direct-MultiTunnel service belongs to another application.")
            direct_before[unit] = _direct_service_state(unit) if unit_path.exists() else None
        # A fresh host already has the full Kerov installation; prepare assets only from that local bundle.
        direct.prepare_backup_restore_engines(profiles)
    undo, created, direct_changed = [], [], []
    with tempfile.TemporaryDirectory(prefix="kerov-rollback-") as temp:
        try:
            for index,(destination,data,mode) in enumerate(files):
                missing = []
                for parent in destination.parents:
                    if parent.exists():
                        break
                    missing.append(parent)
                for parent in reversed(missing):
                    public_directory = (parent == root / "etc/kerov-direct"
                                        or parent.parent == root / "etc/systemd/system" and parent.name.endswith(".service.d"))
                    parent.mkdir(mode=0o755 if public_directory else 0o700)
                    created.append(parent)
                original = None
                if destination.exists():
                    original = Path(temp)/str(index)
                    shutil.copy2(destination,original)
                write_atomic(destination,data,mode)
                undo.append((destination,original))
            if reload_units:
                run_cmd(["systemctl","daemon-reload"],check=True)
                for key,state in direct_states.items():
                    unit = f"kerovdirect-{key}.service"
                    direct_changed.append(unit)
                    run_cmd(["systemctl", "enable" if state["enabled"] else "disable", unit], check=True, timeout=30)
                    run_cmd(["systemctl", "restart" if state["active"] else "stop", unit], check=True, timeout=60)
        except BaseException as error:
            failures = []
            for unit in direct_changed:
                if direct_before[unit] is None:
                    try:
                        run_cmd(["systemctl","disable","--now",unit], check=True, timeout=60)
                    except (OSError, RuntimeError, subprocess.SubprocessError):
                        failures.append(unit)
            for destination,original in reversed(undo):
                try:
                    if original is None:
                        destination.unlink(missing_ok=True)
                    else:
                        write_atomic(destination,original.read_bytes(),original.stat().st_mode & 0o777)
                except OSError:
                    failures.append(str(destination))
            for directory in reversed(created):
                try:
                    directory.rmdir()
                except OSError:
                    pass
            if reload_units:
                run_cmd(["systemctl","daemon-reload"])
                for unit in direct_changed:
                    previous = direct_before[unit]
                    if previous is None:
                        continue
                    try:
                        run_cmd(["systemctl", "enable" if previous["enabled"] else "disable", unit],check=True,timeout=30)
                        run_cmd(["systemctl", "restart" if previous["active"] else "stop", unit],check=True,timeout=60)
                    except (OSError, RuntimeError, subprocess.SubprocessError):
                        failures.append(unit)
            if failures:
                raise OSError("Rollback incomplete: "+", ".join(failures)) from error
            raise
    return {dest.stem for dest,_,_ in files if dest.parent == root/"etc/kerov/meta" and dest.suffix == ".json"}


def restart_restored(service):
    run_cmd(["systemctl", "enable", service], check=True)
    run_cmd(["systemctl", "restart", service], check=True)


def restore_message(summary):
    text = ("Restore {files} files ({bytes} bytes), replacing {replaced} existing files "
            "and applying {units} service units?").format(**summary)
    if summary.get("budgets"):
        text += " Review the restored CPU/RAM limits against this host's resources."
    return text


def backup_portable_contents(archive):
    """Portable tunnel configuration; panel credentials and host TLS identity never migrate."""
    if KEROV_ETC.exists():
        def include(member):
            path = Path(member.name)
            if (path.is_relative_to("etc/kerov/core-recovery") or path.is_relative_to("etc/kerov/web")
                    or path.name.endswith(".lock") or not (member.isfile() or member.isdir())):
                return None
            return member
        archive.add(KEROV_ETC, arcname="etc/kerov", filter=include)
    for svc in SYSTEMD_DIR.glob("kerov-*.service"):
        if svc.name != "kerov-web.service" and svc.is_file() and not svc.is_symlink():
            archive.add(svc, arcname=f"etc/systemd/system/{svc.name}")
            backup_resource_budget(archive, svc)
    backup_engine_configs(archive, list_tunnels())
    backup_direct_configs(archive)


def _backup_restore_menu():
    render_header()
    _print_cli_options("BACKUP & RESTORE", (
        ("1", "Create Encrypted Full Backup", "Save all tunnel configurations and units with a passphrase"),
        ("2", "Restore Backup", "Review files before restoring and restarting services"),
        ("3", "Verify Backup", "Check paths, metadata and archive integrity without writing"),
        ("0", "Back", ""),
    ))
    c = Prompt.ask("Select", choices=["0", "1", "2","3"], default="1")
    if c == "1":
        ts = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        from kerov_backup import SUFFIX
        out = Path(f"/root/kerov-backup-{ts}{SUFFIX}")
        try:
            password = Prompt.ask("Backup passphrase (12–256 characters)", password=True)
            if len(password) < 12 or len(password) > 256:
                raise ValueError("Use a backup passphrase of 12–256 characters.")
            if password != Prompt.ask("Repeat backup passphrase", password=True):
                raise ValueError("Backup passphrases do not match.")
            with backup_output(out, passphrase=password) as tf:
                backup_portable_contents(tf)
        except (OSError,ValueError,tarfile.TarError) as error:
            console.print(Text(f"Backup failed: {error}",style=BAD_C))
            pause()
            return
        console.print(Text("SHA256 "+file_fingerprint(out),style=MUTED))
        console.print(f"[bold green]✔ Backup saved:[/] [white]{out}[/] ({out.stat().st_size // 1024} KB)")
        console.print(Text("Keep the passphrase separately. Web panel login and TLS identity stay on the original host; configure the panel again after migration.",style=MUTED))
        pause()
    elif c in ("2","3"):
        from kerov_backup import SUFFIX, encrypted, open_archive
        candidates = [*Path("/root").glob("kerov-backup-*.tar.gz"), *Path("/root").glob(f"kerov-backup-*{SUFFIX}")]
        for file in sorted(candidates, reverse=True)[:5]:
            console.print(Text(str(file),style=MUTED))
        console.print(Text("Only restore trusted Kerov backups. These include executable services.",style=BAD_C))
        path_str = Prompt.ask("Path to encrypted or legacy backup file").strip()
        p = Path(path_str)
        if not p.is_file() or p.is_symlink():
            console.print("[red]✗ Select a regular backup file.[/]")
            pause()
            return
        try:
            password = Prompt.ask("Backup passphrase", password=True) if encrypted(p) else None
            with open_archive(p, passphrase=password) as tf:
                restored_names = restore_backup_files(tf, reload_units=True,inspect_only=c=="3",
                        review=lambda summary:Confirm.ask("Trust this archive's source? " + restore_message(summary),default=False))
                if c=="3":
                    console.print(Text("Archive verified · "+str(restored_names)))
                    console.print(Text("SHA256 "+file_fingerprint(p)))
                    pause()
                    return
                if restored_names is None:
                    return
        except (OSError, EOFError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
            console.print(Text(f"Restore failed: {error}", style=BAD_C))
            pause()
            return
        failed = []
        for t in list_tunnels():
            if t["name"] not in restored_names:
                continue
            try:
                if t["engine"] == "ctunnel" and t.get("native_name"):
                    cfg = json.loads(Path(t["config"]).read_text(encoding="utf-8"))
                    deploy_ctunnel(cfg, t["role"], t.get("sync_link", ""), update=True)
                else:
                    restart_restored(t["service"])
            except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as error:
                failed.append(t["name"])
                console.print(Text(f"{t['name']}: {error}", style=BAD_C))
        console.print("[yellow]Backup restored with service errors.[/]" if failed else "[green]Backup restored and services started.[/]")
        pause()


def _firewall_kernel_opt():
    render_header()
    console.print("[cyan]Applying Kernel BBR + TCP Fast Open + Socket Buffer optimizations...[/]")
    run_cmd("modprobe tcp_bbr 2>/dev/null || true")
    Path("/etc/sysctl.d/99-kerov.conf").write_text("""net.ipv4.ip_forward = 1
net.core.default_qdisc = fq
net.ipv4.tcp_congestion_control = bbr
net.ipv4.tcp_fastopen = 3
net.core.rmem_max = 67108864
net.core.wmem_max = 67108864
net.core.rmem_default = 33554432
net.core.wmem_default = 33554432
net.ipv4.tcp_rmem = 4096 87380 33554432
net.ipv4.tcp_wmem = 4096 65536 33554432
net.core.netdev_max_backlog = 16384
net.ipv4.tcp_mtu_probing = 1
""", encoding="utf-8")
    errors = []
    applied = run_cmd(["sysctl", "-p", "/etc/sysctl.d/99-kerov.conf"])
    if applied.returncode:
        errors.append(applied.stderr.strip() or "Some kernel settings were rejected.")
    if shutil.which("ufw"):
        for t in list_tunnels():
            ep = t.get("endpoint", "")
            if ":" in ep:
                port = ep.rsplit(":", 1)[1].split()[0]
                if port.isdigit():
                    for protocol in ("tcp", "udp"):
                        rule = run_cmd(["ufw", "allow", f"{port}/{protocol}"])
                        if rule.returncode:
                            errors.append(rule.stderr.strip() or f"Could not allow {port}/{protocol}.")
    if errors:
        for error in dict.fromkeys(errors):
            console.print(Text(f"Tuning warning: {error}", style=WARN_C))
    else:
        console.print("[bold green]✔ Kernel settings applied.[/]")
    pause()


def network_toolkit_menu():
    while True:
        render_header()
        _print_cli_options("NETWORK TOOLKIT", (
            ("1", "Smart MTU Finder", "Measure path MTU"),
            ("2", "Backup / Restore Tunnels", "Export or import configs and services"),
            ("3", "Kernel & Firewall Optimizer", "Apply BBR and TCP Fast Open, open tunnel ports"),
            ("4", "Tailscale", "Install, connect and manage Tailnet forwards"),
            ("5", "Direct-MultiTunnel", "Manage multi-location proxies on this server"),
            ("6", "Kerov Doctor", "Local health diagnosis and opt-in resource limits"),
            ("0", "Back to Main Menu", ""),
        ))
        ch = Prompt.ask("Select", choices=["0", "1", "2", "3", "4", "5", "6"], default="0")
        if ch == "0":
            return
        elif ch == "1":
            _smart_mtu_finder()
        elif ch == "2":
            _backup_restore_menu()
        elif ch == "3":
            _firewall_kernel_opt()
        elif ch == "4":
            from kerov_tailscale import cli_menu
            cli_menu()
        elif ch == "5":
            from kerov_direct import cli_menu
            cli_menu()
        elif ch == "6":
            from kerov_doctor import cli_menu
            cli_menu()

RELEASE_CORES = {'backhaul': {'6931b4cefad948af639ad97984356ce04d4e61c4d2efdd9877eea455ef6514b1': ''},
 'brokennode': {'183c8f379d8812de971c22119f225e4aa637329851eec9511e8ea99f7e824aa9': ''},
 'ctunnel': {'2235d6486d6b69067d8ccc6252159ef9fc380d25ca9554c8563586098d031314': '2.1.0',
             '71e4d6d790600c2ab13233db4f4128896f4e67b5b97929922524d39c72fe4190': '2.1.0',
             'dfe1ecf9e190ce94dee31b056e4f24f59bc4bb25c7fb1bac7cd623f78a5b4f95': '2.1.0'},
 'ctunnel-engine': {'9d3e7c2268a85906685f871a69530ac83dc8748b96a4fd5d1ba5f76986e8a31d': '2.1.0',
                    'b8d0fef6fcde562d05ded46eb311281bc06fc011f8037581d2d00603046af537': '2.1.0',
                    'c1ea4ab56b52791c6cbe50e32e6f545e54b96bdcf8670f162e5f7a39ce17d047': '2.1.0'},
 'dagger': {'63100d0c2e168f447c1478b08544dfb145c0c2a6bc84318ed2862c7e4131b25e': '4.3.1'},
 'icmp': {'4cb34a6d0faf9292d1dc21b01fbeb1e1b176d2d4c728422934b7a1944d772c77': '1.1.0'},
 'paqet': {'67b913ef1d29deef7e65c6e0cf3f71fc706872effe62f2e2f21c66aae04d0d9f': '1.0.0-alpha.41',
           'b6e15a616ae1ef2df2e74272d626ac7ae5255d587db630db49c114edcd06f622': '1.0.0-alpha.41'},
 'overal': {'53c2731f6b36e5c538229ccf476391b89b80e522a84c59ca98c85f90de055564': '0.63.0', '6c7d2572ec6725f37d527493cd8b42b927ad5cf89d395be71580dd49a92a89c5': '0.63.0'},
 'overal-client': {'a4f2eb458864b74f63e95a395a5dcb150c799524bc652a0edcdf48f411549d9d': '0.63.0', 'e7d2ddf1d6075b513a1a3a0053244cda134b983117d5ee5725be6599fdd8271f': '0.63.0'},
 'rakhsh': {'87b8ae0b27222d950fd2b9f38abf62d53b7d2d539a3d58fbc856e9ca8e5308e0': '0.2.0'},
 'udp2raw': {'903b0ee4516ce19935454ab5371c99aa3efbbae7a59d8252afac8f3ee35fe9c6': ''}}

def file_fingerprint(path):
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):
            digest.update(block)
    return digest.hexdigest()


def core_inventory():
    """Identify release artifacts without launching third-party executables."""
    rows={}
    for name in [*BINS,"tailscale"]:
        path=Path(core_executable(name) if name in BINS else shutil.which(name) or "/usr/bin/tailscale")
        item=rows[name]=dict(installed=False,version="",sha256="",match=None,path=str(path))
        try:
            if not path.is_file():
                continue
            stat=path.stat()
            if stat.st_size>256*1024*1024:
                item["error"]="File exceeds inspection limit"
                continue
            digest=file_fingerprint(path)
            known=RELEASE_CORES.get(name,{})
            item.update(installed=os.access(path,os.X_OK),version=known.get(digest,""),sha256=digest,
                        size=stat.st_size,modified=int(stat.st_mtime),match=digest in known if known else None)
            if name=="ctunnel":
                item["installed"]=_ctunnel_ready()
        except OSError as error:
            item["error"]=type(error).__name__
    return rows


def repair_core(name,source,confirm):
    """Install one pinned, architecture-matched artifact without executing it."""
    from kerov_balance import write_atomic
    arch={"x86_64":62,"amd64":62}.get(platform.machine().lower())
    if name not in RELEASE_CORES or arch is None:
        raise ValueError("No pinned build for this platform.")
    if not source.is_file() or source.is_symlink() or source.stat().st_size>256*1024*1024:
        raise ValueError("Select the original binary from a release.")
    data=source.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if digest not in RELEASE_CORES[name] or not data.startswith(b"\x7fELF") or int.from_bytes(data[18:20],"little")!=arch:
        raise ValueError("Unexpected build or CPU architecture. Nothing changed.")
    target=Path(BINS[name])
    if target.is_symlink() or target.resolve()!=target or not target.parent.is_dir():
        raise ValueError("Use the installer for missing directories or linked installations.")
    if target.exists() and (not target.is_file() or target.stat().st_size>256*1024*1024):
        raise ValueError("Unexpected target file.")
    previous=target.read_bytes() if target.exists() else None
    oldmode=target.stat().st_mode & 0o777 if previous is not None else 0
    old=hashlib.sha256(previous).hexdigest() if previous is not None else "missing"
    if previous==data and os.access(target,os.X_OK):
        return "Already matches the release."
    if not confirm(f"{name} · {target} · {old[:12]} → {digest[:12]} · replace file without restarting services?"):
        return "Cancelled."
    if previous is not None:
        directory=KEROV_ETC/"core-recovery"
        if directory.is_symlink():
            raise ValueError("Invalid recovery directory.")
        directory.mkdir(mode=0o700,exist_ok=True)
        write_atomic(directory/(name+".previous"),previous,0o600)
    write_atomic(target,data,0o755)
    if file_fingerprint(target)!=digest:
        if previous is not None:
            write_atomic(target,previous,oldmode)
        else:
            target.unlink(missing_ok=True)
        raise ValueError("Post-install verification failed. Replacement reversed.")
    return "Verified. Restart affected services during a maintenance window."


def server_core_status():
    render_header()
    console.print(_cli_rule(_section_title("CORE STATUS"), style=DIVIDER, align="left"))
    tbl = _cli_table(box=box.SIMPLE_HEAD, border_style=DIVIDER, header_style=f"bold {CREAM}", expand=True)
    tbl.add_column("Core Engine", style="bold white")
    tbl.add_column("Direction", style=MUTED)
    tbl.add_column("Binary Path", style=MUTED, overflow="fold")
    tbl.add_column("Status", style="bold")

    rows = [
        ("BrokenNode (12 Transports + Spoof)", "Reverse (Iran=Srv)", core_executable("brokennode")),
        ("DaggerConnect (13 Transports)", "Reverse (Iran=Srv)", BINS["dagger"]),
        ("Backhaul Premium (10 Transports)", "Reverse (Iran=Srv)", core_executable("backhaul")),
        ("paqet-plus (Raw TCP + KCP)", "Direct (Iran=Cli)", BINS["paqet"]),
        ("StrongSwan + GRETAP (L2)", "Direct (Iran=Cli)", BINS["ipsec"]),
        ("Kerov-UDP (udp2raw + WG)", "Direct (Iran=Cli)", BINS["udp2raw"]),
    ]
    rows.extend([
        ("ICMP Tunnel", "Direct (Iran=Cli)", BINS["icmp"]),
        ("C-Tunnel", "Direct / Reverse", BINS["ctunnel"]),
        ("Tailscale", "Tailnet TCP / UDP", shutil.which("tailscale") or "/usr/bin/tailscale"),
        ("Rakhsh", "Direct / Reverse", BINS["rakhsh"]),
        ("Overal-Tun", "Reverse · FRP 0.63.0", BINS["overal"]),
    ])
    for label, d, path in rows:
        ok_bin = _ctunnel_ready() if path == BINS["ctunnel"] else Path(path).is_file() and os.access(path, os.X_OK)
        status = "[bold green]✔ INSTALLED[/]" if ok_bin else "[bold red]✗ MISSING[/]"
        if path == BINS["overal"] and not os.access(BINS["overal-client"], os.X_OK):
            status = "[bold red]✗ CLIENT CORE MISSING[/]"
        if path == BINS["icmp"] and not ok_bin:
            status = "[yellow]CORE FILE REQUIRED[/]"
        if path == BINS["udp2raw"] and ok_bin and not os.access(BINS["wg"], os.X_OK):
            status = "[yellow]WIREGUARD TOOLS REQUIRED[/]"
        tbl.add_row(label, d, path, status)
    if not _compact():
        console.print(tbl)
    for name,item in core_inventory().items():
        identity="bundle match" if item["match"] else "unrecognized build" if item["sha256"] else "missing"
        console.print(Text(f"{name} {item['version']} · {identity} · {item['sha256'][:12]}",style=ACCENT if item["installed"] else WARN_C))
        if _compact():
            console.print(Text(item["path"],style=MUTED))
    if not os.access(BINS["icmp"], os.X_OK):
        console.print(Text("ICMP install: rerun sudo bash kerov-install.sh --cli-only. Offline: add --icmp-core /path/to/ICMPTunnel-linux-amd64.", style=MUTED))
    if sys.stdin.isatty() and Confirm.ask("Repair one core using its original release file?",default=False):
        core=Prompt.ask("Core",choices=sorted(RELEASE_CORES))
        source=Path(Prompt.ask("Full path to the extracted binary").strip())
        console.print(Text(repair_core(core,source,lambda question:Confirm.ask(question,default=False))))
    pause()


def _cleanup_tunnel(t: dict):
    if not SAFE_NAME_RE.fullmatch(t.get("name","")):
        raise RuntimeError("Invalid tunnel metadata. Keep files for manual recovery.")
    if t.get("engine") in ("gretap-ipsec","kerov-udp") and not is_balance_route(t):
        engine = t["engine"]
        if (META_DIR / (t["name"]+".json")).exists():
            deployed_device(t["name"],"kwg" if engine=="kerov-udp" else "kgt",engine)
    if t.get("engine") == "ctunnel" and t.get("native_name"):
        with (KEROV_ETC / ".ctunnel.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            _remove_ctunnel_native(t["native_name"])
            Path(t["config"]).unlink(missing_ok=True)
            (META_DIR / f"{t['name']}.json").unlink(missing_ok=True)
        return
    svc = t.get("service", f"kerov-{t.get('name', '')}")
    stopped = run_cmd(["systemctl", "disable", "--now", svc])
    if stopped.returncode and not (SYSTEMD_DIR/f"{svc}.service").exists():
        state = run_cmd(["systemctl","show","-p","LoadState","--value",svc])
        if state.stdout.strip()=="not-found":
            stopped = subprocess.CompletedProcess([],0,"","")
    if stopped.returncode and (not is_balance_route(t) or (SYSTEMD_DIR / f"{svc}.service").exists() or (META_DIR / (t["name"]+".json")).exists()):
        raise RuntimeError(f"Could not disable {svc}: {stopped.stderr.strip()}")
    if is_balance_route(t) and stopped.returncode != 0 and not run_cmd(["systemctl", "is-active", "--quiet", svc]).returncode:
        raise RuntimeError(f"Could not stop balancing route {svc}.")
    (SYSTEMD_DIR / f"{svc}.service").unlink(missing_ok=True)
    name = t.get("name", "")
    eng = t.get("engine")
    if t.get("config"):
        Path(t["config"]).unlink(missing_ok=True)
        if eng == "rakhsh":
            from kerov_rakhsh import probe_file, runtime_path
            probe_file(t["config"]).unlink(missing_ok=True)
            runtime = runtime_path(name)
            for index in (0, 1):
                (runtime / f"{index}.sock").unlink(missing_ok=True)
            if runtime.is_dir():
                try:
                    runtime.rmdir()
                except OSError:
                    pass
    if eng == "overal":
        from kerov_overal_ops import store_path
        database = store_path(name)
        for file in (database, database.with_suffix(".display.json"), Path(str(database) + "-journal")):
            file.unlink(missing_ok=True)
    if eng in ("backhaul", "dagger") and SAFE_NAME_RE.fullmatch(name):
        for prefix in (("bh-",) if eng=="backhaul" else ("dc-", "dc-origin-")):
            for suffix in ("key","crt"):
                cert = TLS_DIR / f"{prefix}{name}.{suffix}"
                if not any(cert.as_posix() in file.read_text(errors="ignore")
                           for file in (KEROV_ETC / eng).glob("*") if file.is_file()):
                    cert.unlink(missing_ok=True)
    if eng == "paqet" and t.get("role") == "server" and not is_balance_route(t):
        try:
            port = int(str(t.get("endpoint", "")).rsplit(":", 1)[1])
        except (IndexError, ValueError):
            port = None
        if port:
            for tbl, rule in (("raw", ["PREROUTING", "-p", "tcp", "--dport", str(port), "-j", "NOTRACK"]),
                              ("raw", ["OUTPUT", "-p", "tcp", "--sport", str(port), "-j", "NOTRACK"]),
                              ("mangle", ["OUTPUT", "-p", "tcp", "--sport", str(port), "--tcp-flags", "RST", "RST", "-j", "DROP"])):
                while run_cmd(["iptables", "-t", tbl, "-D", *rule]).returncode == 0:
                    pass
            run_cmd("netfilter-persistent save 2>/dev/null || true")
    elif eng == "ctunnel" and is_balance_route(t):
        (CTUNNEL_STATE / "tunnels" / f"{name}.peerpin").unlink(missing_ok=True)
    elif eng == "gretap-ipsec" and not is_balance_route(t):
        Path(f"/etc/ipsec.d/kerov/{name}.conf").unlink(missing_ok=True)
        Path(f"/etc/ipsec.d/kerov/{name}.secrets").unlink(missing_ok=True)
        for s in ("up", "down"):
            (KEROV_ETC / "gretap" / f"{name}-{s}.sh").unlink(missing_ok=True)
        run_cmd("ipsec reload 2>/dev/null || true")
    elif eng == "kerov-udp":
        for s in ("run.sh", "stop.sh", "udp2raw.conf"):
            (KEROV_ETC / "udp" / f"{name}-{s}").unlink(missing_ok=True)
    (META_DIR / f"{name}.json").unlink(missing_ok=True)


def _web_panel_menu():
    from kerov_web import cli_menu
    cli_menu()


def retired_installations(unknown):
    """Recognize only retired units whose metadata, name and installation all agree."""
    legacy = []
    for name in sorted(unknown):
        path = META_DIR/(name+".json")
        if path.is_symlink() or not SAFE_NAME_RE.fullmatch(name):
            raise ValueError("Review unrecognized metadata before removing: "+name)
        data = json.loads(path.read_text())
        if not isinstance(data,dict) or data.get("name")!=name or data.get("engine") not in REMOVED_ENGINES:
            raise ValueError("Unrecognized tunnel metadata, retained: "+name)
        engine = data["engine"]
        service = f"kerov-{engine}-{name}"
        if str(data.get("service","")).removesuffix(".service") != service:
            raise ValueError("Unrecognized legacy service, retained: "+name)
        config = Path(data.get("config") or "/")
        if config.parent != KEROV_ETC/engine or config.stem!=name or config.resolve()!=config:
            raise ValueError("Unverified legacy config, retained: "+name)
        unit = SYSTEMD_DIR/(service+".service")
        if unit.exists() and (unit.is_symlink() or "Description=Kerov Tunnel - " not in unit.read_text()):
            raise ValueError("Unverified legacy unit, retained: "+service)
        legacy.append(dict(data,service=service))
    return legacy


def removal_plan(tunnels):
    """Refuse ambiguous ownership before stopping anything."""
    expected = {"kerov-watchdog","kerov-web","kerov-balance","kerov-balance-probe"}
    prefixes = {"brokennode":"bn","backhaul":"bh","dagger":"dc","paqet":"pq",
                "rakhsh":"rakhsh","overal":"overal","tailscale":"tailscale","kerov-udp":"udp","leech":"leech","qs":"qs",
                "gretap-ipsec":"l2","ctunnel":"ct","icmp":"icmp"}
    for tunnel in tunnels:
        name, engine, service = tunnel["name"], tunnel["engine"], tunnel["service"]
        if not SAFE_NAME_RE.fullmatch(name):
            raise ValueError("Review invalid tunnel name before uninstall.")
        if engine == "ctunnel" and tunnel.get("native_name"):
            if tunnel["native_name"] != _ctunnel_native_name(name,tunnel["role"]):
                raise ValueError("Review C-Tunnel ownership for "+name)
        elif engine in prefixes and service == f"kerov-{prefixes[engine]}-{name}":
            expected.add(service)
        elif engine == RETIRED_PRIVATE_IP_ENGINE and service.startswith("kerov-") and service.endswith("-"+name):
            expected.add(service)
        else:
            raise ValueError("Review service ownership for "+name)
        if tunnel.get("config"):
            config = Path(tunnel["config"])
            wg = engine=="kerov-udp" and re.fullmatch(r"/etc/wireguard/kwg[A-Za-z0-9_-]{1,12}\.conf",str(config))
            if config.resolve()!=config or not (wg or config.is_relative_to(KEROV_ETC)):
                raise ValueError("Unexpected config location for "+name)
    orphaned = []
    for unit in SYSTEMD_DIR.glob("kerov-*.service"):
        if unit.is_symlink() or not unit.is_file():
            raise ValueError("Check unit ownership: "+unit.name)
        if unit.stem in expected:
            continue
        if not re.fullmatch(r"kerov-(?:bn|bh|dc|pq|l2|ct|udp|icmp|rakhsh|overal|tailscale|leech|qs)-[A-Za-z0-9_-]+",unit.stem):
            raise ValueError("Unrecognized unit, retained: "+unit.name)
        if not any(line.startswith("Description=Kerov Tunnel - ") for line in unit.read_text().splitlines()):
            raise ValueError("Unverified unit, retained: "+unit.name)
        orphaned.append(unit)
    return orphaned


def cleanup_runtime(root=Path("/run")):
    for suffix in ("watchdog","balance","gre","frp"):
        directory = root/("kerov-"+suffix)
        if not directory.is_dir() or directory.is_symlink():
            continue
        if suffix in ("watchdog","balance"):
            (directory/"status.json").unlink(missing_ok=True)
            if suffix=="watchdog":
                (directory/"restart-budget.json").unlink(missing_ok=True)
        else:
            for lock in directory.glob("*.lock"):
                if lock.is_file() and not lock.is_symlink():
                    with lock.open("rb") as stream:
                        try:
                            fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
                        except BlockingIOError:
                            continue
                        lock.unlink()
        if not any(directory.iterdir()):
            directory.rmdir()
    for directory in root.glob("kerov-rakhsh-*"):
        if directory.is_dir() and not directory.is_symlink():
            for index in (0,1):
                path = directory/f"{index}.sock"
                if path.is_socket():
                    path.unlink()
            if not any(directory.iterdir()):
                directory.rmdir()


def uninstall_kerov():
    render_header()
    console.print(_cli_panel(
        "[bold red]WARNING:[/] This will stop & remove all Kerov Tunnel services, configs, and the CLI itself.",
        title="[bold red]UNINSTALL KEROV TUNNEL[/]", border_style="red", box=box.ROUNDED
    ))
    console.print(Text("Panel backups stored inside Kerov will also be removed. Download them first. CLI backups in /root are retained.",style=WARN_C))
    preview=list_tunnels(include_retired=True)
    console.print(Text(f"{len(preview)} tunnels · {len(list(SYSTEMD_DIR.glob('kerov-*.service')))} Kerov units · {len(list((KEROV_ETC/'web/backups').glob('*.tar.gz')))} internal backups"))
    for row in preview:
        console.print(Text(row.get("name","?")+" · "+row.get("status","unknown")))
    console.print(Text("Removal includes Direct-MultiTunnel, the system Tor and GeoIP packages, and Tor data."))
    if Prompt.ask("Type [bold red]uninstall[/] to confirm", default="") != "uninstall":
        console.print("[yellow]Cancelled.[/]")
        pause()
        return

    known = list_tunnels(include_retired=True)
    unknown = {p.stem for p in META_DIR.glob("*.json")} - {t["name"] for t in known}
    if unknown:
        legacy = retired_installations(unknown)
        console.print(Text("Retired Kerov tunnels: "+", ".join(sorted(unknown))))
        if not Confirm.ask("Include these verified legacy tunnels in removal?",default=False):
            return
        known.extend(legacy)
    orphaned = removal_plan(known)
    if orphaned:
        console.print(Text("Leftover Kerov units: "+", ".join(p.name for p in orphaned)))
        if not Confirm.ask("Stop and remove these leftover units too?",default=False):
            return
    from kerov_direct import uninstall as uninstall_direct
    uninstall_direct()
    web_unit = SYSTEMD_DIR/"kerov-web.service"
    if web_unit.exists():
        run_cmd(["systemctl","disable","--now","kerov-web"],check=True,timeout=60)
        web_unit.unlink()
    watchdog_unit = SYSTEMD_DIR / "kerov-watchdog.service"
    if watchdog_unit.exists():
        try:
            run_cmd(["systemctl", "disable", "--now", "kerov-watchdog"], check=True)
        except subprocess.CalledProcessError as error:
            console.print(Text(error.stderr or "Could not stop the Kerov watchdog.", style=BAD_C))
            pause()
            return
        watchdog_unit.unlink()
    from kerov_balance import remove_services
    remove_services()
    for unit in orphaned:
        run_cmd(["systemctl","disable","--now",unit.name],check=True,timeout=60)
        unit.unlink()
    for t in known:
        _cleanup_tunnel(t)
    run_cmd(["systemctl", "daemon-reload"],check=True)
    if any(META_DIR.glob("*.json")) or any(SYSTEMD_DIR.glob("kerov-*.service")):
        raise RuntimeError("New or remaining services detected. Keeping project files.")
    cleanup_runtime()
    gateway = Path("/run/kerov-overal-gateway")
    if not run_cmd(["systemctl", "is-active", "--quiet", "kerov-overal-gateway.service"]).returncode:
        run_cmd(["systemctl", "stop", "kerov-overal-gateway.service"], check=True, timeout=20)
    if gateway.is_dir() and not gateway.is_symlink():
        shutil.rmtree(gateway)
    if Confirm.ask("Also remove bundled core binaries?", default=True):
        passkey = Path("/etc/brokennode/passkey")
        if passkey.is_file() and Confirm.ask("Delete the shared BrokenNode passkey? Only if no other installation uses it", default=False):
            passkey.unlink()
        if Confirm.ask("Also remove C-Tunnel system binaries and units? Only if no other installation uses them", default=False):
            if list((CTUNNEL_STATE / "tunnels").glob("*.env")) or (_ctunnel_state().get("tunnels") or []):
                console.print("C-Tunnel files retained because other tunnels exist.")
            else:
                if (SYSTEMD_DIR / "ctunnel-agent.service").exists():
                    run_cmd(["systemctl","disable","--now","ctunnel-agent.service"],check=True)
                for unit in ("ctunnel@.service","ctunnel-engine@.service","ctunnel-agent.service"):
                    (SYSTEMD_DIR / unit).unlink(missing_ok=True)
                for file in ("/usr/local/bin/ctunnel","/usr/local/bin/ctunnel-engine","/usr/local/lib/ctunnel/ctunnel-kernel"):
                    Path(file).unlink(missing_ok=True)
                run_cmd(["systemctl","daemon-reload"],check=True)
        for b in ("/usr/local/lib/kerov/cores/ICMPTunnel", "/usr/local/bin/brokennode", "/usr/local/bin/DaggerLauncher", "/usr/local/bin/backhaul_premium",
                  "/usr/local/bin/udp2raw", "/root/backhaul-core/backhaul_premium", BINS["rakhsh"], BINS["overal"], BINS["overal-client"]):
            Path(b).unlink(missing_ok=True)
        Path("/opt/paqet-plus/paqet-plus").unlink(missing_ok=True)
        runtime = Path("/usr/local/lib/DaggerConnect-offline-v4.3.1")
        if runtime.exists():
            shutil.rmtree(runtime)
        for directory in ("/usr/local/lib/kerov/cores","/usr/local/lib/kerov","/opt/paqet-plus","/root/backhaul-core"):
            folder = Path(directory)
            if folder.is_dir() and not folder.is_symlink() and not any(folder.iterdir()):
                folder.rmdir()
    ipsec_dir = Path("/etc/ipsec.d/kerov")
    if ipsec_dir.is_dir() and not any(ipsec_dir.iterdir()):
        for suffix in ("conf","secrets"):
            file = Path(f"/etc/ipsec.{suffix}")
            if file.is_file() and not file.is_symlink():
                lines = file.read_text().splitlines(keepends=True)
                kept = [line for line in lines if line.strip()!=f"include /etc/ipsec.d/kerov/*.{suffix}"]
                if kept != lines:
                    from kerov_balance import write_atomic
                    write_atomic(file,"".join(kept).encode(), file.stat().st_mode & 0o777)
        ipsec_dir.rmdir()
    Path("/usr/local/bin/kerov").unlink(missing_ok=True)
    Path("/etc/sysctl.d/99-kerov.conf").unlink(missing_ok=True)
    if run_cmd(["sysctl","--system"]).returncode:
        console.print(Text("System settings reload reported errors. Review sysctl output.",style=WARN_C))
    for directory in (KEROV_ETC,Path("/opt/kerov")):
        if directory.exists():
            shutil.rmtree(directory)
    if any(p.exists() for p in (KEROV_ETC,Path("/opt/kerov"),Path("/usr/local/bin/kerov"),Path("/etc/sysctl.d/99-kerov.conf"))):
        raise RuntimeError("Incomplete removal. Check remaining installation paths.")
    console.print("[bold green]✔ Kerov Tunnel removed. System Tor and GeoIP purged.[/]")
    sys.exit(0)


# ==============================================================================
#  MAIN MENU LOOP
# ==============================================================================

def _balance_action():
    shortcuts = (
        ("1", "View group status", "Health, traffic and routing"),
        ("9", "Create with new tunnels", "Entry server · test and build routes"),
        ("10", "Join a new group", "Exit server · paste the pairing link"),
        ("2", "Use existing tunnels", "Entry server · select local forwards"),
    )
    routing = (
        ("17", "Edit group and members", "Replace routes, public listener or probe settings"),
        ("7", "Change routing policy", "Apply strategy and health-check settings live"),
        ("8", "Drain or resume a path", "Keep established connections"),
        ("11", "Add an existing tunnel", ""),
        ("12", "Choose the route for new connections", ""),
        ("13", "Return to automatic routing", ""),
    )
    services = (
        ("3", "Stop entry group", ""),
        ("4", "Start exit probe manually", "For groups using existing tunnels"),
        ("5", "Stop exit probe", ""),
        ("6", "Generate a shared probe key", ""),
        ("14", "View balancing logs", ""),
        ("15", "Restart entry group", ""),
        ("16", "Restart exit group or probe", ""),
        ("18", "Edit exit probe", "Change probe port, destination or shared key"),
    )
    submenus = {"r": ("ROUTING & MEMBERS", routing), "s": ("SERVICES & LOGS", services)}
    visible = [option[0] for option in shortcuts]
    direct = [option[0] for option in (*shortcuts, *routing, *services)]
    while True:
        _print_cli_options("LOAD BALANCING", (*shortcuts,
            ("r", "Routing & members", ""),
            ("s", "Services & logs", ""),
            ("0", "Back to Main Menu", "")))
        action = Prompt.ask(f"Action ({', '.join(visible)} · R routing · S services · 0 back)",
                            choices=["0", *direct, *submenus], show_choices=False, case_sensitive=False, default="0").lower()
        if action not in submenus:
            return action
        title, options = submenus[action]
        _print_cli_options(title, (*options, ("0", "Back to Load Balancing", "")))
        action = Prompt.ask("Action", choices=["0", *[option[0] for option in options]],
                            show_choices=False, default="0")
        if action != "0":
            return action


def operation_error(error):
    if isinstance(error,PermissionError):
        return "Permission denied. Check file ownership and service permissions."
    if isinstance(error,FileNotFoundError):
        return "Missing file or command: "+str(error.filename or error)+". Review Core Status (07)."
    if isinstance(error,OSError) and error.errno==errno.ENOSPC:
        return "Disk full. Free space before retrying."
    if isinstance(error,OSError) and error.errno==errno.EADDRINUSE:
        return "Port already in use. Choose another port or review its owner."
    if isinstance(error, (TimeoutError, subprocess.TimeoutExpired)):
        return "The operation timed out. Check the peer or service logs before retrying."
    if isinstance(error, subprocess.CalledProcessError):
        details = error.stderr or error.stdout or ""
        if isinstance(details, bytes):
            details = details.decode(errors="replace")
        return str(details).strip()[-1000:] or f"The service command failed with exit status {error.returncode}."
    if isinstance(error, EOFError):
        return "The operation ended before it could finish. Check the other server if this operation uses pairing."
    return str(error).strip() or "The operation could not finish."


def load_balancing_menu():
    import kerov_balance

    while (action := _balance_action()) != "0":
        _run_balance_action(kerov_balance, action)


def _run_balance_action(kerov_balance, action):
    try:
        if action == "17":
            current = kerov_balance.settings("entry")
            if not current.get("routes"):
                raise ValueError("Create an entry group before editing it.")
            _start_balancing_group(kerov_balance, current=current)
            pause()
            return
        if action == "18":
            current = kerov_balance.settings("probe")
            if not current:
                raise ValueError("Start the exit probe before editing it.")
            probe = IntPrompt.ask("Exit probe port", default=current["port"])
            target = IntPrompt.ask("Destination TCP port (0 = unset)", default=current.get("target") or 0)
            key = Prompt.ask("Shared probe key (blank keeps it)", password=True, default="")
            if Confirm.ask("Apply on this server? Update the matching entry settings too.", default=False):
                kerov_balance.change({"mode":"probe", "action":"edit", "port":probe, "target":target or None, "key":key})
                console.print(Text("Exit probe updated. Match the entry group's probe forwards and key.", style=OK_C))
            pause()
            return
        if action in ("9", "10"):
            from kerov_balance_auto import choose_group, join_group
            (choose_group if action == "9" else join_group)()
        elif action == "13":
            kerov_balance.change({"mode":"entry", "action":"automatic"})
            console.print("Automatic selection restored.")
        elif action == "14":
            args = kerov_balance.journal_arguments()
            if Confirm.ask("Follow new log messages? Ctrl+C returns to Load Balancing", default=False):
                try:
                    subprocess.run([*args, "-f"], check=True)
                except KeyboardInterrupt:
                    return
            else:
                logs = run_cmd(args)
                console.print(Text(logs.stdout or logs.stderr or "No balancing logs."))
        elif action in ("15", "16"):
            if not Confirm.ask("Restart the group on this server? Active connections may be interrupted.", default=False):
                return
            kerov_balance.change({"mode":"entry" if action == "15" else "probe", "action":"restart"})
            console.print("Local balancing group restarted.")
        elif action == "1":
            view = kerov_balance.overview(include_catalog=False)
            if view.get("collecting"):
                console.print(Text("Waiting for a fresh group status sample.", style=WARN_C))
            address = f"{view['listenAddress']}:{view['listenPort']}" if view.get("listenPort") else "unconfigured"
            console.print(Text(f"Entry: {'running' if view['active'] else 'stopped'} · "
                               f"{address} · {' / '.join(view['protocols']).upper()}"))
            probe_port = f" · port {view['probePort']}" if view.get("probePort") else ""
            console.print(Text(f"Exit probe: {'running' if view['probeActive'] else 'stopped'}{probe_port}"))
            console.print(Text(
                f"Strategy: {view['appliedStrategy'] or view['policy']['strategy']} · "
                f"Preferred: {view['preferred'] or '—'} · Rejected connections: {view['rejected']}"
            ))
            if view["active"]:
                console.print(Text(f"Last TCP: {view.get('lastAssigned') or '—'} · Last UDP: {view.get('lastUDP') or '—'} · "
                                   f"Manual path: {view.get('manualPath') or '—'}"))
            for protocol, size, next_route, pool in (
                ("TCP", "rotationBytes", "rotationNext", "rotationPool"),
                ("UDP", "udpRotationBytes", "udpRotationNext", "udpRotationPool"),
            ):
                if view.get(size) is not None and protocol.lower() in view["protocols"]:
                    console.print(Text(f"{protocol} turn: {view[size] / 1e9:.2f} / {view['policy']['rotationGB']} GB · "
                                       f"Next: {view.get(next_route) or '—'} · Pool: {', '.join(view[pool]) or '—'}"))
            if view["active"] and view.get("destinationPort"):
                seen = [row.get("destinationReady") for row in view["routes"] if row.get("healthy")]
                state = "reachable" if True in seen else "waiting for service" if False in seen else "checking"
                console.print(Text(f"Exit destination 127.0.0.1:{view['destinationPort']} · {state}"))
            if not view["routes"]:
                console.print(Text("No live paths. Use 9 to create a group or 2 to select existing tunnels.", style=MUTED))
            for route in view["routes"]:
                if route.get("draining"):
                    status = "draining"
                elif route.get("routingBlock") == "destination":
                    status = "carrier responding; waiting for TCP destination"
                else:
                    status = route.get("reason", "pending").replace("_", " ")
                profile = " / ".join(route[key] for key in ("engine", "transport", "direction") if route.get(key))
                console.print(Text(f"  {route['name']}{' · ' + profile if profile else ''}", style=f"bold {CREAM}"))
                console.print(Text(f"    {status} · RTT {route.get('latency', '—')} ms · "
                                   f"Speed {route.get('speed', '—')} Mbps · Health {route.get('success', '—')}%", style=MUTED))
                if route.get("p95") is not None:
                    console.print(Text(f"    TCP P95 {route['p95']} ms · Jitter {route['jitter']} ms · "
                                       f"Upload {route.get('uploadSpeed') or '—'} Mbps · Weight {route.get('weight',0)}", style=MUTED))
                if route.get("udpP95") is not None:
                    console.print(Text(f"    UDP P95 {route['udpP95']} ms · Health {route['udpSuccess']}% · "
                                       f"Weight {route.get('udpWeight',0)}", style=MUTED))
                for proto, active, total in (("TCP", "active", "total"), ("UDP", "udpActive", "udpTotal")):
                    if proto.lower() in view["protocols"]:
                        reason = f" · {route.get('udpReason', 'pending')}" if proto == "UDP" else ""
                        console.print(Text(f"    {proto} {route.get(active, 0)} active · "
                                           f"{route.get(total, 0)} assigned{reason}", style=MUTED))
        elif action == "6":
            console.print(Text(secrets.token_hex(32)))
        elif action == "7":
            view = kerov_balance.overview(include_catalog=False)
            if not view["active"]:
                raise ValueError("Start a balancing group first.")
            kerov_balance.change({"mode": "entry", "action": "policy",
                                  "policy": _balance_policy_prompt(view["policy"])})
            console.print("Routing policy updated.")
        elif action == "8":
            view = kerov_balance.overview(include_catalog=False)
            if not view["active"] or not view["configured"]:
                raise ValueError("Start a balancing group first.")
            rows = view["configured"]
            for index, row in enumerate(rows, 1):
                state = "draining" if row.get("draining") else "enabled"
                console.print(Text(f"{index}. {row['name']} · {state}"))
            choice = Prompt.ask("Select path (0 = Back)", choices=[str(i) for i in range(len(rows) + 1)], default="0")
            if choice == "0":
                return
            row = rows[int(choice) - 1]
            kerov_balance.change({"mode": "entry", "action": "drain", "route": row["name"],
                                  "drain": not row.get("draining", False)})
            console.print("Path updated.")
        elif action in ("11", "12"):
            view = kerov_balance.overview(include_catalog=action == "11")
            if not view["active"]:
                raise ValueError("Start a balancing group first.")
            rows = (view["compatibleMembers"] if action == "11" else
                    [r for r in view["routes"] if not r["draining"] and
                     (r.get("udpHealthy") or r["healthy"] and (not view.get("destinationPort") or r.get("destinationReady") is True))])
            if not rows:
                raise ValueError("No compatible path is available.")
            for index, row in enumerate(rows, 1):
                profile = " / ".join(row[key] for key in ("engine", "transport") if row.get(key))
                console.print(Text(f"{index}. {row['name']} · {profile}"))
            choice = Prompt.ask("Select path (0 = Back)", choices=[str(i) for i in range(len(rows) + 1)], default="0")
            if choice == "0":
                return
            kerov_balance.change({"mode":"entry", "action":"add-member" if action == "11" else "activate",
                                  "route":rows[int(choice) - 1]["name"]})
            console.print("Path selection updated.")
        elif action in {"3", "5"}:
            label = "entry group" if action == "3" else "exit probe"
            if not Confirm.ask(f"Stop the {label} on this server?", default=False):
                return
            kerov_balance.change({"mode": "entry" if action == "3" else "probe", "action": "stop"})
            console.print("Service stopped.")
        elif action == "4":
            kerov_balance.change({"mode": "probe", "action": "start",
                                  "port": IntPrompt.ask("Exit loopback probe port", default=29500),
                                  "key": Prompt.ask("Shared probe key", password=True)})
            console.print("Exit probe responder started.")
        else:
            _start_balancing_group(kerov_balance)
    except (ValueError, KeyError, TypeError, OSError, EOFError, RuntimeError, subprocess.SubprocessError) as error:
        console.print(Text(f"Load balancing failed: {operation_error(error)}", style=BAD_C))
    pause()


def _balance_policy_prompt(previous):
    policies = (
        ("1", "Weighted balance", "Spread new traffic among healthy routes"),
        ("2", "Best path", "Prefer the strongest route and switch when quality improves"),
        ("3", "Rotate healthy routes", "Rotate after a traffic or time threshold"),
    )
    keys = {"1": "balanced", "2": "best", "3": "rotation"}
    _print_cli_options("ROUTING STRATEGY", policies)
    default = next((number for number, key in keys.items() if key == previous["strategy"]), "1")
    strategy = keys[Prompt.ask("Strategy", choices=list(keys), default=default)]
    policy = {**previous, "strategy": strategy}
    policy["checkInterval"] = IntPrompt.ask("Health check interval (seconds)", default=policy["checkInterval"])
    policy["speedInterval"] = IntPrompt.ask("Speed sample interval (seconds)", default=policy["speedInterval"])
    if strategy == "rotation":
        policy["rotationGB"] = IntPrompt.ask("Rotate after traffic in GB", default=policy["rotationGB"])
        policy["rotationSeconds"] = IntPrompt.ask("Maximum seconds before rotation (0 = off)",
                                                   default=policy.get("rotationSeconds", 0))
    elif strategy == "best":
        policy["switchMargin"] = IntPrompt.ask("Minimum improvement (%)", default=policy["switchMargin"])
        policy["switchChecks"] = IntPrompt.ask("Consecutive better checks", default=policy["switchChecks"])
    return policy


def _start_balancing_group(balance, *, current=None):
    editing = current is not None
    current = current or {}
    previous = {row["name"]: row for row in current.get("routes", [])}
    options, skipped = balance.scan_catalog()
    if len(options) < 2:
        for row in skipped:
            reason = "forward lives on the entry server" if row["reason"] == "remote" else "no local service forward configured"
            console.print(Text(f"{row['name']} · {reason}", style=MUTED))
        raise ValueError("Set up at least two managed tunnels with local TCP or UDP port forwards on the entry server.")
    mode = Prompt.ask("Public traffic protocol", choices=["auto", "tcp", "udp", "both"],
                      default=current.get("protocol", "auto"))
    choices = [(row["name"], f"{row['name']} · {row['engine']}/{row['transport']}",
                ", ".join(f"{m['proto'].upper()} {m['bind']} → {m['target']}" for m in row["ports"])) for row in options]
    selection = choose_many("Select group members", choices, defaults=previous, minimum=2,
                            maximum=min(len(options), balance.MAX_ROUTES), cancel=True)
    if selection is None:
        return
    routes = []
    for name in selection:
        old = previous.get(name, {})
        row = next(row for row in options if row["name"] == name)
        mappings = [m for m in row["ports"] if mode in ("auto", "both") or mode in balance.mapping_protocols(m)]
        if not mappings:
            raise ValueError(f"{name} has no {mode.upper()} forward. Select a compatible tunnel or protocol.")
        default = "1"
        for index, mapping in enumerate(mappings, 1):
            console.print(Text(f"{index}. {mapping['proto'].upper()} {mapping['bind']} → {mapping['target']}"))
            if (mapping["bind"], mapping["proto"]) == (old.get("traffic"), old.get("protocol")):
                default = str(index)
            elif mapping["bind"] == old.get("traffic") and old.get("protocol") in balance.mapping_protocols(mapping):
                default = str(index)
        number = Prompt.ask(f"Traffic mapping for {name} (0 = Cancel)",
                            choices=[str(i) for i in range(len(mappings)+1)], default=default)
        if number == "0":
            return
        mapping = mappings[int(number)-1]
        probe = IntPrompt.ask(f"Probe forward for {name} (0 = test local listener only)", default=old.get("probe") or 0)
        routes.append(dict(name=name, traffic=mapping["bind"], protocol=mapping["proto"], probe=probe))
    policy = current.get("policy", balance.DEFAULT_POLICY)
    if Confirm.ask("Customize routing strategy and health checks?", default=False):
        policy = _balance_policy_prompt(policy)
    request = {"mode":"entry", "action":"edit" if editing else "start", "routes":routes,
               "policy":policy, "protocol":mode,
               "address":Prompt.ask("Public IPv4 bind address", default=current.get("address", "0.0.0.0")),
               "port":IntPrompt.ask("Shared public port", default=current.get("port", 2053))}
    if any(row["probe"] for row in routes):
        request["key"] = (Prompt.ask("Shared probe key (blank keeps it)", password=True, default="") if editing
                          else Prompt.ask("Shared probe key", password=True))
        request["checkDestination"] = Confirm.ask("Verify the destination TCP service through the exit probe?",
                                                   default=current.get("checkDestination", False))
    console.print(Text(f"{request['address']}:{request['port']} · {mode.upper()} · {', '.join(selection)}", style=CREAM))
    if editing:
        if Confirm.ask("Apply changes? Listener or member changes can interrupt sessions.", default=False):
            balance.change(request)
            console.print(Text("Entry group updated. Check group status for the new paths.", style=OK_C))
        return
    result = balance.preview(request)
    for row in result["routes"]:
        console.print(Text(f"{row['name']} · TCP {row['reason']} · UDP {row['udpReason']}"))
    failed = sorted(set(result["protocols"]) - set(result["readyProtocols"]))
    if failed:
        raise ValueError(f"No route passed its preflight check for: {', '.join(failed).upper()}.")
    if Confirm.ask("Start the group with these routes?", default=True):
        balance.change(request)
        console.print(Text("Load balancing started. View group status for the live routes.", style=OK_C))


def update_menu():
    _print_cli_options("UPDATE KEROV", ())
    setup = Path(__file__).resolve().with_name("setup-kerov.sh")
    console.print(Text(f"Installed {KEROV_VERSION} · GitHub update · active panel and monitoring services may restart."))
    if not Confirm.ask("Download, validate and review this update?",default=False):
        return
    try:
        result = subprocess.run(["bash", str(setup), "--update"], check=False)
    except OSError as exc:
        console.print(Text(f"Update could not start: {exc}", style=BAD_C))
        pause()
        return
    if result.returncode:
        console.print(Text(f"Update failed (exit {result.returncode}). Review the installer output above.", style=BAD_C))
        pause()
        return
    pause()
    os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve())])


MAIN_MENU_LEFT = (
    ("01", "Create Tunnel", "Direct / Reverse"),
    ("02", "Manage Tunnels", "Services, logs & sync"),
    ("03", "Smart Benchmark", "Test & compare"),
    ("04", "Live Monitor", "Traffic & resources"),
    ("11", "Load Balancing", "TCP / UDP groups and path selection"),
    ("12", "Speed Test", "Measure an existing tunnel or start the peer"),
)
MAIN_MENU_RIGHT = (
    ("05", "Watchdog & Alerts", "Recovery & Telegram"),
    ("06", "Doctor / Tools", "MTU, BBR, diagnostics & tuning"),
    ("07", "Core Status", "Installed engines"),
    ("09", "Web Panel", "Manage HTTPS access and password"),
    ("10", "Update Kerov", "Get the latest version from GitHub"),
    ("08", "Uninstall", "Remove Kerov from this server"),
)


def _section_title(title: str) -> Text:
    return Text(f"{ui.glyph(console, '◆', '>')} {title}", style=f"bold {ACCENT}")


def _menu_cell(num: str, name: str, desc: str, danger: bool = False) -> Text:
    return ui.menu_cell(console, num, name, desc, accent=ACCENT, cream=CREAM, muted=MUTED,
                        bad=BAD_C, danger=danger)


def _print_cli_options(title, options):
    _option_help.clear()
    _option_help.update({item[0]:item for item in options})
    console.print(_cli_panel(Group(*(_menu_cell(*option) for option in options)), title=_section_title(title), border_style=ACCENT))
    if options and sys.stdin.isatty():
        console.print(Text("@ Arrow picker   ? Help",style=MUTED))


def _small_tunnel(tunnel,index,detail=False):
    label = _instance_status(tunnel["engine"],tunnel["status"])
    tone = OK_C if tunnel["status"]=="active" else WARN_C if tunnel["status"] in ("activating","unknown") else BAD_C
    console.print(Text(f" {index:02}  {tunnel['name']}",style=f"bold {CREAM}"))
    console.print(Text("     "+label,style=tone))
    console.print(Text(f"     {tunnel['engine']} / {tunnel.get('transport','—')}",style=MUTED))
    if detail:
        console.print(Text(f"     {tunnel.get('direction','—')} · {tunnel.get('role','—')}",style=MUTED))
    if tunnel.get("endpoint"):
        console.print(Text("     "+str(tunnel["endpoint"]),overflow="fold"))


def _render_main_menu(selected="01"):
    items=sorted((*MAIN_MENU_LEFT,*MAIN_MENU_RIGHT))
    console.print(ui.main_navigation(console,items,selected=selected,accent=ACCENT,divider=DIVIDER,
                                     cream=CREAM,muted=MUTED,ok=OK_C,bad=BAD_C,warn=WARN_C,compact=console.width<44))


def _render_tunnel_list(w: int, tunnels=None):
    console.print(_cli_rule(_section_title("LIVE TUNNELS"), style=DIVIDER, align="left"))
    if tunnels is None:
        tunnels = list_tunnels()
    if not tunnels:
        console.print(Text("  No tunnels · 01 Create",style=MUTED))
    else:
        g = Table.grid(padding=(0, 1), expand=True)
        g.width = w
        g.add_column(width=3, no_wrap=True)
        g.add_column(no_wrap=True, overflow="ellipsis")
        g.add_column(ratio=1)
        g.add_column(no_wrap=True)
        if w >= 58:
            g.add_column(ratio=1, overflow="ellipsis")
        for t in tunnels[:5]:
            up = t["status"] == "active"
            color = OK_C if up else BAD_C
            endpoint = str(t.get("endpoint", ""))
            method = Text(f"{t.get('engine', '?')} · {t.get('transport', '?')}", style=MUTED)
            if w < 58 and endpoint:
                method.append(f"\n{endpoint}")
            cells = [
                Text(" ●", style=color),
                Text(str(t.get("name", "?")), style=f"bold {CREAM}"),
                method,
                Text(_instance_status(t["engine"], t["status"], "ONLINE").lower(), style=color),
            ]
            if w >= 58:
                cells.append(Text(endpoint, style=MUTED))
            g.add_row(*cells)
        if _compact() or w<76:
            for index,tunnel in enumerate(tunnels[:5],1):
                _small_tunnel(tunnel,index)
        else:
            console.print(g)
        if len(tunnels) > 5:
            console.print(Text(f"    +{len(tunnels) - 5} more · open 02 to manage", style=MUTED, no_wrap=True))

    win = _last_winner()
    line = Text(overflow="fold")
    line.append("  ★ ", style=ACCENT)
    line.append("best route  ", style=MUTED)
    if win and win.get("winner"):
        b = win["winner"]
        mbps = float(b.get("mbps", 0) or 0)
        rtt = float(b.get("rtt", 0) or 0)
        line.append(f"{str(b.get('engine', '')).upper()} / {b.get('transport', '')}", style=f"bold {ACCENT}")
        if b.get("udp") and not mbps:
            line.append(f"  UDP · {rtt:.1f} ms",style=MUTED)
        else:
            line.append("  ")
            line.append_text(_rate_pair(mbps, b.get("ul_mbps"), "Mbps"))
            line.append(f" · {rtt:.1f} ms", style=MUTED)
        if b.get("engine") == "kerov-udp" and b.get("display_status", "ESTIMATE") == "ESTIMATE":
            line.append("  ·  estimate", style=WARN_C)
    else:
        line.append("no benchmark yet · press 03", style=MUTED)
    console.print(line)


def _search_menu(query):
    terms=query.casefold().split()
    extra={"02":"logs config sync batch","06":"backup restore bbr network","09":"password totp accounts access https",
           "11":"balance routes","03":"history performance"}
    return [item for item in sorted((*MAIN_MENU_LEFT,*MAIN_MENU_RIGHT))
            if all(t in (" ".join(item)+" "+extra.get(item[0],"")).casefold() for t in terms)]

def _pick_menu(items):
    """Arrow picker uses cbreak only while active, restoring SSH terminal on exit."""
    if not items:
        return ""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        for item in items:
            console.print(_menu_cell(*item))
        answer=Prompt.ask("Menu number or blank to cancel",default="")
        return next((i for i,_,_ in items if i==answer or i.isdecimal() and str(int(i))==answer),"")
    import tty
    fd=sys.stdin.fileno()
    old=termios.tcgetattr(fd)
    index=0
    try:
        tty.setcbreak(fd,termios.TCSANOW)
        while True:
            console.clear()
            console.print(_cli_rule(_section_title("↑ ↓ SELECT · ENTER · Q BACK"),style=DIVIDER))
            count=max(1,min(len(items),console.height-4))
            top=min(max(0,index-count//2),len(items)-count)
            for j,(num,title,desc) in enumerate(items[top:top+count],top):
                console.print(Text(("› " if index==j else "  ")+num+"  "+title,
                    style=ui.selected_style(console,WARN_C) if j==index else CREAM,no_wrap=True))
            console.print(Text(items[index][2] or items[index][1],style=MUTED))
            key=os.read(fd,1)
            if key in (b"",b"q",b"Q"):
                return ""
            if key in (b"\n",b"\r"):
                return items[index][0]
            if key==b"\x1b":
                if not select.select([fd],[],[],.25)[0] or os.read(fd,1) not in (b"[",b"O"):
                    return ""
                if not select.select([fd],[],[],.25)[0]:
                    return ""
                key=os.read(fd,1)
            if key in (b"A",b"D",b"k",b"B",b"C",b"j"):
                index=(index+(-1 if key in (b"A",b"D",b"k") else 1))%len(items)
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,old)

def _read_main_choice(redraw):
    """Use actual up/down keys on the control center while keeping typed commands."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return Prompt.ask(f" [bold {ACCENT}]❯[/]",default="",show_default=False).strip().lower()
    import tty
    fd=sys.stdin.fileno();old=termios.tcgetattr(fd)
    selected=0; typed=bytearray()
    def echo_prompt():
        console.print(Text(ui.glyph(console,"❯ ","> ")+typed.decode("utf-8",errors="replace"),style=ACCENT),end="")
    try:
        tty.setcbreak(fd,termios.TCSANOW);echo_prompt()
        while True:
            key=os.read(fd,1)
            if key in (b"",b"\x04"):raise EOFError
            if key in (b"\r",b"\n"):
                console.print()
                return typed.decode("utf-8",errors="replace").strip().lower() if typed else str(selected+1)
            if key==b"\x1b":
                if select.select([fd],[],[],.25)[0] and os.read(fd,1) in (b"[",b"O") and select.select([fd],[],[],.25)[0]:
                    direction=os.read(fd,1)
                    if direction in (b"A",b"B",b"C",b"D"):
                        selected=(selected+(-1 if direction in (b"A",b"D") else 1))%12
                        typed.clear();redraw(f"{selected+1:02}");echo_prompt()
                else:
                    typed.clear();redraw(f"{selected+1:02}");echo_prompt()
                continue
            if key in (b"\x7f",b"\b"):
                if typed:
                    value=typed.decode("utf-8",errors="ignore")[:-1]
                    typed=bytearray(value.encode());redraw(f"{selected+1:02}");echo_prompt()
                continue
            if key in (b"q",b"Q") and not typed:return "q"
            if key==b"\x03":raise KeyboardInterrupt
            if len(typed)<512 and (key[0]>=32):
                typed.extend(key)
                if key[0]<128:console.print(Text(key.decode(),style=ACCENT),end="",soft_wrap=True)
    finally:
        termios.tcsetattr(fd,termios.TCSADRAIN,old)


def main():
    if os.geteuid() != 0:
        console.print("[bold red]Run as root: sudo kerov[/]")
        sys.exit(1)
    if sys.argv[1:] in (["--doctor"], ["--doctor-json"]):
        from kerov_doctor import print_report, report
        data = report()
        if sys.argv[1] == "--doctor-json":
            print(json.dumps(data, ensure_ascii=False))
        else:
            print_report(data)
        return
    if sys.argv[1:] == ["--compact"]:
        os.environ["KEROV_COMPACT"] = "1"
    if sys.argv[1:] == ["--overal-apply"]:
        from kerov_overal import receive_ssh
        try:
            receive_ssh()
        except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as error:
            print(operation_error(error), file=sys.stderr)
            sys.exit(1)
        return
    if sys.argv[1:] == ["--watchdog"]:
        run_watchdog_daemon()
        return
    if len(sys.argv) > 1 and sys.argv[1:] != ["--compact"]:
        console.print("[red]Unsupported Kerov argument. Run sudo kerov to open the menu.[/]")
        sys.exit(2)

    key_map = {
        "1": "1", "c": "1",
        "2": "2", "m": "2",
        "3": "3", "b": "3",
        "4": "4", "l": "4",
        "5": "5", "w": "5",
        "6": "6", "t": "6", "d": "6",
        "7": "7", "s": "7",
        "8": "8", "r": "8", "9": "9", "p": "9", "10": "10", "u": "10", "11": "11", "g": "11", "12": "12", "v": "12",
        "0": "0", "q": "0",
    }
    actions = {
        "1": create_tunnel_menu,
        "2": manage_tunnels_menu,
        "3": benchmark_menu,
        "4": live_monitor_menu,
        "5": watchdog_menu,
        "6": network_toolkit_menu,
        "7": server_core_status,
        "8": uninstall_kerov,
        "9": _web_panel_menu,
        "10": update_menu,
        "11": load_balancing_menu,
        "12": speed_test_menu,
    }

    try:
        _select_palette((KEROV_ETC/"cli-theme").read_text().strip())
    except (OSError,UnicodeError):
        pass
    invalid = False
    while True:
        tunnels = render_header(main_menu=True)
        w = console.width
        def draw_menu(selected="01", *, redraw=False):
            if redraw:
                console.clear()
                if _main_header_cache is not None:console.print(_main_header_cache)
            _render_main_menu(selected)
            # Tunnel details remain available in Manage Tunnels; avoid pushing the control menu off small screens.
            if console.height>=44:
                _render_tunnel_list(w,tunnels)
            render_footer_bar()
        draw_menu()
        if invalid:
            console.print(Text("Unknown option. Enter 1–12 or Q to quit.", style=BAD_C))

        flush_stdin()
        try:
            raw = _read_main_choice(lambda selected:draw_menu(selected,redraw=True))
        except EOFError:
            break
        if raw=="?":
            for item in _search_menu(""):
                console.print(_menu_cell(*item))
            console.print(Text("Use @ for arrows or ? for help at choice prompts. Q cancels the picker. In Live Monitor use +/- to zoom.",style=MUTED))
            pause()
            continue
        if raw=="h":
            try:
                _select_palette(Prompt.ask("Theme",choices=list(CLI_PALETTES),default="teal"),True)
            except OSError as exc:
                console.print(Text(str(exc),style=BAD_C))
                pause()
            continue
        if raw=="a" or raw.startswith("/"):
            term="" if raw=="a" else raw[1:].strip() or Prompt.ask("Search menus or tunnels",default="").strip().casefold()
            matches=_search_menu(term)
            if term and any(term in str(r.get(k,"")).casefold() for r in list_tunnels(include_retired=True)
                            for k in ("name","engine","status","transport","direction","role")):
                matches.append(("13","Matching tunnels",""))
            if not matches:
                console.print(Text("No matching menu or tunnel.",style=WARN_C))
                pause()
                continue
            raw=_pick_menu(matches)
            if raw=="13":
                manage_tunnels_menu(term)
                continue
            if not raw:
                continue
        if raw.isdecimal() and len(raw.lstrip("0")) <= 2 and len(raw) <= 16:
            raw = str(int(raw))
        choice = key_map.get(raw)
        invalid = choice is None
        if choice == "0":
            console.print(Text("\n  ◆ Goodbye.\n", style=ACCENT))
            break
        if choice in actions:
            try:
                actions[choice]()
            except (ValueError, EOFError, OSError, RuntimeError, subprocess.SubprocessError) as error:
                console.print(Text(f"Could not complete the operation: {operation_error(error)}", style=BAD_C))
                pause()
            except KeyboardInterrupt:
                console.print(Text("Interrupted. Returning to the main menu.", style=WARN_C))
                pause()


if __name__ == "__main__":
    sys.modules["kerov"] = sys.modules[__name__]
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[dim]Bye.[/]")
        sys.exit(130)
