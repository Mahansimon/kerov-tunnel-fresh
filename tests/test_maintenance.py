"""Local files and mocked service boundaries, with no system changes."""
import fcntl
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch, Mock

import kerov as k
import kerov_balance as lb
import kerov_rakhsh as rk
from test_release import route


def pack(items):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream,mode="w:gz") as archive:
        for name, content in items:
            add(archive,name,content)
    stream.seek(0)
    return tarfile.open(mode="r:gz",fileobj=stream)


def add(archive,name,content):
    member=tarfile.TarInfo(name)
    member.size=len(content)
    archive.addfile(member,io.BytesIO(content))


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.etc = self.root/"etc/kerov"
        self.units = self.root/"etc/systemd/system"
        self.units.mkdir(parents=True)
        self.etc.mkdir()
        self.meta = self.etc/"meta"
        self.meta.mkdir()
        for key,value in dict(KEROV_ETC=self.etc,META_DIR=self.meta,SYSTEMD_DIR=self.units,
                              _watch=k.WatchState(),_watch_attempts={},_watch_limits={},
                              WATCH_REPORT=self.root/"watch/status.json").items():
            p=patch.object(k,key,value)
            p.start()
            self.addCleanup(p.stop)

    def test_atomic_archive(self):
        path=self.root/"copy.tar.gz"
        with k.backup_output(path) as archive:
            add(archive,"etc/kerov/one",b"yes")
            self.assertFalse(path.exists())
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        with tarfile.open(path) as archive:
            k.restore_backup_files(archive,root=self.root)
        self.assertEqual((self.etc/"one").read_bytes(),b"yes")

    def test_invalid_archive_never_published(self):
        path=self.root/"bad.tar.gz"
        with self.assertRaises(ValueError),k.backup_output(path) as archive:
            add(archive,"etc/kerov/meta/foo.json",b'{"name":"bar"}')
        self.assertFalse(path.exists())

    def test_preflight_before_writes(self):
        for name in ("etc/kerov/one","etc/kerov/../bad","etc/kerov/web/password-recovery/key",
                     "etc/kerov/web/backups/demo","etc/kerov/web/backup-key","etc/kerov/web/login.json"):
            with pack([("etc/kerov/one",b"x"),(name,b"bad")]) as archive,self.assertRaises(ValueError):
                k.restore_backup_files(archive,root=self.root,panel=True)
            self.assertFalse((self.etc/"one").exists())

    def test_rollback(self):
        source=self.etc/"one"
        source.write_text("original")
        source.chmod(0o640)
        real=lb.write_atomic
        def write(path,*args):
            if path.name=="bad":
                raise OSError("simulated write failure")
            real(path,*args)
        with pack([("etc/kerov/one",b"changed"),("etc/kerov/added/two",b"new"),("etc/kerov/bad",b"bad")]) as archive:
            with patch.object(lb,"write_atomic",side_effect=write),self.assertRaises(OSError):
                k.restore_backup_files(archive,root=self.root)
        self.assertEqual(source.read_text(),"original")
        self.assertEqual(source.stat().st_mode & 0o777,0o640)
        self.assertFalse((self.etc/"added").exists())

    def test_reload_rollback(self):
        with pack([("etc/kerov/new",b"config")]) as archive:
            with patch.object(k,"run_cmd",side_effect=[OSError(),None]),self.assertRaises(OSError):
                k.restore_backup_files(archive,root=self.root,reload_units=True)
        self.assertFalse((self.etc/"new").exists())

    def test_watch_dual(self):
        row=dict(name="a",protocols=["tcp","udp"],healthy=True,udpHealthy=False)
        state=dict(sample=10,routes=[row])
        self.assertIn("UDP",k._group_problems(state,11)["a"])
        row.update(destinationReady=False,udpHealthy=True)
        self.assertIn("destination",k._group_problems(state,11)["a"])
        row["draining"]=True
        self.assertEqual(k._group_problems(state,11)["a"],"")
        self.assertEqual(k._group_problems(state,55),{})

    def test_watch_local(self):
        catalog=[dict(name="app",ports=[dict(bind=9012,proto="both")])]
        self.assertEqual(k._local_problems(catalog,{"tcp":{9012}}),{})
        self.assertIn("udp/9012",k._local_problems(catalog,{"tcp":{9012},"udp":set()})["app"])

    def test_restart_cap(self):
        failed=dict(service="kerov-dc-a",name="a",status="failed")
        with patch.object(k,"send_telegram_alert"),patch.object(k.subprocess,"run",return_value=Mock(returncode=0,stdout="active")) as run:
            for now in (0,10,310,620,930):
                result=k._watch_one(failed,{},{},now)
            self.assertEqual(result["action"],"restart limit reached")
            self.assertEqual(sum(c.args[0][1]=="restart" for c in run.call_args_list),3)
            run.reset_mock()
            k._watch_one(dict(failed,status="inactive"),{},{},4500)
            run.assert_not_called()

    def test_watch_isolation(self):
        rows=[{"name":"broken"},dict(name="ok",service="kerov-dc-ok",status="active")]
        with patch.object(k,"list_tunnels",return_value=rows),patch.object(lb,"scan_catalog",return_value=([],[])),patch.object(lb,"STATUS",self.root/"absent"):
            report=k.watchdog_recover()
        self.assertEqual(len(report["checks"]),1)
        self.assertTrue(report["errors"])
        self.assertEqual(json.loads(k.WATCH_REPORT.read_text()),report)

    def test_cleanup_busy_lock(self):
        folder=self.root/"kerov-gre"
        folder.mkdir()
        lock=folder/"test.lock"
        with lock.open("w") as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            k.cleanup_runtime(self.root)
            self.assertTrue(lock.exists())
        k.cleanup_runtime(self.root)
        self.assertFalse(folder.exists())

    def test_owned_units(self):
        owned=self.units/"kerov-dc-a.service"
        owned.write_text("[Unit]\nDescription=Kerov Tunnel - Dagger\n")
        self.assertEqual(k.removal_plan([]),[owned])
        item=dict(name="a",service=owned.stem,engine="dagger",config=str(self.etc/"a.json"))
        self.assertFalse(k.removal_plan([item]))
        for changes in (dict(service="other"),dict(config=str(self.root/"other"))):
            with self.assertRaises(ValueError):
                k.removal_plan([dict(item,**changes)])
        owned.write_text("Description=Third party")
        with self.assertRaises(ValueError):
            k.removal_plan([])

    def test_rakhsh_unit(self):
        cfg=route("rakhsh","tcp","reverse")
        with patch.object(k,"_check_added_listeners"),patch.object(k,"core_executable",return_value="/bin/true"), \
             patch.object(rk,"config",return_value=("entry","host","config",set())),patch.object(k,"run_cmd"):
            svc=rk.deploy(cfg,"iran")
        self.assertIn("RuntimeDirectory="+svc,(self.units/(svc+".service")).read_text())

    def test_rakhsh_rollback(self):
        cfg=route("rakhsh","tcp","reverse")
        name=cfg["name"]
        path=self.etc/"rakhsh"/(name+".toml")
        path.parent.mkdir()
        path.write_text("before")
        (self.units/f"kerov-rakhsh-{name}.service").touch()
        k.save_meta(dict(name=name,role="iran",engine="rakhsh"))
        with patch.object(k,"_check_added_listeners"),patch.object(k,"core_executable",return_value="/bin/true"), \
             patch.object(rk,"runtime_path",return_value=self.root/"runtime"), \
             patch.object(rk,"config",return_value=("entry","host","new",set())), \
             patch.object(k,"run_cmd",return_value=Mock(returncode=1)) as command, \
             patch.object(k,"save_meta",side_effect=OSError()),self.assertRaises(OSError):
            rk.deploy(cfg,"iran")
        self.assertEqual(path.read_text(),"before")
        self.assertEqual(command.call_args.args[0][1],"stop")

    def test_legacy_owned(self):
        item=dict(name="old",engine="qs",service="kerov-qs-old.service",config=str(self.etc/"qs/old.json"))
        path=self.meta/"old.json"
        path.write_text(json.dumps(item))
        self.assertFalse(k.removal_plan(k.retired_installations({"old"})))
        path.write_text(json.dumps(dict(item,service="unrelated")))
        with self.assertRaises(ValueError):
            k.retired_installations({"old"})

    def test_panel_backup_restore(self):
        import kerov_web_worker as worker
        state=self.etc/"web"
        state.mkdir()
        (state/"login.json").write_text("private")
        cfg=self.etc/"watchdog.json"
        cfg.write_text('{"interval":30}')
        with patch.object(worker,"STATE",state),patch.object(worker,"emit"),patch.object(k,"list_tunnels",return_value=[]), \
             patch.object(worker,"question",side_effect=lambda *a,**kw:kw["default"]),patch.object(worker.Confirm,"ask",return_value=True), \
             patch.object(k,"run_cmd"),patch.object(k,"restore_backup_files",wraps=lambda archive,**opts:original(archive,root=self.root,**opts)):
            worker.backup()
            copy=state/"backups"/worker.backup_files()[0]
            with tarfile.open(copy) as archive:
                self.assertNotIn("etc/kerov/web/login.json",archive.getnames())
            cfg.write_text("changed")
            worker.restore()
            self.assertEqual(cfg.read_text(),'{"interval":30}')
            copy.write_bytes(copy.read_bytes()+b"modified")
            with self.assertRaises(ValueError):
                worker.restore()

    def test_truncated_archive(self):
        f=io.BytesIO()
        with tarfile.open(fileobj=f,mode="w:gz") as archive:
            add(archive,"etc/kerov/file",b"test")
        with self.assertRaises((EOFError,OSError,tarfile.TarError)):
            with tarfile.open(fileobj=io.BytesIO(f.getvalue()[:-6]),mode="r:gz") as archive:
                k.restore_backup_files(archive,root=self.root)
        self.assertFalse((self.etc/"file").exists())

original=k.restore_backup_files
