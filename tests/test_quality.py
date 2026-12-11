"""Deterministic policy checks and unprivileged loopback tests."""
import asyncio
import socket
import unittest
import zlib
from unittest.mock import patch, MagicMock, AsyncMock

import kerov as k
import kerov_balance as lb
import kerov_balance_auto as auto
from kerov_health import echo_stats, bench_rank, combine_runs


def metrics(speed=100):
    return dict(**echo_stats([20]*12), mbps=speed, ul_mbps=100)


def group():
    b = lb.Balancer(dict(key="00"*32, routes=[
        dict(name=name, traffic=2000+i, probe=3000+i, protocols=["tcp","udp"],
             probeProtocols=["tcp","udp"]) for i,name in enumerate("AB")]))
    for r in b.routes:
        r.healthy = r.udp_healthy = True
        r.tcp_quality = r.udp_quality = .8
    return b


class Measurement(unittest.TestCase):
    def test_percentiles(self):
        data = echo_stats([10,20,10,20,100],1)
        self.assertEqual(data["rtt"],20)
        self.assertAlmostEqual(data["p95"],84)
        self.assertAlmostEqual(data["loss"],100/6)
        self.assertAlmostEqual(data["jitter"],27.5)
        self.assertEqual(echo_stats([22])["p95"],22)

    def test_payload(self):
        raw = b"".join(k._bench_chunks())
        self.assertEqual(len(raw),3145728)
        self.assertGreater(len(zlib.compress(raw)),.99*len(raw))

    def test_real_echo_and_transfers(self):
        with socket.socket() as temp:
            temp.bind((lb.LOOPBACK,0))
            port = temp.getsockname()[1]
        key = b"k"*32
        with k._bench_echo_listener(lb.LOOPBACK,port,key):
            data = k._probe_local_port(port,key=key)
        self.assertEqual(data["replies"],12)
        self.assertEqual(k._bench_outcome(data),"OK")
        self.assertGreaterEqual(data["p95"],data["rtt"])

    def test_peer(self):
        with patch.object(k,"_read_bench_message") as read:
            read.side_effect = [{"phase":"ECHO","echoes":12},{"result":metrics()}]
            self.assertEqual(k._read_peer_bench_metrics(None,MagicMock(),0),metrics())
            read.side_effect = [{"result":dict(metrics(),replies=4)}]
            with self.assertRaises(ValueError):
                k._read_peer_bench_metrics(None,None,0)

    def test_three_rounds(self):
        runs = [dict(metrics(s),display_status="OK") for s in (1000,90,100)]
        combined = combine_runs(runs)
        self.assertEqual(combined["mbps"],100)
        self.assertEqual(combined["replies"],36)
        self.assertLess(bench_rank(combined),bench_rank(runs[-1]))
        self.assertLess(auto.rank(combined),auto.rank(runs[-1]))
        self.assertLess(auto.rank(dict(metrics(),p95=200)),auto.rank(metrics()))

    def test_smart_recheck(self):
        rows = [dict(metrics(speed),display_status="OK",reason="") for speed in (1000,120,110,100)]
        def run(index,repeat):
            if index == 0:
                return dict(rows[0],display_status="NO ECHO")
            return dict(rows[index],mbps=90)
        k._verify_finalists(rows,run,MagicMock())
        self.assertEqual(bench_rank(rows[0]),-1)
        self.assertEqual(rows[1]["mbps"],90)
        self.assertEqual(rows[2]["rounds"],3)
        self.assertNotIn("rounds",rows[3])

    def test_mixed_rounds(self):
        samples = [dict(metrics(),udp=dict(echo_stats([11]*n,12-n),authenticated=n)) for n in (10,12,11)]
        result = combine_runs(samples)
        self.assertEqual(result["udp"]["authenticated"],33)
        self.assertAlmostEqual(result["udp"]["loss"],100/12)

    def test_dual_loss(self):
        row = auto.result_row("dagger","tcp","reverse","OK",udp=dict(authenticated=3,loss=75),**metrics())
        self.assertFalse(auto.usable_row(row,"both"))
        row["udp"] = dict(authenticated=10,loss=100/6)
        self.assertTrue(auto.usable_row(row,"both"))
        self.assertFalse(auto.usable_row(dict(row,loss=25),"both"))

    def test_matrix_rechecks_same_port(self):
        cases = [("dagger","tcp","reverse"),("dagger","tcp","direct")]
        def trial(*args,**kwargs):
            if args[2] == 1:
                return "NO ECHO",None,"timeout"
            return "OK",metrics(95),""
        with patch.object(auto,"CASES",cases),patch.object(auto,"send"), \
             patch.object(auto,"expect",return_value=dict(available=[49200])), \
             patch.object(auto,"try_carriers",return_value=("OK",metrics(),"",49200)), \
             patch.object(auto,"trial_measure",side_effect=trial) as probe, \
             patch.object(auto,"free_port",return_value=11111),patch.object(k,"BenchmarkBoard"):
            rows = auto.run_trial_matrix(None,None,None,None,"x","tcp",{"dagger"},{"dagger"},{})
        self.assertEqual(probe.call_count,3)
        self.assertTrue(all(call.args[9]==49200 for call in probe.call_args_list))
        self.assertEqual(rows[0]["replies"],36)
        self.assertFalse(auto.usable_row(rows[1],"tcp"))


