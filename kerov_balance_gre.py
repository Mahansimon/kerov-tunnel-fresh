"""Private, IPsec-protected GRETAP adapter for the TCP balancer."""
import asyncio
from contextlib import ExitStack
import fcntl
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import struct
import subprocess
import sys

import kerov

ENGINE = "gretap-ipsec"
TRANSPORT = "gretap-l2/ikev2"
VICI_SOCKETS = ("/run/charon.vici", "/run/strongswan/charon.vici")
LOOPBACK = "127.0.0.1"


def run(*args, check=True):
    result = subprocess.run(args, text=True, capture_output=True, timeout=7)
    if check and result.returncode:
        raise RuntimeError(result.stderr.strip() or f"{args[0]} failed.")
    return result


def sized(value, size):
    value = value if isinstance(value, bytes) else str(value).encode()
    return len(value).to_bytes(size, "big") + value


def vici_message(fields):
    result = bytearray()
    for name, value in fields.items():
        field = sized(name, 1)
        if isinstance(value, dict):
            result += b"\x01" + field + vici_message(value) + b"\x02"
        elif isinstance(value, list):
            result += b"\x04" + field + b"".join(b"\x05" + sized(item, 2) for item in value) + b"\x06"
        else:
            result += b"\x03" + field + sized(value, 2)
    return bytes(result)


def vici(command, fields, *, checked=True):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(4)
        for path in VICI_SOCKETS:
            try:
                conn.connect(path)
                break
            except (FileNotFoundError, ConnectionRefusedError):
                continue
        else:
            raise OSError("The charon VICI socket is missing or inactive.")
        payload = b"\x00" + sized(command, 1) + vici_message(fields)
        conn.sendall(sized(payload, 4))
        size, = struct.unpack("!I", kerov._bench_read_exact(conn, 4))
        if not 1 <= size <= 65536:
            raise RuntimeError("Invalid StrongSwan VICI response size.")
        response = kerov._bench_read_exact(conn, size)
    if response[0] != 1:
        raise RuntimeError(f"StrongSwan does not support VICI command {command}.")
    if checked and command != "version" and b"\x03\x07success\x00\x03yes" not in response:
        raise RuntimeError(f"StrongSwan rejected {command}. Inspect the StrongSwan journal.")
    return response


def problem():
    missing = [tool for tool in ("ip", "iptables") if not shutil.which(tool)]
    if missing:
        return "GRE/IPsec requires " + ", ".join(missing) + "."
    try:
        vici("version", {})
    except PermissionError:
        return "Permission denied on the StrongSwan VICI socket. Run Kerov as root."
    except (OSError, EOFError, RuntimeError) as error:
        return f"StrongSwan VICI is unavailable: {error} Check that charon is running with the vici plugin loaded."
    return ""


def settings(cfg, side):
    if side not in ("iran", "foreign"):
        raise ValueError("Invalid GRE/IPsec role.")
    key = bytes.fromhex(kerov._added_secret(cfg["psk"], 64))
    digest = hashlib.sha256(key + cfg["name"].encode()).digest()
    peer = "foreign" if side == "iran" else "iran"
    addresses = {}
    subnet = ipaddress.IPv4Network(f"10.253.{digest[0]}.{digest[1] & 252}/30")
    for role, host in zip(("iran", "foreign"), subnet.hosts()):
        addresses[role] = str(host)
    public = str(ipaddress.IPv4Address(cfg[f"{side}_ip"]))
    remote_public = str(ipaddress.IPv4Address(cfg[f"{peer}_ip"]))
    identity = f'{cfg["name"]}.{side}.kerov'
    remote_identity = f'{cfg["name"]}.{peer}.kerov'
    interface = "kgt" + digest.hex()[4:15]
    gre_key = int.from_bytes(digest[8:12], "big") or 1
    return subnet, addresses[side], addresses[peer], public, remote_public, identity, remote_identity, interface, gre_key


def connection(cfg, side):
    _, _, _, local, remote, identity, remote_identity, _, _ = settings(cfg, side)
    return {"version":2, "local_addrs":[local], "remote_addrs":[remote],
            "proposals":["aes256gcm16-prfsha256-ecp256"], "encap":"yes", "mobike":"no",
            "dpd_delay":"10s", "local":{"auth":"psk","id":identity},
            "remote":{"auth":"psk","id":remote_identity},
            "children":{cfg["name"]:{"mode":"transport", "local_ts":[f"{local}/32[gre]"],
                         "remote_ts":[f"{remote}/32[gre]"], "esp_proposals":["aes256gcm16"],
                         "start_action":"trap" if side == "iran" else "none",
                         "dpd_action":"trap" if side == "iran" else "clear"}}}


