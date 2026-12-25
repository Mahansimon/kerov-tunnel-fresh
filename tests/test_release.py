"""Local regression suite. No privileged system changes or live tunnels."""
import contextlib, io, json, os, shutil, subprocess, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import kerov as k
import kerov_balance as lb
import kerov_balance_auto as auto
import kerov_web as web
import kerov_web_form as form
import kerov_rakhsh as rk
from kerov_health import WatchState, bench_rank, device_name, link_rates, sync_envelope
from rich.console import Console

ROOT = Path(__file__).resolve().parents[1]
IP = ("192.0.2.1","192.0.2.2")
V6 = ("2001:db8::1","2001:db8::2")
KEY = "ab"*32
def route(e,t,d):
    return auto.route_config(t,"kb-abcdef123456-1",*IP,49200,49500,49900,49501,49901,KEY,
        engine=e,direction=d,protocol=auto.trial_protocol(e,t,"tcp"),ipv6=V6,probe_carrier=49201)

class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = p = Path(tmp.name)
        for target, values in [(k,dict(KEROV_ETC=p,META_DIR=p/"meta",TLS_DIR=p/"tls",SYSTEMD_DIR=p,
                            console=Console(file=io.StringIO()))),
                            (web,dict(STATE=p,PASSWORD_RECOVERY_DIR=p/"password-recovery",PASSWORD_PATH=p/"login.json"))]:
            ctx=patch.multiple(target,**values)
            ctx.start()
            self.addCleanup(ctx.stop)

    def test_names(self):
        for e in ("backhaul","brokennode","dagger","paqet","gretap-ipsec","kerov-udp","rakhsh","ctunnel","tailscale","icmp"):
            k.save_meta(dict(name="existing",engine=e))
            with self.assertRaises(ValueError):k._protect_instance_name("existing")
        k._protect_instance_name("new")
        with self.assertRaises(ValueError):k._protect_instance_name("kb-abcdef123456-1")

    def test_devices(self):
        for prefix in ("bh","dc","kgt","kwg","sp"):
            names={device_name(prefix,f"iranserver{i}") for i in range(300)}
            self.assertEqual(len(names),300)
            self.assertLessEqual(max(map(len,names)),15)
            self.assertEqual(device_name(prefix,"abc"),prefix+"abc")

    def test_cleanup(self):
        for e in ("backhaul","brokennode","dagger","paqet","gretap-ipsec","kerov-udp","rakhsh"):
            cfg=self.p/"test.cfg"; cfg.touch()
            meta=dict(engine=e,name="test",service="kerov-test",config=str(cfg))
            k.save_meta(meta)
            with patch.object(k,"run_cmd",return_value=subprocess.CompletedProcess([],1,"","failed")):
                with self.assertRaises(RuntimeError):k._cleanup_tunnel(meta)
            self.assertTrue(cfg.is_file() and (k.META_DIR/"test.json").is_file())

    def test_failed_start(self):
        cfg=route("brokennode","tcp","reverse");cfg["name"]="demo";cfg.pop("balance_local")
        with patch.object(k,"run_cmd",side_effect=subprocess.CalledProcessError(1,"systemctl")):
            with self.assertRaises(subprocess.CalledProcessError):k.deploy_brokennode(cfg,"iran")
        self.assertFalse((k.META_DIR/"demo.json").exists())

    def test_status_timeout(self):
        k.save_meta(dict(name="demo",service="kerov-demo",engine="dagger",transport="tcp",role="server",direction="reverse"))
        with patch("subprocess.run",side_effect=subprocess.TimeoutExpired("systemctl",5)):
            self.assertEqual(k.list_tunnels()[0]["status"],"unknown")

    def test_matrix(self):
        self.assertEqual(len(set(k.MATRIX_BENCH_CASES)),104)
        self.assertEqual(len(set(auto.CASES)),115)
        self.assertIsInstance(subprocess.TimeoutExpired("cmd",1),k.BENCH_SETUP_ERRORS)
        for case in k.SYNCHRONIZED_BENCH_CASES+k.DAGGER_TUN_BENCH_CASES+k.ADDED_BENCH_CASES:
            k._temporary_bench_config(case,*IP,49200,49500,KEY,ipv6=V6)
        for case in auto.CASES:
            cfg=route(*case)
            if case[0]=="rakhsh":
                for variant in rk.variants(cfg):
                    for side in ("iran","foreign"):
                        contents=rk.config(variant,side)[2]
                        self.assertIn("carrier =",contents)
                        if os.sys.version_info>=(3,11):
                            import tomllib
                            tomllib.loads(contents)

    def test_six_adapters(self):
        count=0
        for case in auto.CASES:
            cfg=route(*case)
            if not (auto.frp_case(cfg) or case[0]==auto.gre.ENGINE):continue
            count+=1
            with patch.object(auto,"firewall_commands",return_value=[]),patch("subprocess.Popen",side_effect=FileNotFoundError("mock runner")) as runner:
                with self.assertRaisesRegex(FileNotFoundError,"mock runner"):
                    with auto.temporary_route(cfg,"iran",self.p):pass
                self.assertEqual(runner.call_args.args[0][0],os.sys.executable)
            with patch.object(k,"write_systemd") as system:
                if auto.frp_case(cfg):auto.deploy_ctunnel_route(cfg,"iran",[])
                else:auto.deploy_gre_route(cfg,"iran")
                self.assertIn(os.sys.executable,system.call_args.args[2])
            shutil.rmtree(self.p/case[0])
        self.assertEqual(count,6)

    def test_mapping(self):
        cfg=route("rakhsh","spoof","reverse")
        self.assertEqual(len(lb.tunnel_forwards(dict(engine="rakhsh",role="iran"),cfg)),2)

    def test_bench_score(self):
        row=dict(display_status="OK",mbps=150,ul_mbps=150,rtt=40,loss=0)
        self.assertGreater(bench_rank(row),1)
        for change in (dict(ul_mbps=0,mbps=500),dict(display_status="UNSTABLE"),dict(loss=5),dict(mbps=float("nan"))):
            self.assertLess(bench_rank({**row,**change}),0)
        self.assertLess(bench_rank({**row,"mbps":0,"ul_mbps":0,"udp":{"authenticated":3}}),1)

    def test_forms(self):
        count=0
        for d,engines in form.catalog().items():
            for engine in engines:
                for tr in engine["transports"]:
                    form.build(dict(direction=d,engine=engine["id"],transport=tr["id"]),True)
                    count+=1
        self.assertEqual(count,146)

    def test_cache(self):
        cache=self.p/"results"
        row=dict(engine="dagger",transport="tcp",direction="reverse",mbps=1,ul_mbps=1,loss=0,rtt=10,jitter=0,display_status="OK")
        for age,valid in ((30,True),(3601,False),(-100,False)):
            cache.write_text(json.dumps(dict(manifest={},rows=[row],testedAt=time.time()-age)))
            self.assertEqual(bool(auto.cached_results(cache,{})),valid)

    def test_restore(self):
        with patch.object(k,"run_cmd") as cmd:
            k.restart_restored("kerov-demo")
            self.assertEqual([call.args[0][1] for call in cmd.call_args_list],["enable","restart"])

    def test_network(self):
        routes=self.p/"routes"
        routes.write_text("header\neth0 00000000 11111111 0003 0 0 10 00000000\n")
        self.assertEqual(link_rates({"eth0":(5,10),"veth1":(5,10)},self.p,routes),[(5,10)])

    def test_watch(self):
        w=WatchState()
        self.assertFalse(w.ready("a","activating",0))
        self.assertTrue(w.ready("a","activating",100))
        self.assertFalse(w.ready("a","activating",105))
        self.assertFalse(w.ready("a","",401))

    def test_recovery(self):
        password="sample-private-test"
        salt=b"1"*16
        settings=dict(salt=salt.hex(),hash=web.hash_password(password,salt))
        web.save_panel_password(settings,password)
        encrypted=(web.PASSWORD_RECOVERY_DIR / salt.hex()).read_text()
        self.assertNotIn(password,encrypted)
        with patch("os.geteuid",return_value=0),patch.object(web,"print_panel_login") as display:
            web.show_panel_password()
            display.assert_called_once_with(settings,password)

    @unittest.skipUnless(shutil.which("node"),"Node required")
    def test_browser_logic(self):
        value=k.encode_link("kerov",dict(name="demo",psk=KEY))
        password="Sample Test 12345"
        sealed=sync_envelope(value,password)
        with self.assertRaises(ValueError):sync_envelope(sealed,password+"wrong",decrypt=True)
        run=subprocess.run(["node",str(ROOT/"tests"/"web.cjs")],capture_output=True,text=True,check=True,
            input=json.dumps(dict(cases=k.MATRIX_BENCH_CASES,link=sealed,password=password)))
        data=json.loads(run.stdout)
        self.assertEqual(data["plain"],value)
        self.assertEqual(sync_envelope(data["sealed"],password,decrypt=True),value)
        for row in data["rows"]:
            form.selected(row)
            schema=form.build(row,True)
            self.assertTrue(set(row["values"]) <= {field["id"] for field in schema["fields"]}, row)

    def test_udp_loopback(self):
        import socket
        from kerov_health import udp_sample
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        key=bytes.fromhex(KEY)
        with auto.udp_trial_echo(port,key,sample=True):
            self.assertGreaterEqual(auto.udp_trial(port,key)["authenticated"],3)
            sample=udp_sample(port,key)
            self.assertGreater(sample["sampleDown"],0)
            self.assertGreater(sample["sampleUp"],0)
            self.assertLessEqual(sample["samplePackets"],256)

    def test_https(self):
        import threading, http.client, ssl
        crt=self.p/"cert.pem";key=self.p/"key.pem"
        subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                        "-keyout",str(key),"-out",str(crt),"-subj","/CN=localhost","-addext","subjectAltName=IP:127.0.0.1"],
                        check=True,capture_output=True)
        salt=b"2"*16
        cfg=dict(bind=IP[0],shown=IP[0],salt=salt.hex(),hash=web.hash_password("sample-only",salt))
        with patch.multiple(web,KEY=key,CERT=crt),web.Panel(("127.0.0.1",0),web.Handler,cfg) as srv:
            thread=threading.Thread(target=srv.serve_forever,daemon=True)
            thread.start()
            try:
                auth=f"{IP[0]}:{web.PORT}"
                headers={"Host":auth,"Origin":"https://"+auth,"Content-Type":"application/json","X-Kerov-Request":"1"}
                def fetch(path,payload=None):
                    conn=http.client.HTTPSConnection("127.0.0.1",srv.server_port,context=ssl.create_default_context(cafile=str(crt)),timeout=10)
                    try:
                        conn.request("POST" if payload else "GET",path,json.dumps(payload) if payload else None,headers)
                        response=conn.getresponse()
                        self.assertEqual(response.status,200,path)
                        if cookie:=response.getheader("Set-Cookie"):
                            headers["Cookie"]=cookie.split(";")[0]
                        return response.read()
                    finally:conn.close()
                self.assertIn(b'app.js',fetch('/'))
                self.assertIn(b'benchmarkDraft',fetch('/app.js'))
                # Every illustrated visual is bundled, served locally with its exact
                # image type, and available without scripts or off-host requests.
                self.assertIn(b'kerov-',fetch('/kerov-advanced.css'))
                self.assertEqual(fetch('/inter-latin-wght-normal.woff2')[:4],b'wOF2')
                for visual in ("hero","node","shield","platform","exploded","router","mobile-hero","mobile-node","mobile-platform","roster-hero","roster-node","roster-platform","route-draft","route-draft-exact","tunnel-cutaway-exact"):
                    data=fetch(f"/kerov-{visual}.webp")
                    self.assertEqual(data[:4],b"RIFF")
                    self.assertEqual(data[8:12],b"WEBP")
                fetch("/api/login",dict(username="admin",password="sample-only"))
                self.assertIn("directions",json.loads(fetch("/api/tunnel-form")))
                schema=json.loads(fetch("/api/tunnel-form",dict(direction="reverse",engine="backhaul",transport="tun",values={"TUN Encapsulation":"ipx","IPX Profile":"bip"})))
                self.assertIn("IPX Profile",[x["id"] for x in schema["fields"]])
                fetch("/api/logout",dict(confirm=True))
            finally:
                srv.shutdown();thread.join(3)

    def test_deployment_and_edit(self):
        cfg=route("brokennode","tcp","reverse")
        cfg["name"]="sample"
        cfg.pop("balance_local")
        with patch.object(k,"run_cmd",return_value=subprocess.CompletedProcess([],0,"","")):
            k.deploy_brokennode(cfg,"iran")
            with self.assertRaises(ValueError):k.deploy_brokennode(cfg,"iran")
            cfg["tunnel_port"]=49203
            k.deploy_brokennode(cfg,"iran",replace_existing=True)
        f=self.p/"brokennode"/"sample.json"
        self.assertEqual(f.stat().st_mode & 0o777,0o600)
        self.assertIn("49203",f.read_text())

    def test_legacy_device(self):
        k.save_meta(dict(name="iranserver01",engine="kerov-udp"))
        self.assertEqual(k.deployed_device("iranserver01","kwg","kerov-udp"),"kwgiranserv")
        k.save_meta(dict(name="iranserver02",engine="kerov-udp"))
        with self.assertRaises(ValueError):k.deployed_device("iranserver01","kwg","kerov-udp")

    def test_restore_scope(self):
        import tarfile
        archive=io.BytesIO()
        with tarfile.open(fileobj=archive, mode="w") as tar:
            item=tarfile.TarInfo("etc/kerov/meta/one.json");item.size=2
            tar.addfile(item,io.BytesIO(b"{}"))
        archive.seek(0)
        with tarfile.open(fileobj=archive, mode="r") as tar:
            self.assertEqual(k.restore_backup_files(tar,root=self.p),{"one"})
