from pathlib import Path
import io,json,tempfile,tarfile,time,unittest
from unittest.mock import patch,Mock
import kerov as k
import kerov_web as web

class Release400(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for p in (patch.object(web,"STATE",self.root),patch.object(k,"KEROV_ETC",self.root),patch.object(k,"WATCH_REPORT",self.root/"status.json")):
            p.start()
            self.addCleanup(p.stop)

    def test_scope_normalized(self):
        self.assertEqual(web.account_scope("b,a,a",["a","b"]),["a","b"])
        self.assertEqual(web.account_scope("-",["a"]),[])
        with self.assertRaises(ValueError):
            web.account_scope("ghost",["demo"])

    def test_permissions_atomic(self):
        file=self.root/"access.json"
        file.write_text(json.dumps(dict(viewers=dict(user=dict(role="operator",hash="private")),revision="v1",otp="")))
        change=dict(name="user",revision="v1",scope=["a"])
        with patch.object(k,"list_tunnels",return_value=[dict(name="a")]):
            self.assertNotIn("private",json.dumps(web.scope_settings()))
            web.scope_settings(change)
            self.assertEqual(web.scope_settings()["users"][0]["scope"],["a"])
            with self.assertRaises(web.APIError):
                web.scope_settings(change)
            with self.assertRaises(ValueError):
                web.scope_settings(dict(change,scope=["b"]))
        self.assertEqual(file.stat().st_mode&0o777,0o600)

    def test_filtered_history(self):
        data=dict(events=[dict(name="a"),dict(name="b")],samples=[])
        self.assertEqual(web.scoped_response(dict(scope=[]),"/api/timeline",data)["events"],[])
        self.assertEqual(web.scoped_response(dict(scope=["a"]),"/api/timeline",data)["events"],[dict(name="a")])

    def test_watch_budget_reload(self):
        now=time.time()
        (self.root/"restart-budget.json").write_text(json.dumps({"kerov-x":[now-60,now-3800]}))
        with patch.object(k,"_watch_attempts",{}),patch.object(k,"_watch",k.WatchState()):
            k._resume_watch(3600,now)
            self.assertEqual(k._watch_attempts["kerov-x"],[3540])
            self.assertFalse(k._watch.ready("kerov-x","failed",3630,0))

    def test_watch_report(self):
        self.assertTrue(k.watch_summary()["stale"])
        k.WATCH_REPORT.write_text(json.dumps(dict(sample=time.time(),checks=[],errors=[])))
        self.assertFalse(k.watch_summary()["stale"])
        k.cleanup_runtime(self.root)

    def test_inspection_does_not_write(self):
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode="w:gz") as f:
            entry=tarfile.TarInfo("etc/kerov/demo.json")
            entry.size=2
            f.addfile(entry,io.BytesIO(b"{}"))
        for inspect in [True,False]:
            stream.seek(0)
            with tarfile.open(fileobj=stream,mode="r:gz") as f:
                out=k.restore_backup_files(f,root=self.root,inspect_only=inspect,review=lambda _:False)
                self.assertEqual(out["bytes"] if inspect else out,2 if inspect else None)
            self.assertFalse((self.root/"etc").exists())


    def test_inaccessible_legacy_backhaul(self):
        default = "/usr/local/bin/backhaul_premium"
        legacy = "/root/backhaul-core/backhaul_premium"
        fallback = "/usr/local/bin/backhaul-premium"
        def probe(path):
            if str(path) == legacy:
                raise PermissionError(13, "Permission denied", legacy)
            return str(path) == fallback
        with patch.dict(k.BINS, backhaul=default), patch.object(Path, "is_file", probe):
            with patch.object(k.os, "access", return_value=True):
                self.assertEqual(k.core_executable("backhaul"), fallback)
            with patch.object(k.os, "access", return_value=False):
                self.assertEqual(k.core_executable("backhaul"), default)

    def test_core_restore(self):
        source=Path(__file__).resolve().parents[1]/"cores/rakhsh/rakhsh-x86_64-unknown-linux-musl"
        target=self.root/"engine"
        target.write_bytes(b"old")
        with patch.dict(k.BINS,rakhsh=str(target)),patch.object(k.platform,"machine",return_value="x86_64"):
            k.repair_core("rakhsh",source,lambda _:False)
            self.assertEqual(target.read_bytes(),b"old")
            k.repair_core("rakhsh",source,lambda _:True)
            self.assertEqual((self.root/"core-recovery/rakhsh.previous").read_bytes(),b"old")
            self.assertEqual(k.core_inventory()["rakhsh"]["version"],"0.2.0")
            with self.assertRaises(ValueError):
                k.repair_core("rakhsh",self.root/"core-recovery/rakhsh.previous",lambda _:True)
        with patch.object(k.platform,"machine",return_value="aarch64"),self.assertRaises(ValueError):
            k.repair_core("rakhsh",source,lambda _:True)

    def test_private_preview(self):
        with k.console.capture() as captured,patch.object(k.Confirm,"ask",return_value=False):
            self.assertFalse(k.preview_config(dict(name="test-route",engine="rakhsh",password="hide-me"),"iran"))
        self.assertNotIn("hide-me",captured.get())
        self.assertIn("test-route",captured.get())

    def test_choices_picker(self):
        options=(("1","Read logs","Show recent logs"),("0","Back",""))
        with k.console.capture(),patch("sys.stdin.isatty",return_value=True),patch("sys.stdout.isatty",return_value=True),patch.object(k.RichPrompt,"ask",side_effect=["?","@"]),patch.object(k,"_pick_menu",return_value="1") as pick:
            k._print_cli_options("TEST",options)
            self.assertEqual(k.Prompt.ask("Select",choices=["0","1"]),"1")
            pick.assert_called_once_with(list(options))

    def test_runtime_cleanup(self):
        d=self.root/"kerov-watchdog";d.mkdir()
        (d/"restart-budget.json").write_text("{}")
        (d/"status.json").write_text("{}")
        k.cleanup_runtime(self.root)
        self.assertFalse(d.exists())