def setup(cfg, side, cleanup):
    subnet, local, _, public, peer, identity, remote_identity, interface, gre_key = settings(cfg, side)
    name = cfg["name"]
    routes = json.loads(run("ip","-j","-4","route","get",peer).stdout)
    if public == peer or not routes or routes[0].get("prefsrc") != public:
        raise RuntimeError("GRE/IPsec requires the pairing IPv4 to be assigned locally on each server (no NAT).")
    # Keep one transport-mode GRE selector per peer pair and retain ownership until shutdown.
    locks = Path("/run/kerov-gre")
    locks.mkdir(mode=0o700, exist_ok=True)
    pair_lock = cleanup.enter_context((locks / f"{public}-{peer}.lock").open("a"))
    try:
        fcntl.flock(pair_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as error:
        raise RuntimeError("A Kerov GRE/IPsec path for this peer is already running.") from error
    peer_links = json.loads(run("ip","-j","-d","link","show","type","gretap").stdout)
    for link in peer_links:
        info = link.get("linkinfo",{}).get("info_data",{})
        if info.get("remote") == peer:
            raise RuntimeError("An existing GRETAP interface already uses this peer.")
    policy = run("ip","xfrm","policy","get","src",f"{public}/32","dst",f"{peer}/32","proto","gre","dir","out",check=False)
    if not policy.returncode:
        raise RuntimeError("This peer pair already has an IPsec GRE policy.")
    routes = json.loads(run("ip","-j","-4","route","show","table","all","match",str(subnet)).stdout)
    for route in routes:
        destination = route.get("dst", "default")
        if destination != "default" and subnet.overlaps(ipaddress.IPv4Network(destination, strict=False)):
            raise RuntimeError("The chosen GRE/IPsec private subnet is already routed locally.")

    # Drop plain GRE even during startup, rekeying or daemon failure.
    guard = ["iptables","-w","4","-t","filter"]
    for chain, direction, source, destination in (("OUTPUT","out",public,peer),("INPUT","in",peer,public)):
        rule = [chain,"-p","gre","-s",source,"-d",destination,"-m","policy","--dir",direction,
                "--pol","none","-m","comment","--comment",name,"-j","DROP"]
        run(*guard,"-I",*rule)
        cleanup.callback(run,*guard,"-D",*rule,check=False)

    vici("load-shared", dict(id=name, type="IKE", data=bytes.fromhex(cfg["psk"]), owners=[identity,remote_identity]))
    cleanup.callback(vici, "unload-shared", {"id":name}, checked=False)
    vici("load-conn", {name:connection(cfg, side)})
    cleanup.callback(vici, "unload-conn", {"name":name}, checked=False)
    cleanup.callback(vici, "terminate", {"ike":name,"force":"yes","timeout":"1000"}, checked=False)
    run("ip","link","add",interface,"type","gretap","local",public,"remote",peer,"key",str(gre_key),"ttl","64")
    cleanup.callback(run,"ip","link","del",interface,check=False)
    run("ip","address","add",f"{local}/30","dev",interface)
    run("ip","link","set",interface,"mtu","1350","up")
    if side == "iran":
        vici("initiate", {"child":name,"timeout":"-1"})


async def pump(reader, writer):
    while chunk := await reader.read(65536):
        writer.write(chunk)
        await writer.drain()
    writer.write_eof()


async def proxy(reader, writer, address, port, device, source):
    downstream = None
    try:
        if device:
            conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                conn.setblocking(False)
                conn.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, device.encode() + b"\0")
                conn.bind((source, 0))
                await asyncio.wait_for(asyncio.get_running_loop().sock_connect(conn, (address, port)), 5)
                downstream_reader, downstream = await asyncio.open_connection(sock=conn)
            except BaseException:
                conn.close()
                raise
        else:
            downstream_reader, downstream = await asyncio.wait_for(asyncio.open_connection(address,port), 5)
        tasks = [asyncio.create_task(pump(reader,downstream)),
                 asyncio.create_task(pump(downstream_reader,writer))]
        try:
            await asyncio.gather(*tasks)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
    except (OSError, TimeoutError):
        pass
    finally:
        writer.close()
        if downstream:
            downstream.close()


async def serve(cfg, side):
    _, local, peer, _, _, _, _, device, _ = settings(cfg, side)
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)
    with ExitStack() as cleanup:
        setup(cfg, side, cleanup)
        servers = []
        try:
            for mapping in cfg["ports"]:
                port = mapping["bind"]
                if side == "iran":
                    address, target, via = peer, port, device
                else:
                    address, target, via = LOOPBACK, mapping["target"], None
                def handle(reader,writer,address=address,target=target,via=via):
                    return proxy(reader,writer,address,target,via,local)
                if side == "iran":
                    servers.append(await asyncio.start_server(handle, LOOPBACK, port))
                else:
                    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    try:
                        listener.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, device.encode() + b"\0")
                        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                        listener.bind((local,port))
                        listener.listen()
                        servers.append(await asyncio.start_server(handle, sock=listener))
                    except BaseException:
                        listener.close()
                        raise
            notify = os.getenv("NOTIFY_SOCKET")
            if notify:
                with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
                    sock.sendto(b"READY=1", "\0" + notify[1:] if notify.startswith("@") else notify)
            print("GRE/IPsec relay ready.", flush=True)
            await stop.wait()
        finally:
            for server in servers:
                server.close()
            for server in servers:
                await server.wait_closed()


if __name__ == "__main__":
    try:
        asyncio.run(serve(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2]))
    except (OSError, RuntimeError, ValueError, EOFError, subprocess.SubprocessError) as error:
        print(f"GRE/IPsec: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
