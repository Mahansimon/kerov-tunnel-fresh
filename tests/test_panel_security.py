"""Local-only tests for credentials, panel audit authorization and rollback."""
import base64
import http.client
import gzip
import json
from pathlib import Path
import ssl
import subprocess
import threading
import time
from unittest.mock import patch
from types import SimpleNamespace

import pytest
import kerov
import kerov_audit as audit
import kerov_web as web


SECRET = base64.b32encode(b"named-otp-test-key12").decode()


def _panel_setup(tmp_path):
    cert = tmp_path / "cert.pem"
    key = tmp_path / "key.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                    "-keyout", str(key), "-out", str(cert), "-subj", "/CN=localhost",
                    "-addext", "subjectAltName=IP:127.0.0.1"], check=True, capture_output=True)
    salt = b"s" * 16
    settings = dict(bind="192.0.2.1", shown="192.0.2.1", salt=salt.hex(), hash=web.hash_password("admin-pass", salt))
    user = dict(salt=salt.hex(), hash=web.hash_password("operator-pass", salt), otp=SECRET, role="operator", scope=["demo"])
    policy = dict(revision="first", viewers={"ops": user, "viewer": dict(user, role="viewer")}, otp=SECRET)
    (tmp_path / "access.json").write_text(json.dumps(policy))
    return cert, key, settings, policy


