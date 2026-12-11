"""Shared policy for measurement, interface allocation and health reporting."""
import statistics
import hashlib
import math
import re
from pathlib import Path


def device_name(prefix, name):
    """Keep short legacy names. Long names use a separate 48-bit namespace."""
    if len(name) <= (6 if prefix in ("bh","sp") else 8):
        return prefix + name
    return prefix + hashlib.sha256(name.encode("ascii")).hexdigest()[:12]


def echo_stats(samples, lost=0):
    ordered = sorted(samples)
    count = len(ordered)
    position = (count - 1) * .95
    lo = int(position)
    p95 = ordered[lo] + (ordered[min(lo+1, count-1)] - ordered[lo]) * (position-lo)
    jitter = sum(abs(a-b) for a,b in zip(samples, samples[1:])) / max(count-1, 1)
    return dict(rtt=statistics.median(ordered), p95=p95, jitter=jitter,
                loss=100 * lost / (count+lost), attempts=count+lost, replies=count)


def delay_cost(row):
    median = row["rtt"]
    return median + .5 * max(0, row.get("p95", median)-median) + row.get("jitter", 0)


def combine_runs(runs):
    """Keep run-level medians, worst tail and relative throughput dispersion."""
    result = dict(runs[0], rounds=len(runs))
    for field in ("rtt", "jitter", "mbps", "ul_mbps"):
        if field in result:
            result[field] = statistics.median(r[field] for r in runs)
    result["p95"] = max(r.get("p95", r["rtt"]) for r in runs)
    for field in ("attempts", "replies", "authenticated"):
        if field in result:
            result[field] = sum(r[field] for r in runs)
    if result.get("attempts"):
        result["loss"] = 100 * (result["attempts"]-result["replies"]) / result["attempts"]
    result["spread"] = 0
    for field in ("mbps", "ul_mbps"):
        if result.get(field):
            rates = [r[field] for r in runs]
            result["spread"] = max(result["spread"], 1 - min(rates)/max(rates))
    if result.get("udp"):
        result["udp"] = combine_runs([r["udp"] for r in runs])
    return result


def bench_rank(row):
    down, up = row["mbps"], row.get("ul_mbps", 0)
    latency = delay_cost(row)
    if not all(math.isfinite(x) and x >= 0 for x in (down, up, latency)):
        return -1
    if row.get("replies", 12) < 8 or row.get("display_status") != "OK" or row.get("loss") != 0:
        return -1
    if down > 0 and up > 0:
        return 1 + (2 * down * up / (down + up)) / (1 + latency / 100) / (1 + row.get("spread", 0))
    if not down and not up and (row.get("udp") or {}).get("authenticated", 0) >= 3:
        return 1 / (1 + latency / 100)
    return -1


def link_rates(rates, root=Path("/sys/class/net"), routes=Path("/proc/net/route")):
    """Prefer hardware counters, then the lowest-metric default route in a VM."""
    hardware = [key for key in rates if (root / key / "device").exists()]
    if hardware:
        return [rates[k] for k in hardware if rates[k]]
    try:
        rows = [s.split() for s in routes.read_text().splitlines()[1:]]
        candidates = [(int(r[6]),r[0]) for r in rows if len(r)>7 and r[1]==r[7]=="00000000"
                      and int(r[3],16)&1 and r[0] in rates]
        if candidates:
            sample = rates[min(candidates)[1]]
            return [sample] if sample else []
    except (OSError, ValueError):
        pass
    return [v for k,v in rates.items() if v and re.match(r"^(?:eth\d|en[a-z]|ens\d)",k)]


class WatchState:
    def __init__(self):
        self.since = {}
        self.last = {}

    def ready(self, service, condition, now, grace=90):
        if not condition:
            self.since.pop(service, None)
            return False
        old, start = self.since.setdefault(service, (condition, now))
        if old != condition:
            self.since[service] = (condition, now)
            start = now
        if now - start < grace or now - self.last.get(service, -100000) < 300:
            return False
        self.last[service] = now
        return True


