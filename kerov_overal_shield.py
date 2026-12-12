#!/usr/bin/env python3
"""
Over-Tun v6.0 Built-in Anti-DPI Packet Spoof Shield
Intercepts ONLY outgoing TLS ClientHello packets (first 5 packets of each tunnel flow via NFQUEUE)
1) Injects a Fake TLS ClientHello with whitelisted decoy SNI + low TTL + optional Bad TCP Checksum
2) Splits the real TLS ClientHello right inside the SNI hostname into 2 valid TCP segments
Integrated from ibooplay/Overal-Tun dcf8a9e125789b2413f0f8a445ade572a7b0e3a6.
"""
import json, os, sys, socket, struct, signal, time

NETLINK_NETFILTER = 12
NFNL_SUBSYS_QUEUE = 3
NFQNL_MSG_PACKET = 0
NFQNL_MSG_VERDICT = 1
NFQNL_MSG_CONFIG = 2
NLM_F_REQUEST = 1
NLM_F_ACK = 4
NFQA_PACKET_HDR = 1
NFQA_VERDICT_HDR = 2
NFQA_PAYLOAD = 10
NFQA_CFG_CMD = 1
NFQA_CFG_PARAMS = 2
NFQA_CFG_MASK = 4
NFQA_CFG_FLAGS = 5
NFQNL_CFG_CMD_BIND = 1
NFQNL_CFG_CMD_PF_BIND = 3
NFQNL_CFG_CMD_PF_UNBIND = 4
NFQNL_COPY_PACKET = 2
NFQA_CFG_F_FAIL_OPEN = 1
NF_DROP = 0
NF_ACCEPT = 1
SOL_NETLINK = 270
NETLINK_NO_ENOBUFS = 5
SO_MARK = 36
MARK_VAL = 0x40000000