def test_otp_is_independent_and_survives_restart_and_policy_change(tmp_path):
    cert, key, settings, policy = _panel_setup(tmp_path)
    # All three accounts deliberately share a test key; replay isolation must
    # be bound to the identity, not merely the code or key.
    clock = 1_800_000_000
    code = web.otp_value(SECRET, clock // 30)
    accounts = {"admin": "admin-pass", "ops": "operator-pass", "viewer": "operator-pass"}
    with patch.multiple(web, STATE=tmp_path, CERT=cert, KEY=key), patch.object(web.time, "time", return_value=clock):
        def login(server, name, password, code):
            return server.sign_in("127.0.0.1", dict(username=name, password=password, otp=code))
        with web.Panel(("127.0.0.1", 0), web.Handler, settings) as server:
            with pytest.raises(web.APIError):
                login(server, "ops", "operator-pass", "")
            for name, password in accounts.items():
                session = login(server, name, password, code)
                identity = server.identity(session)
                assert identity["username"] == name
                if name == "admin":
                    assert identity["session_max_age"] == web.SESSION_AGE
                    assert identity["audit_recent_limit"] == web.kerov_audit.MAX_EVENTS
                    assert identity["audit_bytes_per_file"] == web.kerov_audit.MAX_BYTES
                else:
                    assert not {"session_max_age", "audit_recent_limit", "audit_bytes_per_file"} & identity.keys()
                with pytest.raises(web.APIError):
                    login(server, name, password, code)
            with patch.object(kerov, "list_tunnels", return_value=[]):
                public = web.scope_settings()
            assert public["adminOtpEnabled"] and all(u["otpEnabled"] for u in public["users"])
            assert SECRET not in json.dumps(public)
            policy["revision"] = "second"
            (tmp_path / "access.json").write_text(json.dumps(policy))
            assert not server.authenticated(session)
            with pytest.raises(web.APIError):
                login(server, "ops", "operator-pass", code)
        with web.Panel(("127.0.0.1", 0), web.Handler, settings) as restarted:
            with pytest.raises(web.APIError):
                login(restarted, "ops", "operator-pass", code)
            next_code = web.otp_value(SECRET, clock // 30 + 1)
            assert login(restarted, "ops", "operator-pass", next_code)
        replay = tmp_path / "otp-replay.json"
        assert replay.stat().st_mode & 0o777 == 0o600
        assert SECRET not in replay.read_text()


def test_cli_account_enrollment_and_password_reset_keep_otp(tmp_path):
    _, _, settings, policy = _panel_setup(tmp_path)
    config = tmp_path / "login.json"
    config.write_text(json.dumps(settings))
    new_key = b"b" * 20
    new_secret = base64.b32encode(new_key).decode()
    clock = 1_800_000_000
    code = web.otp_value(new_secret, clock // 30)
    with patch.multiple(web, STATE=tmp_path, PASSWORD_PATH=config), patch.object(web.time, "time", return_value=clock), \
            patch.object(kerov, "console"), patch.object(kerov, "_print_cli_options"), patch.object(kerov.Confirm, "ask", return_value=True):
        with patch.object(kerov.Prompt, "ask", side_effect=["7", "ops", code]), patch.object(web.secrets, "token_bytes", return_value=new_key):
            web.access_menu()
        assert web.access_policy()["viewers"]["ops"]["otp"] == new_secret
        with patch.object(kerov.Prompt, "ask", side_effect=["5", "ops", "-"]), patch.object(kerov, "list_tunnels", return_value=[]):
            web.access_menu()
        assert web.access_policy()["viewers"]["ops"]["otp"] == new_secret
        with patch.object(kerov.Prompt, "ask", side_effect=["8", "ops"]):
            web.access_menu()
        assert web.access_policy()["viewers"]["ops"]["otp"] == ""
        assert web.access_policy()["otp"] == SECRET
        assert new_secret not in (tmp_path / "audit.jsonl").read_text()


def test_admin_only_audit_and_no_request_secrets(tmp_path):
    cert, key, settings, _ = _panel_setup(tmp_path)
    with patch.multiple(web, STATE=tmp_path, CERT=cert, KEY=key), web.Panel(("127.0.0.1", 0), web.Handler, settings) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        host = f"192.0.2.1:{web.PORT}"
        headers = {"Host": host, "Origin": f"https://{host}", "Content-Type": "application/json", "X-Kerov-Request": "1"}
        def fetch(path, expected, data=None):
            connection = http.client.HTTPSConnection("127.0.0.1", server.server_port, context=ssl.create_default_context(cafile=str(cert)), timeout=8)
            try:
                connection.request("GET" if data is None else "POST", path, None if data is None else json.dumps(data), headers)
                response = connection.getresponse()
                assert response.status == expected, path
                if cookie := response.getheader("Set-Cookie"):
                    headers["Cookie"] = cookie.split(";")[0]
                return json.loads(response.read())
            finally:
                connection.close()
        try:
            code = web.otp_value(SECRET, int(time.time()) // 30)
            fetch("/api/login", 401, dict(username="key-looks-valid-but-is-private", password="hidden-password"))
            fetch("/api/login", 200, dict(username="ops", password="operator-pass", otp=code))
            fetch("/api/audit", 403)
            fetch("/api/doctor", 403)
            fetch("/api/tunnel/demo/delete?token=hidden-query", 403, {"private": "hidden-body"})
            with patch.object(web, "safe_tunnel", return_value=dict(engine="dagger", service="kerov-dc-demo")), patch.object(web, "command", return_value=""):
                fetch("/api/tunnel/demo/restart", 200, {})
            fetch("/api/logout", 200, {})
            fetch("/api/login", 200, dict(username="admin", password="admin-pass", otp=code))
            # Keep Doctor unavailable in this isolated worktree; the route must
            # call its implementation only after admin authentication.
            with patch.dict("sys.modules", {"kerov_doctor": SimpleNamespace(report=lambda: {"ok": True})}):
                assert fetch("/api/doctor", 200) == {"ok": True}
            data = fetch("/api/audit", 200)
        finally:
            server.shutdown()
            thread.join(3)
        assert data["available"]
        events = audit.recent(tmp_path)["events"]
        assert any(e["actor"] == "anonymous" and e["action"] == "login" and e["outcome"] == "denied" for e in events)
        assert any(e["actor"] == "ops" and e["action"] == "tunnel-restart" and e["outcome"] == "success" for e in events)
        assert any(e["actor"] == "ops" and e["action"] == "audit-read" and e["status"] == 403 for e in events)
        assert any(e["actor"] == "admin" and e["action"] == "login" and e["outcome"] == "success" for e in events)
        raw = (tmp_path / "audit.jsonl").read_text()
        for private in (SECRET, code, "operator-pass", "admin-pass", "hidden-query", "hidden-body", "hidden-password", "key-looks-valid-but-is-private", "kerov-dc-demo", headers["Cookie"]):
            assert private not in raw



def test_all_bundled_panel_visual_assets_serve_over_real_https(tmp_path):
    """Browser fixtures alone miss asset allow-list or CSP regressions."""
    cert, key, settings, _ = _panel_setup(tmp_path)
    panel_dir = web.ROOT / "web"
    extensions = {".html", ".css", ".js", ".webp", ".png", ".svg", ".woff2", ".ttf", ".ico"}
    bundled = {p.name for p in panel_dir.iterdir() if p.suffix.lower() in extensions and p.is_file()}
    served = {name for name, _ in web.ASSETS.values()}
    assert bundled <= served | set(web.OPTIONAL_FONT_FILES), "Visual assets missing from HTTPS routing: " + str(bundled - served)
    with patch.multiple(web, STATE=tmp_path, CERT=cert, KEY=key), web.Panel(("127.0.0.1", 0), web.Handler, settings) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for path, (filename, mime) in web.ASSETS.items():
                connection = http.client.HTTPSConnection("127.0.0.1", server.server_port, context=ssl.create_default_context(cafile=str(cert)), timeout=8)
                try:
                    connection.request("GET", path, headers={"Host": f"192.0.2.1:{web.PORT}"})
                    response = connection.getresponse()
                    assert response.status == 200, path
                    assert response.getheader("Content-Type") == mime, path
                    assert "img-src 'self'" in response.getheader("Content-Security-Policy"), path
                    expected = web.panel_stylesheet(panel_dir) if path == "/style.css" else (panel_dir / filename).read_bytes()
                    assert response.read() == expected, path
                finally:
                    connection.close()
        finally:
            server.shutdown()
            thread.join(3)


def test_public_asset_compression_revalidation_and_private_api(tmp_path):
    cert, key, settings, _ = _panel_setup(tmp_path)
    panel_dir = web.ROOT / "web"
    with patch.multiple(web, STATE=tmp_path, CERT=cert, KEY=key), web.Panel(("127.0.0.1", 0), web.Handler, settings) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def get(path, headers=None):
            connection = http.client.HTTPSConnection("127.0.0.1", server.server_port, context=ssl.create_default_context(cafile=str(cert)), timeout=8)
            try:
                connection.request("GET", path, headers={"Host": f"192.0.2.1:{web.PORT}", **(headers or {})})
                reply = connection.getresponse()
                return reply.status, {k.lower():v for k,v in reply.getheaders()}, reply.read()
            finally:
                connection.close()
        try:
            original = 0
            compressed = 0
            for path in ("/app.js", "/style.css", "/kerov-advanced.css", "/"):
                filename = web.ASSETS[path][0]
                expected = web.panel_stylesheet(panel_dir) if path == "/style.css" else (panel_dir / filename).read_bytes()
                status, headers, body = get(path, {"Accept-Encoding":"gzip, br"})
                assert status == 200 and headers["content-encoding"] == "gzip"
                assert headers["vary"] == "Accept-Encoding" and gzip.decompress(body) == expected
                original += len(expected)
                compressed += len(body)
                if path == "/":
                    assert headers["cache-control"] == "no-store" and "etag" not in headers
                    continue
                assert headers["cache-control"] == "private, no-cache"
                status, cached, body = get(path, {"Accept-Encoding":"gzip", "If-None-Match":headers["etag"]})
                assert status == 304 and body == b"" and cached["etag"] == headers["etag"]
                status, plain, body = get(path, {"Accept-Encoding":"gzip;q=0", "If-None-Match":headers["etag"]})
                assert status == 200 and body == expected and "content-encoding" not in plain
                assert plain["etag"] != headers["etag"]
            assert compressed < original * .4
            status, headers, body = get("/api/snapshot", {"Accept-Encoding":"gzip"})
            assert status == 401 and headers["cache-control"] == "no-store"
            assert "etag" not in headers and "content-encoding" not in headers
            # Revalidation must reflect replacement even if sizes are identical.
            asset = tmp_path / "asset.js"
            asset.write_bytes(b"first")
            one = web.asset_bytes(tmp_path, asset.name)
            other = tmp_path / "new.js"
            other.write_bytes(b"other")
            other.replace(asset)
            two = web.asset_bytes(tmp_path, asset.name)
            assert one[2] != two[2] and two[0] == b"other"
        finally:
            server.shutdown()
            thread.join(3)


def test_audit_rotation_and_permissions(tmp_path):
    with patch.object(audit, "MAX_BYTES", 512):
        for i in range(50):
            audit.record(tmp_path, "admin", "login", 200 if i % 2 else 401)
        logs = list(tmp_path.glob("audit.jsonl*"))
        assert len(logs) == 2
        assert all(p.stat().st_size <= 512 and p.stat().st_mode & 0o777 == 0o600 for p in logs)
        result = audit.recent(tmp_path)
        assert result["available"] and 0 < len(result["events"]) < 50
        assert result["events"][0]["status"] == 200
    target = tmp_path / "not-a-log"
    target.write_text("never touch")
    (tmp_path / "audit.jsonl").unlink()
    (tmp_path / "audit.jsonl").symlink_to(target)
    audit.record(tmp_path, "admin", "login", 200)
    assert target.read_text() == "never touch"
    assert not audit.recent(tmp_path)["available"]


def test_panel_transaction_rolls_back_old_files_and_active_service(tmp_path):
    recovery = tmp_path / "recovery"
    recovery.mkdir()
    old = {tmp_path / f: f"old:{f}" for f in ("login.json", "cert", "key", web.UNIT)}
    old[recovery / "secret"] = "old password recovery"
    for path, contents in old.items():
        path.write_text(contents)
    with patch.multiple(web, STATE=tmp_path, PASSWORD_PATH=tmp_path / "login.json", CERT=tmp_path / "cert", KEY=tmp_path / "key", PASSWORD_RECOVERY_DIR=recovery), \
            patch.object(kerov, "SYSTEMD_DIR", tmp_path), patch.object(kerov, "run_cmd", side_effect=[SimpleNamespace(stdout="active"), SimpleNamespace(stdout="enabled")]), patch.object(web, "command") as cmd:
        with pytest.raises(RuntimeError, match="test failure"):
            with web.panel_transaction(True):
                for path in old:
                    path.write_text("new content")
                (recovery / "new").write_text("new secret")
                raise RuntimeError("test failure")
        assert all(path.read_text() == contents for path, contents in old.items())
        assert not (recovery / "new").exists()
        cmd.assert_any_call("systemctl", "stop", web.UNIT, timeout=40)
        cmd.assert_any_call("systemctl", "daemon-reload")
        cmd.assert_any_call("systemctl", "enable", web.UNIT)
        cmd.assert_any_call("systemctl", "start", web.UNIT, timeout=40)
        assert not any(c.args[1] == "disable" for c in cmd.call_args_list)
        assert not list(tmp_path.glob("panel-rollback-*"))
