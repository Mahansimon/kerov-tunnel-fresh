import base64
import http.client
import json
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from rich.console import Console
import kerov as k
import kerov_web as web

ROOT=Path(__file__).resolve().parents[1]


class Release250(unittest.TestCase):
    def test_ui_logic(self):
        subprocess.run(["node",ROOT/"tests/ui250.cjs"],check=True,timeout=15)

    def test_compact(self):
        row=dict(name="Tehran-Frankfurt-01",engine="backhaul",transport="wssmux",status="activating",endpoint="192.0.2.1:7443")
        for width in (32,40,60,80,112):
            console=Console(width=width)
            with patch.object(k,"console",console),patch.object(k,"_last_winner",return_value=None),console.capture() as captured:
                k._render_main_menu()
                k._render_tunnel_list(width,[row])
            text=captured.get()
            for value in row.values():
                self.assertIn(value.lower(),text.lower())
            self.assertLess(text.index("08"),text.index("09"))
            self.assertLess(text.index("10"),text.index("11"))
            if width==40:
                self.assertLess(len(text.splitlines()),24)

    def test_history(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(k,"BENCH_HISTORY",Path(temp)/"hist"):
            k.BENCH_HISTORY.write_text("null")
            for i in range(103):
                k._save_bench_history(dict(winner=dict(mbps=i)))
            self.assertEqual(len(web.metadata_history()),100)
            self.assertEqual(k.read_history()[0]["winner"]["mbps"],102)
            self.assertEqual(k.BENCH_HISTORY.stat().st_mode&0o777,0o600)

    def test_batch(self):
        rows=[dict(name=n,service="kerov-dc-"+n,status="active",engine="dagger") for n in "abc"]
        with patch.object(k.Prompt,"ask",side_effect=["1,2,2","stop"]),patch.object(k.Confirm,"ask",return_value=True), \
             patch.object(k,"list_tunnels",return_value=rows),patch.object(k,"run_cmd") as run,patch.object(k,"pause"),k.console.capture():
            k._batch_services(rows)
        self.assertEqual([c.args[0] for c in run.call_args_list],[["systemctl","stop","kerov-dc-a"],["systemctl","stop","kerov-dc-b"]])

    def test_otp(self):
        secret=base64.b32encode(b"12345678901234567890").decode()
        self.assertEqual(web.otp_value(secret,1),"287082")
        self.assertEqual(web.otp_step(secret,"287082",59),1)
        self.assertIsNone(web.otp_step(secret,"287082",155))
        self.assertIsNone(web.otp_step(secret,None,59))

    def test_averages(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(web,"STATE",Path(tmp)):
            monitor=web.Monitor()
            for i in range(1500):
                for tick in (0,1):
                    monitor.collect(dict(sample=i*60+tick,cpu=2,ram=4,rx=3+tick,tx=0),
                                    [dict(name="test",status="active" if tick else "failed")])
            stats=monitor.timeline()
            self.assertEqual(len(stats["samples"]),1440)
            self.assertEqual(len(stats["events"]),80)
            self.assertEqual(stats["samples"][-1]["rx"],3.5)

    def test_roles_https(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            crt=root/"tls.pem";key=root/"secret.pem"
            subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-keyout",str(key),"-out",str(crt),
                            "-subj","/CN=localhost","-addext","subjectAltName=IP:127.0.0.1"],check=True,capture_output=True)
            salt=b"3"*16
            admin=dict(bind="192.0.2.1",shown="192.0.2.1",salt=salt.hex(),hash=web.hash_password("test-admin",salt))
            viewer=dict(salt=salt.hex(),hash=web.hash_password("test-viewer",salt))
            otp=base64.b32encode(b"12345678901234567890").decode()
            policy=dict(revision="one",viewers={"monitor":viewer},otp=otp)
            (root/"access.json").write_text(json.dumps(policy))
            with patch.multiple(web,STATE=root,CERT=crt,KEY=key),web.Panel(("127.0.0.1",0),web.Handler,admin) as server:
                server.monitor.tunnels=[dict(name="demo",peer="private",endpoint="private",status="active")]
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                host="192.0.2.1:"+str(web.PORT)
                headers={"Host":host,"Origin":"https://"+host,"Content-Type":"application/json","X-Kerov-Request":"1"}
                def fetch(path,status,data=None):
                    conn=http.client.HTTPSConnection("127.0.0.1",server.server_port,context=ssl.create_default_context(cafile=str(crt)),timeout=8)
                    try:
                        conn.request("GET" if data is None else "POST",path,json.dumps(data) if data is not None else None,headers)
                        response=conn.getresponse()
                        self.assertEqual(response.status,status,path)
                        if cookie:=response.getheader("Set-Cookie"):
                            headers["Cookie"]=cookie.split(";")[0]
                        return json.loads(response.read())
                    finally:
                        conn.close()
                try:
                    fetch("/api/login",401,dict(username="admin",password="test-admin"))
                    login=dict(username="admin",password="test-admin",otp=web.otp_value(otp,int(time.time())//30))
                    self.assertFalse(fetch("/api/login",200,login)["viewer"])
                    fetch("/api/login",401,login)
                    fetch("/api/logout",200,{})
                    self.assertTrue(fetch("/api/login",200,dict(username="monitor",password="test-viewer"))["viewer"])
                    self.assertNotIn("peer",fetch("/api/snapshot",200)["tunnels"][0])
                    fetch("/api/timeline",200)
                    for path in ("/api/history","/api/cores","/api/tunnel/demo/link","/api/backup/20260101-000000-000000.tar.gz"):
                        fetch(path,403)
                    for path in ("/api/tunnel/demo/stop","/api/settings/password","/api/job"):
                        fetch(path,403,{})
                    fetch("/api/logout",200,{})
                    policy["viewers"]["ops"]=dict(viewer,role="operator",scope=["demo"])
                    (root/"access.json").write_text(json.dumps(policy))
                    self.assertEqual(fetch("/api/login",200,dict(username="ops",password="test-viewer"))["role"],"operator")
                    server.monitor.tunnels.append(dict(name="other",status="failed"))
                    server.monitor.events.append(dict(name="other",at=123,status="failed"))
                    self.assertEqual([r["name"] for r in fetch("/api/snapshot",200)["tunnels"]],["demo"])
                    self.assertEqual(fetch("/api/timeline",200)["events"],[])
                    self.assertEqual(fetch("/api/notices",200),{"events":[]})
                    for path in ("/api/scopes","/api/inventory","/api/watch-report"):
                        fetch(path,403)
                    fetch("/api/scopes",403,{"name":"ops","scope":"*"})
                    fetch("/api/tunnel/other/start",403,{})
                    with patch.object(web,"safe_tunnel",return_value=dict(engine="dagger",service="kerov-dc-demo")),patch.object(web,"command") as cmd:
                        for action in ("start","stop","restart"):
                            fetch("/api/tunnel/demo/"+action,200,{})
                            cmd.assert_called_with("systemctl",action,"kerov-dc-demo",timeout=65)
                        for action in ("config","link","ports","logs","delete","edit"):
                            fetch("/api/tunnel/demo/"+action,403,{})
                        self.assertEqual(cmd.call_count,3)
                    fetch("/api/settings/password",403,{})
                    fetch("/api/job",403,{})
                    policy["revision"]="two"
                    (root/"access.json").write_text(json.dumps(policy))
                    fetch("/api/session",401)
                finally:
                    server.shutdown()
                    thread.join(3)