def load_cfg(path):
    d = {'SPOOF_MODE': 'combo', 'SPOOF_SNI': 'www.aparat.com', 'SPOOF_TTL': '4', 'SPOOF_BADSUM': '1', 'SPOOF_QNUM': '200'}
    try:
        for line in open(path):
            line = line.strip()
            if '=' in line and not line.startswith('#'):
                k, v = line.split('=', 1)
                d[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return d

def ip_checksum(data: bytes) -> int:
    if len(data) % 2:
        data += b'\x00'
    s = sum(struct.unpack('!%dH' % (len(data) // 2), data))
    while s >> 16:
        s = (s & 0xffff) + (s >> 16)
    return (~s) & 0xffff

def tcp_checksum(src_ip: bytes, dst_ip: bytes, tcp_seg: bytes) -> int:
    pseudo = struct.pack('!4s4sBBH', src_ip, dst_ip, 0, socket.IPPROTO_TCP, len(tcp_seg))
    return ip_checksum(pseudo + tcp_seg)

def build_fake_client_hello(sni: str) -> bytes:
    host = sni.encode('ascii', errors='ignore')[:120] or b'www.aparat.com'
    sni_entry = struct.pack('!BH', 0, len(host)) + host
    sni_list = struct.pack('!H', len(sni_entry)) + sni_entry
    ext_sni = struct.pack('!HH', 0x0000, len(sni_list)) + sni_list
    ext_ver = struct.pack('!HHBHH', 0x002b, 5, 4, 0x0304, 0x0303)
    exts = ext_sni + ext_ver
    ciphers = struct.pack('!H5H', 10, 0x1301, 0x1302, 0x1303, 0xc02f, 0xc02b)
    body = (
        struct.pack('!H', 0x0303) +
        os.urandom(32) +
        b'\x00' +
        ciphers +
        b'\x01\x00' +
        struct.pack('!H', len(exts)) + exts
    )
    hs = struct.pack('!B', 1) + struct.pack('!I', len(body))[1:] + body
    return struct.pack('!BHH', 0x16, 0x0301, len(hs)) + hs

def find_sni_split(payload: bytes) -> int:
    if len(payload) < 48 or payload[0] != 0x16 or payload[1] != 0x03 or payload[5] != 0x01:
        return 0
    try:
        pos = 5 + 4 + 2 + 32
        if pos >= len(payload): return 2
        sid_len = payload[pos]; pos += 1 + sid_len
        if pos + 2 > len(payload): return 2
        cs_len = struct.unpack('!H', payload[pos:pos+2])[0]; pos += 2 + cs_len
        if pos + 1 > len(payload): return 2
        cm_len = payload[pos]; pos += 1 + cm_len
        if pos + 2 > len(payload): return 2
        ext_end = min(len(payload), pos + 2 + struct.unpack('!H', payload[pos:pos+2])[0])
        pos += 2
        while pos + 4 <= ext_end:
            etype, elen = struct.unpack('!HH', payload[pos:pos+4])
            pos += 4
            if etype == 0x0000 and elen >= 7 and pos + 5 <= ext_end:
                hlen = struct.unpack('!H', payload[pos+3:pos+5])[0]
                if hlen >= 3 and pos + 5 + hlen <= ext_end:
                    return pos + 5 + (hlen // 2)
            pos += elen
    except Exception:
        pass
    return min(2, len(payload) - 1)

def rebuild_ipv4_tcp(orig_pkt: bytes, new_payload: bytes, seq_delta: int = 0,
                     override_ttl: int = 0, bad_csum: bool = False, ip_id_delta: int = 0,
                     clear_psh: bool = False) -> bytes:
    ihl = (orig_pkt[0] & 0x0f) * 4
    ip_hdr = bytearray(orig_pkt[:ihl])
    tcp_off = ((orig_pkt[ihl + 12] >> 4) & 0x0f) * 4
    tcp_hdr = bytearray(orig_pkt[ihl:ihl + tcp_off])
    tot_len = ihl + tcp_off + len(new_payload)
    struct.pack_into('!H', ip_hdr, 2, tot_len)
    orig_id = struct.unpack('!H', ip_hdr[4:6])[0]
    struct.pack_into('!H', ip_hdr, 4, (orig_id + ip_id_delta) & 0xffff)
    if override_ttl > 0:
        ip_hdr[8] = override_ttl & 0xff
    ip_hdr[10] = 0; ip_hdr[11] = 0
    struct.pack_into('!H', ip_hdr, 10, ip_checksum(bytes(ip_hdr)))
    orig_seq = struct.unpack('!I', tcp_hdr[4:8])[0]
    struct.pack_into('!I', tcp_hdr, 4, (orig_seq + seq_delta) & 0xffffffff)
    if clear_psh:
        tcp_hdr[13] &= ~0x08
    tcp_hdr[16] = 0; tcp_hdr[17] = 0
    csum = tcp_checksum(bytes(ip_hdr[12:16]), bytes(ip_hdr[16:20]), bytes(tcp_hdr) + new_payload)
    if bad_csum:
        csum ^= 0x5a5a
    struct.pack_into('!H', tcp_hdr, 16, csum)
    return bytes(ip_hdr) + bytes(tcp_hdr) + new_payload

def nla(atype: int, payload: bytes) -> bytes:
    nlen = 4 + len(payload)
    pad = (4 - (nlen % 4)) % 4
    return struct.pack('=HH', nlen, atype) + payload + (b'\x00' * pad)

def nl_send(sock, msg_type: int, qnum: int, attrs: bytes, seq: int, family: int = 0, ack: bool = False):
    nfgen = struct.pack('!BBH', family, 0, qnum)
    flags = NLM_F_REQUEST | (NLM_F_ACK if ack else 0)
    nltype = (NFNL_SUBSYS_QUEUE << 8) | msg_type
    total = 16 + len(nfgen) + len(attrs)
    hdr = struct.pack('=IHHII', total, nltype, flags, seq, 0)
    sock.send(hdr + nfgen + attrs)

def parse_nlas(buf: bytes):
    res = {}
    off = 0
    n = len(buf)
    while off + 4 <= n:
        alen, atype = struct.unpack_from('=HH', buf, off)
        if alen < 4 or off + alen > n:
            break
        res[atype & 0x7fff] = buf[off + 4:off + alen]
        off += (alen + 3) & ~3
    return res

def main():
    cfg = load_cfg(sys.argv[1])
    mode = cfg.get('SPOOF_MODE', 'combo')
    sni = cfg.get('SPOOF_SNI', 'www.aparat.com')
    ttl = max(1, min(15, int(cfg.get('SPOOF_TTL', '4') or 4)))
    badsum = cfg.get('SPOOF_BADSUM', '1') == '1'
    qnum = int(cfg.get('SPOOF_QNUM', '200') or 200)

    raw = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_RAW)
    raw.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
    raw.setsockopt(socket.SOL_SOCKET, SO_MARK, MARK_VAL)

    nl = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_NETFILTER)
    nl.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1048576)
    try:
        nl.setsockopt(SOL_NETLINK, NETLINK_NO_ENOBUFS, 1)
    except OSError:
        pass
    nl.bind((0, 0))

    seq = 1
    nl.settimeout(3.0)
    config_messages = (
        nla(NFQA_CFG_CMD, struct.pack('!BBH', NFQNL_CFG_CMD_BIND, 0, 0)),
        nla(NFQA_CFG_PARAMS, struct.pack('!IB', 65535, NFQNL_COPY_PACKET)),
        nla(NFQA_CFG_MASK, struct.pack('!I', NFQA_CFG_F_FAIL_OPEN))
        + nla(NFQA_CFG_FLAGS, struct.pack('!I', NFQA_CFG_F_FAIL_OPEN)),
    )
    for attrs in config_messages:
        nl_send(nl, NFQNL_MSG_CONFIG, qnum, attrs, seq, ack=True)
        response = nl.recv(65535)
        _, code, _, reply_seq, _ = struct.unpack_from('=IHHII', response)
        status, = struct.unpack_from('=i', response, 16)
        if code != 2 or reply_seq != seq or status:
            raise OSError(abs(status), "Overal-Tun NFQUEUE configuration failed")
        seq += 1

    stats_path = sys.argv[2]
    st = {'inspected': 0, 'fake_sent': 0, 'frag_sent': 0, 'started': int(time.time()), 'updated': int(time.time()),
          'mode': mode, 'sni': sni, 'ttl': ttl, 'badsum': badsum}
    last_flush = 0.0
    def flush_stats(force=False):
        nonlocal last_flush
        now = time.time()
        if not force and now - last_flush < 0.5:
            return
        last_flush = now
        st['updated'] = int(now)
        try:
            tmp = stats_path + '.tmp'
            with open(tmp, 'w') as f:
                json.dump(st, f, separators=(',', ':'))
            os.replace(tmp, stats_path)
        except OSError:
            pass

    print(f"[OK] Over-Tun DPI Spoof Shield v6.0 started: queue=#{qnum} mode={mode} decoy_sni={sni} ttl={ttl} badsum={badsum} fail_open=ON", flush=True)
    flush_stats(True)
    nl.settimeout(3.0)
    last_log_t = 0.0
    running = True
    def _stop(*_):
        nonlocal running
        running = False
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    while running:
        try:
            buf = nl.recv(65535)
        except socket.timeout:
            flush_stats(force=(st['fake_sent'] + st['frag_sent']) <= 30)
            continue
        except OSError:
            continue
        off = 0
        blen = len(buf)
        while off + 16 <= blen:
            nl_len, nl_type, _, _, _ = struct.unpack_from('=IHHII', buf, off)
            if nl_len < 16 or off + nl_len > blen:
                break
            if nl_type == ((NFNL_SUBSYS_QUEUE << 8) | NFQNL_MSG_PACKET):
                attrs = parse_nlas(buf[off + 20:off + nl_len])
                phdr = attrs.get(NFQA_PACKET_HDR)
                pkt = attrs.get(NFQA_PAYLOAD)
                if phdr and len(phdr) >= 4:
                    pkt_id = struct.unpack('!I', phdr[:4])[0]
                    verdict = NF_ACCEPT
                    st['inspected'] += 1
                    if (pkt and len(pkt) >= 40 and (pkt[0] >> 4) == 4 and pkt[9] == 6
                            and socket.inet_ntoa(pkt[16:20]) == cfg['SPOOF_PEER']):
                        ihl = (pkt[0] & 0x0f) * 4
                        if len(pkt) >= ihl + 20:
                            tcp_off = ((pkt[ihl + 12] >> 4) & 0x0f) * 4
                            if len(pkt) > ihl + tcp_off + 48:
                                payload = pkt[ihl + tcp_off:]
                                split_at = find_sni_split(payload)
                                if split_at > 0:
                                    dst_str = socket.inet_ntoa(pkt[16:20])
                                    try:
                                        if mode in ('combo', 'fake'):
                                            fake_ch = build_fake_client_hello(sni)
                                            pf = rebuild_ipv4_tcp(pkt, fake_ch, seq_delta=0, override_ttl=ttl, bad_csum=badsum, ip_id_delta=1)
                                            raw.sendto(pf, (dst_str, 0))
                                            st['fake_sent'] += 1
                                        if mode in ('combo', 'frag'):
                                            p1 = rebuild_ipv4_tcp(pkt, payload[:split_at], seq_delta=0, ip_id_delta=2, clear_psh=True)
                                            p2 = rebuild_ipv4_tcp(pkt, payload[split_at:], seq_delta=split_at, ip_id_delta=3)
                                            raw.sendto(p1, (dst_str, 0))
                                            raw.sendto(p2, (dst_str, 0))
                                            st['frag_sent'] += 1
                                            verdict = NF_DROP
                                        now_l = time.time()
                                        if st['fake_sent'] + st['frag_sent'] <= 5 or now_l - last_log_t >= 30.0:
                                            last_log_t = now_l
                                            print(f"[INFO] Spoofed TLS ClientHello -> {dst_str} (split@{split_at}, fake={st['fake_sent']}, frag={st['frag_sent']}, inspected={st['inspected']})", flush=True)
                                    except OSError as exc:
                                        print(f"[WARN] Raw send failed for {dst_str}: {exc} (fail-open ACCEPT)", flush=True)
                                        verdict = NF_ACCEPT
                    v_attr = nla(NFQA_VERDICT_HDR, struct.pack('!II', verdict, pkt_id))
                    nl_send(nl, NFQNL_MSG_VERDICT, qnum, v_attr, seq)
                    seq += 1
            off += (nl_len + 3) & ~3
        flush_stats(force=(st['fake_sent'] + st['frag_sent']) <= 30)
    flush_stats(True)

if __name__ == '__main__':
    main()