class Scheduler(unittest.IsolatedAsyncioTestCase):
    def test_congestion(self):
        b = group()
        a,z = b.routes
        self.assertEqual(sum(b.choose(set()) is a for _ in range(1000)),500)
        a.in_use,a.connecting = 90,6
        self.assertEqual(sum(b.choose(set()) is a for _ in range(380)),60)
        a.udp_active = 96
        self.assertEqual(sum(b.choose_datagram() is a for _ in range(380)),60)
        a.draining = True
        self.assertIs(b.choose(set()),z)
        self.assertIs(b.choose_datagram(),z)
        z.check_destination = True
        self.assertIsNone(b.choose(set()))

    def test_recent_failure(self):
        first = lb.path_quality([20]*12,[False]+[True]*11)
        last = lb.path_quality([20]*12,[True]*11+[False])
        self.assertLess(last,first)
        self.assertLess(lb.path_quality([20]*11+[300],[True]*12),first)

    async def test_dial_streak_and_recovery(self):
        b = group()
        r = b.routes[0]
        with patch.object(lb,"probe_path",return_value=(12,None,True)):
            r.record_dial_failure()
            await r.check(b.key)
            r.record_dial_failure()
            self.assertNotIn(r,b.candidates())
            await r.check(b.key)
            self.assertFalse(r.healthy)
            await r.check(b.key)
            self.assertTrue(r.healthy)

    async def test_pinned_udp_failover(self):
        b = group()
        front = lb.DatagramIngress(b)
        front.open = AsyncMock()
        front.datagram_received(b"first",1)
        first = front.flows[1].route
        first.draining = True
        front.datagram_received(b"second",1)
        self.assertIs(front.flows[1].route,first)
        first.udp_healthy = False
        front.datagram_received(b"third",1)
        self.assertIsNot(front.flows[1].route,first)
        self.assertEqual(first.udp_active,0)
        await asyncio.gather(*front.jobs)

    async def test_serial_rotation(self):
        b = group()
        calls = []
        async def probe(route,key,speed):
            calls.append((route.name,speed))
            await asyncio.sleep(0)
            return 20,120,True
        with patch.object(lb,"probe_path",side_effect=probe),patch.object(b,"publish"):
            await b.check_all(True)
            await b.check_all(True)
        self.assertEqual("".join(v[0] for v in calls),"AABBBBAA")

    async def test_speed_filter(self):
        r = group().routes[0]
        with patch.object(lb,"probe_path",side_effect=[(22,n,None) for n in (45,23,600,700,44,20)]):
            for _ in range(3):
                await r.check(b"k",True)
        self.assertEqual((r.speed,r.up_speed),(45,23))
        with patch.object(lb,"probe_path",side_effect=TimeoutError):
            await r.check(b"k",True)
            self.assertEqual(r.speed,45)
            await r.check(b"k",True)
            self.assertIsNone(r.speed)

    async def test_authenticated_bandwidth(self):
        b = group()
        r = b.routes[0]
        async with await asyncio.start_server(lb.Responder(b.key).accept,lb.LOOPBACK,0) as server:
            r.probe_port = server.sockets[0].getsockname()[1]
            await r.check(b.key,True)
            self.assertGreater(min(r.speed,r.up_speed),0)
