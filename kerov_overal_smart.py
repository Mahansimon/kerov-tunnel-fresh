"""Implement the Overal-Tun v6 Smart Tunnel advisor using Kerov provisioning."""

import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import time

import kerov
import kerov_overal as overal


CATEGORIES = ("auto", "spoof", "standard", "stealth")
LABELS = {
    "faketcp":"FakeTCP Spoof", "raw-icmp":"ICMP Spoof",
    "stealth":"Stealth Pro+ (Double Nginx)", "wss":"WSS (WebSocket + TLS)", "tls":"TLS Direct",
}
PORTS = (443, 8443, 2053, 2096, 4433, 2083)
# The upstream menu labels QUIC under Standard, but does not score it.


def command(args, seconds):
    try:
        return kerov.run_cmd(args, timeout=seconds).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def measure(peer, iran, domain, side):
    loss = 100.0
    rtt = jitter = None
    ping = command(["ping", "-n", "-c", "6", "-i", "0.2", "-W", "1", peer], 8)
    match = re.search(r"([\d.]+)%\s*packet loss", ping)
    if match:
        loss = float(match[1])
    match = re.search(r"=\s*[\d.]+/([\d.]+)/[\d.]+/([\d.]+)\s*ms", ping)
    if match:
        rtt, jitter = round(float(match[1]), 1), round(float(match[2]), 1)
    responsive = []
    for port in (443, 80, 22):
        start = time.monotonic()
        try:
            with socket.create_connection((peer, port), timeout=1.5):
                pass
        except ConnectionRefusedError:
            pass  # An explicit refusal confirms that TCP packets reached the peer.
        except OSError:
            continue
        responsive.append(round((time.monotonic() - start) * 1000, 1))
    records = command(["getent", "ahostsv4", domain], 6) if domain else ""
    dns_ok = any(line.split()[0] == iran for line in records.splitlines() if line.split())
    http = command(["ss", "-Hltnp", "( sport = :80 )"], 3) if side == "iran" else ""
    free = kerov._listening_ports("tcp") | kerov._listening_ports("udp") if side == "iran" else set()
    preferred = next((port for port in PORTS if port not in free), None)
    memory = re.search(r"^MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text(), re.MULTILINE)
    return dict(rtt=rtt if rtt is not None else min(responsive, default=None), loss=loss, jitter=jitter,
                tcp=bool(responsive), icmp=loss < 100.0, dns=dns_ok,
                http=not http.strip() or "nginx" in http.lower(), port=preferred,
                cores=os.cpu_count() or 1, ram=int(memory[1])//1024 if memory else 1024,
                bbr=command(["sysctl", "-n", "net.ipv4.tcp_congestion_control"], 2).strip() == "bbr")


def recommend(category, facts):
    """Rank the same five candidates with the upstream v6 scoring weights."""
    tcp, icmp, loss, jitter, rtt = (facts[field] for field in ("tcp", "icmp", "loss", "jitter", "rtt"))
    tcp_penalty = 18 if not tcp and icmp else 25 if not tcp else 0
    raw_penalty = 12 if not tcp and icmp else 25 if not tcp else 0
    stealth = facts["dns"] and facts["http"]
    raw_cipher = "xor" if facts["cores"] <= 2 else "aes128cbc"
    weights = (
        ("faketcp", 84 + {"spoof":11, "auto":5}.get(category,0) + 7*(loss>=2) + 4*((jitter or 0)>=15)
         - raw_penalty, 15, 98, True),
        ("raw-icmp", (70 + 10*(category=="spoof") + 22*(not tcp) - 10*(loss>=5)) if icmp else 12,
         10, 96, icmp),
        ("stealth", (91 + {"stealth":7, "auto":5}.get(category,0) - 12*(loss>=5)) if stealth else
         32 if category=="stealth" else 24, 15, 98, stealth),
        ("wss", 86 + {"standard":8, "spoof":4, "auto":6}.get(category,0) +
         4*(loss<2 and (jitter or 0)<18 and (tcp or icmp)) - 14*(loss>=5) - tcp_penalty, 15, 97, True),
        ("tls", 80 + 7*(category=="standard") + 9*(loss==0 and (jitter or 0)<10 and (rtt or 999)<95)
         - 12*(loss>=3) - tcp_penalty, 15, 95, True),
    )
    rows = [dict(transport=key, score=max(low, min(high, score)), ready=ready, cipher=raw_cipher,
                 auth="md5", mode="advanced") for key, score, low, high, ready in weights]
    return sorted(rows, key=lambda row:(row["score"], row["ready"]), reverse=True)


def smart_menu():
    kerov.workflow_stage("testConfigure")
    side = kerov.Prompt.ask("Smart Tunnel server role", choices=["iran", "foreign"], default="iran")
    category = kerov.Prompt.ask("Smart Tunnel goal", choices=list(CATEGORIES), default="auto")
    iran = kerov._added_ipv4(kerov.Prompt.ask("Iran Server Public IP", default=kerov.get_public_ip() if side=="iran" else None))
    foreign = kerov._added_ipv4(kerov.Prompt.ask("Foreign Server Public IPv4", default=kerov.get_public_ip() if side=="foreign" else None))
    if iran == foreign:
        raise ValueError("Use separate Iran and Foreign addresses.")
    domain = kerov.Prompt.ask("Domain directed to Iran (optional)", default="").strip().lower()
    if domain and not re.fullmatch(r"(?=.{1,253}$)[a-z0-9][a-z0-9.-]*\.[a-z0-9-]+", domain):
        raise ValueError("Enter a valid public DNS hostname.")
    kerov.workflow_stage("testMeasure")
    facts = measure(foreign if side=="iran" else iran, iran, domain, side)
    rows = recommend(category, facts)
    for row in rows:
        if problem := overal.problem(row["transport"]):
            row.update(ready=False, reason=problem)
    best = next((row for row in rows if row["ready"]), None)
    kerov.workflow_diagnostics(
        f"RTT {facts['rtt']} ms · jitter {facts['jitter']} ms · packet loss {facts['loss']}%\n"
        f"TCP path {'reachable' if facts['tcp'] else 'no reply'} · ICMP {'reachable' if facts['icmp'] else 'no reply'}\n"
        f"{facts['cores']} vCPU · {facts['ram']} MiB RAM · BBR {'on' if facts['bbr'] else 'off'}\n"
        f"DNS {'matches Iran' if facts['dns'] else 'unverified'} · suggested carrier port {facts['port'] or '—'}\n\n" +
        "\n".join(f"{LABELS[row['transport']]} · {row['score']}/100" +
                  (" · Recommended" if row is best else "") +
                  (f" · {row.get('reason', 'Prerequisites unavailable')}" if not row['ready'] else "") for row in rows)
    )
    if not best:
        raise ValueError("No recommended Overal-Tun method can start on this host.")
    kerov.workflow_stage("results")
    if side == "foreign":
        if not kerov.Confirm.ask("Apply an Overal-Tun link from Iran?", default=False):
            return
        link = kerov.read_sync_link("Paste the Overal-Tun kerov:// link from Iran:")
        if not link:
            return
        cfg = kerov.decode_link(link, "kerov")
        if cfg.get("engine") != "overal" or cfg.get("iran_ip") != iran or cfg.get("balance_local"):
            raise ValueError("Select a standalone Overal-Tun link from the Iran IP analyzed.")
        kerov._protect_instance_name(cfg["name"])
        cfg["foreign_ip"] = foreign
        if kerov.preview_config(cfg,"foreign"):
            service = overal.deploy(cfg,"foreign",kerov.encode_link("kerov",cfg))
            kerov.console.print(kerov.Text(f"Started {service}", style=kerov.OK_C))
        return
    if not kerov.Confirm.ask("Create the recommended Overal-Tun tunnel?", default=False):
        return
    name = kerov.Prompt.ask("Tunnel Instance Name",default="smart-"+best["transport"]).strip()
    kerov._protect_instance_name(name)
    cfg = kerov.wizard_overal(name, iran, transport=best["transport"], foreign_ip=foreign,
        recommendation={**best, "port":facts["port"], "domain":domain if facts["dns"] else ""})
    target, bundle = cfg.pop("_overal_ssh_target", None), cfg.pop("_overal_ssh_bundle", "")
    link = kerov.iran_sync_link(cfg)
    if not kerov.preview_config(cfg,"iran"):
        return
    service = overal.deploy(cfg,"iran",link)
    kerov.console.print(kerov.Text(f"Started {service}", style=kerov.OK_C))
    kerov.print_copyable_link("OVERAL-TUN SYNC LINK",link,"Apply this link on Foreign.")
    if target:
        try:
            kerov.console.print(kerov.Text(overal.pair_ssh(cfg,target,bundle), style=kerov.OK_C))
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
            raise RuntimeError(f"Iran started. Apply the link manually on Foreign. {kerov.operation_error(error)}") from error
