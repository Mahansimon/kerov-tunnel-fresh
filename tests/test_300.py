import json,os,time,unittest,tempfile,termios,pty
from pathlib import Path
from unittest.mock import patch
import kerov as k
import kerov_web as web

class Release300(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        state=patch.object(web,"STATE",self.root)
        state.start()
        self.addCleanup(state.stop)
        self.now=int(time.time())//60*60

    def add(self,m,at,x=5,status="active"):
        m.collect(dict(sample=at,rx=x,tx=2,cpu=30,ram=40),[dict(name="demo",status=status)])

    def test_restart(self):
        m=web.Monitor()
        self.add(m,self.now,4)
        self.add(m,self.now,2,"failed")
        m.save_stats(force=True)
        self.assertEqual(m.archive.stat().st_mode&0o777,0o600)
        m=web.Monitor()
        self.add(m,self.now,9,"failed")
        r=m.timeline()
        self.assertEqual(len(r["events"]),1)
        self.assertEqual(r["samples"][-1]["rx"],5)
        self.assertEqual(r["daily"][-1]["rx"],5)
        self.assertEqual(r["daily"][-1]["count"],3)

    def test_retention(self):
        m=web.Monitor()
        for day in reversed(range(450)):
            self.add(m,self.now-86400*day)
        m.save_stats()
        r=web.Monitor().timeline()
        self.assertEqual(len(r["daily"]),400)
        self.assertEqual(len(r["samples"]),1)

    def test_bad_archive(self):
        (self.root/"statistics-v3.json").write_text("{")
        with self.assertLogs(level="WARNING"):
            m=web.Monitor()
        self.assertFalse(m.timeline()["persistent"])
        self.add(m,self.now)
        m.save_stats()
        self.assertTrue(web.Monitor().timeline()["persistent"])

    def test_menu(self):
        self.assertEqual(k._search_menu("backup")[0][0],"06")
        self.assertEqual(k._search_menu("speed test")[0][0],"12")
        with patch.object(k,"KEROV_ETC",self.root):
            for name in ("wine","amber","contrast","copper"):
                k._select_palette(name,True)
                self.assertEqual((self.root/"cli-theme").read_text(),name)

    def test_arrow_terminal(self):
        master,slave=pty.openpty()
        self.addCleanup(os.close,master)
        with os.fdopen(slave,"r") as terminal,patch("sys.stdin",terminal),patch("sys.stdout.isatty",return_value=True),k.console.capture():
            old=termios.tcgetattr(slave)
            os.write(master,b"\033[B\n")
            self.assertEqual(k._pick_menu(k._search_menu("")),"02")
            self.assertEqual(termios.tcgetattr(slave),old)

    def test_many_tunnels(self):
        rows=[dict(name=f"service-{i:04}",engine="dagger",status="active",transport="tcp",direction="direct",role="server") for i in range(1000)]
        with patch.object(k,"list_tunnels",return_value=rows),patch.object(k,"render_header"),patch.object(k.Prompt,"ask",side_effect=["n","f","0999","0"]),k.console.capture() as c:
            k.manage_tunnels_menu()
        output=c.get()
        self.assertIn("service-0999",output)
        self.assertNotIn("service-0500",output)
