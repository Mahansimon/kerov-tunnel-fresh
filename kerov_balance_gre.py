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
import tempfile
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


def ctunnel_frp_env(cfg, side, native):
    method = cfg["transport"]
    if (method not in kerov.CTUNNEL_BALANCE_FRP or cfg["direction"] != "reverse"
            or side not in ("iran", "foreign") or not all(p["proto"] == "tcp" for p in cfg["ports"])):
        raise ValueError("Invalid C-Tunnel FRP TCP route.")
    suffix = int(cfg["name"].rsplit("-", 1)[1])
    if not 1 <= suffix <= 99:
        raise ValueError("Invalid C-Tunnel FRP route index.")
    index = 150 + suffix
    inner = f"10.252.{index}"
    local_host, peer_host = (1, 2) if side == "iran" else (2, 1)
    local, peer = f"{inner}.{local_host}", f"{inner}.{peer_host}"
    outer_local, outer_peer = f"172.31.{index}.{local_host}", f"172.31.{index}.{peer_host}"
    other = "foreign" if side == "iran" else "iran"
    address = str(ipaddress.IPv4Address(cfg[f"{side}_ip"]))
    remote = str(ipaddress.IPv4Address(cfg[f"{other}_ip"]))
    values = dict(NAME=native, INDEX=index, DEV=f"ct-{native}", ROLE="iran" if side == "iran" else "kharej",
                  KIND=method.removeprefix("frp+"), LOCAL_IP=address, REMOTE_IP=remote,
                  TUN_LOCAL4=local, TUN_REMOTE4=peer, CARRIER_LOCAL6=f"fd77:{index:x}::{local_host}",
                  CARRIER_REMOTE6=f"fd77:{index:x}::{peer_host}",
                  PORT=int(cfg["tunnel_port"]), MTU=1350, SECRET=kerov._added_secret(cfg["psk"], 64),
                  GRE_KEY=index*16, LANES=1, REVERSE=1, PROFILE="eco", FORWARDS="")
    return values, (local, peer, outer_local, outer_peer)


async def relay_group(cfg, side, local, peer, device, stop, process=None):
    if process is not None:
        await asyncio.sleep(.35)
        if process.returncode is not None:
            raise RuntimeError(f"C-Tunnel FRP engine exited with status {process.returncode}.")
    from kerov_balance import ready
    servers = []
    try:
        for mapping in cfg["ports"]:
            port = mapping["bind"]
            if side == "iran":
                address, target, via = peer, port, device
            else:
                address, target, via = LOOPBACK, mapping["target"], None
            def handle(reader, writer, address=address, target=target, via=via):
                return proxy(reader, writer, address, target, via, local)
            if side == "iran":
                servers.append(await asyncio.start_server(handle, LOOPBACK, port))
            else:
                listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                try:
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, device.encode() + b"\0")
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    listener.bind((local, port))
                    listener.listen()
                    servers.append(await asyncio.start_server(handle, sock=listener))
                except BaseException:
                    listener.close()
                    raise
        ready()
        print("TCP relay ready.", flush=True)
        if process is None:
            await stop.wait()
        else:
            waiters = [asyncio.create_task(stop.wait()), asyncio.create_task(process.wait())]
            try:
                await asyncio.wait(waiters, return_when=asyncio.FIRST_COMPLETED)
                if not stop.is_set():
                    raise RuntimeError(f"C-Tunnel FRP engine exited with status {process.returncode}.")
            finally:
                for waiter in waiters:
                    waiter.cancel()
                await asyncio.gather(*waiters, return_exceptions=True)
    finally:
        for server in servers:
            server.close()
        await asyncio.gather(*(server.wait_closed() for server in servers))


async def ctunnel_frp(cfg, side, stop, cleanup):
    import re
    from kerov_balance_auto import core_binary, frp_problem

    if not re.fullmatch(r"kb-[a-f0-9]{12}-[1-9][0-9]?", cfg["name"]):
        raise ValueError("Invalid Kerov FRP route name.")
    if problem := frp_problem():
        raise RuntimeError(problem)
    native = "f" + hashlib.sha256(cfg["name"].encode()).hexdigest()[:8]
    values, addresses = ctunnel_frp_env(cfg, side, native)
    local, peer, outer_local, outer_peer = addresses
    device = values["DEV"]
    locks = Path("/run/kerov-frp")
    locks.mkdir(mode=0o700, exist_ok=True)
    lease = cleanup.enter_context((locks / f'{values["INDEX"]}.lock').open("a"))
    try:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as error:
        raise RuntimeError("The selected C-Tunnel FRP subnet is already in use.") from error
    links = json.loads(run("ip", "-j", "address", "show").stdout)
    for link in links:
        if link["ifname"] == device or link["ifname"].startswith(device + "-"):
            raise RuntimeError("The C-Tunnel FRP interface already exists.")
        for item in link.get("addr_info", []):
            if item.get("local") in addresses or item.get("peer") in addresses:
                raise RuntimeError("The chosen C-Tunnel FRP point-to-point addresses are already in use.")
    for address in (peer, outer_peer):
        routes = json.loads(run("ip","-j","-4","route","show","table","all","exact",f"{address}/32").stdout)
        if routes:
            raise RuntimeError("A local route already uses the C-Tunnel FRP peer address.")
    directory = Path(cleanup.enter_context(tempfile.TemporaryDirectory(prefix="frp-", dir=locks)))
    (directory / "tunnels").mkdir(mode=0o700)
    env_file = directory / "tunnels" / (native + ".env")
    kerov._write_private(env_file, "".join(f'{key}="{value}"\n' for key, value in values.items()))
    env = dict(os.environ, CT_DIR=str(directory))
    helper = str(kerov.CTUNNEL_HELPER)
    cleanup.callback(subprocess.run, [helper, "down", native], env=env, timeout=30, check=False)
    started = subprocess.run([helper, "up", native], env=env, timeout=40, capture_output=True, text=True)
    if started.returncode:
        raise RuntimeError(started.stderr.strip() or "C-Tunnel could not create the FRP interfaces.")
    process = await asyncio.create_subprocess_exec(core_binary("ctunnel"), "-config", str(env_file))
    try:
        await relay_group(cfg, side, local, peer, device, stop, process)
    finally:
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), 3)
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()


async def serve(cfg, side):
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)
    with ExitStack() as cleanup:
        if cfg["engine"] == "ctunnel":
            await ctunnel_frp(cfg, side, stop, cleanup)
        else:
            _, local, peer, _, _, _, _, device, _ = settings(cfg, side)
            setup(cfg, side, cleanup)
            await relay_group(cfg, side, local, peer, device, stop)


if __name__ == "__main__":
    try:
        asyncio.run(serve(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2]))
    except (OSError, RuntimeError, ValueError, EOFError, subprocess.SubprocessError) as error:
        print(f"Kerov relay: {error}", file=sys.stderr, flush=True)
        sys.exit(1)