def sync_envelope(value, password, *, decrypt=False):
    """Portable AES-GCM envelope. Cleartext metadata remains local to each host."""
    import base64
    import secrets
    try:
        from cryptography.exceptions import InvalidTag
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        raise ValueError("Install python3-cryptography for protected links.") from None
    if not 12 <= len(password) <= 256:
        raise ValueError("Use a passphrase of 12 to 256 characters.")
    header = "kerov-sealed://"
    if decrypt:
        if not value.startswith(header) or len(value)>140000:
            raise ValueError("Invalid protected link.")
        data = base64.b64decode(value[len(header):], altchars=b"-_",validate=True)
        if len(data)<45:
            raise ValueError("Incomplete protected link.")
        salt, nonce = data[:16], data[16:28]
    else:
        if not value.startswith("kerov://"):
            raise ValueError("Expected a tunnel sync link.")
        salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    cipher = AESGCM(hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000, 32))
    if decrypt:
        try:
            plain = cipher.decrypt(nonce,data[28:],header.encode()).decode("ascii")
        except (InvalidTag, UnicodeError):
            raise ValueError("Wrong passphrase or damaged link.") from None
        if not plain.startswith("kerov://"):
            raise ValueError("Invalid protected settings.")
        return plain
    return header + base64.urlsafe_b64encode(salt+nonce+cipher.encrypt(nonce,value.encode(),header.encode())).decode()


# A bounded, authenticated UDP sample for temporary loopback test endpoints.
# Each data packet can produce at most one reply of the same size.
UDP_SIZE = 1000
UDP_COUNT = 256


def sample_response(packet, key, received):
    import hmac
    if len(packet) != UDP_SIZE or not packet.startswith(b"KS1Q"):
        return
    if not hmac.compare_digest(packet[-32:], hmac.digest(key, packet[:-32], "sha256")):
        return
    seq = int.from_bytes(packet[4:6], "big")
    if seq >= UDP_COUNT or seq in received:
        return
    received.add(seq)
    payload = b"KS1R"+packet[4:6]+len(received).to_bytes(2,"big")+packet[8:-32]
    return payload+hmac.digest(key,payload,"sha256")


def udp_sample(port, key):
    """Measure delivered data in a short paced echo exchange, not link capacity."""
    import hmac, select, socket, time, secrets
    seen, confirmed = set(), 0
    nonce = secrets.token_bytes(12)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect(("127.0.0.1",port))
        sock.setblocking(False)
        start = time.monotonic()
        seq = 0
        next_send = start
        while time.monotonic() < start+1.6 and len(seen)<UDP_COUNT:
            now = time.monotonic()
            if now >= next_send and seq < UDP_COUNT:
                payload = b"KS1Q"+seq.to_bytes(2,"big")+b"00"+nonce+secrets.token_bytes(UDP_SIZE-52)
                sock.send(payload+hmac.digest(key,payload,"sha256"))
                seq += 1
                next_send = now+.001
            delay = max(0,next_send-time.monotonic()) if seq < UDP_COUNT else .02
            if select.select([sock],[],[],delay)[0]:
                packet = sock.recv(UDP_SIZE+1)
                if (len(packet)==UDP_SIZE and packet.startswith(b"KS1R") and packet[8:20]==nonce
                        and hmac.compare_digest(packet[-32:], hmac.digest(key,packet[:-32],"sha256"))):
                    index = int.from_bytes(packet[4:6],"big")
                    if index < seq:
                        seen.add(index)
                        confirmed = max(confirmed, min(seq,int.from_bytes(packet[6:8],"big")))
        elapsed = time.monotonic()-start
    if not seen:
        return {}
    scale = UDP_SIZE*8/1e6/elapsed
    return dict(sampleDown=round(len(seen)*scale,3), sampleUp=round(confirmed*scale,3),
                samplePackets=len(seen), sampleSent=seq)


def udp_note(metrics):
    if metrics.get("samplePackets"):
        return ("UDP echo sample (paced, not peak capacity): "
                f"↓ {metrics['sampleDown']} / ↑ {metrics['sampleUp']} Mbps "
                f"({metrics['samplePackets']}/{metrics['sampleSent']} replies)")
    return "Authenticated UDP echo only. No throughput sample."
