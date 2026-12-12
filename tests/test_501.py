"""Regression coverage for Overal-Tun 5.0.1 control-plane changes."""
from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import kerov
import kerov_overal as overal
import kerov_overal_ops as ops
import kerov_overal_gateway as gateway
import kerov_web_form as form


def config(transport="tls"):
    return overal.defaults(dict(name="regression", engine="overal", transport=transport,
                                direction="reverse", iran_ip="192.0.2.1", foreign_ip="192.0.2.2",
                                tunnel_port=7443, psk="01"*32,
                                ports=[dict(bind=23456, target=23457, proto="both")]))


class OveralControlTest(unittest.TestCase):
    def test_domain_and_failover_capability(self):
        with self.assertRaisesRegex(ValueError, "public hostname"):
            overal.options(dict(config("stealth"), overal_shared=True))
        with self.assertRaisesRegex(ValueError, "fallback"):
            overal.options(dict(config("quic"), overal_failover=True))
        cfg = dict(config("stealth"), overal_shared=True, overal_domain="Tunnel.Example.com")
        self.assertEqual(overal.options(cfg)[2], "tunnel.example.com")
        for transport in ("tls", "wss"):
            overal.options(dict(config(transport), overal_failover=True))

    def test_locks_and_raw_key_rotation(self):
        cfg = dict(config("raw-icmp"), overal_ip_lock="auto")
        with self.assertRaisesRegex(ValueError, "server-wide"):
            overal.allowed_peers(cfg)
        cfg["overal_icmp_global_lock"] = True
        self.assertEqual(overal.allowed_peers(cfg), ["192.0.2.2"])
        updated = ops.rotate(cfg)
        self.assertEqual(cfg["psk"], updated["psk"])
        self.assertEqual(len(updated["overal_raw_secret"]), 64)
        self.assertNotEqual(updated["overal_raw_secret"], cfg["overal_raw_secret"])

    def test_ui_conditional_fields(self):
        schema = form.build(dict(direction="reverse", engine="overal", transport="stealth",
                                 values={"Let's Encrypt hostname (optional)":"edge.example.com",
                                         "Certificate setup":"standalone"}), True)
        fields = {item["id"] for item in schema["fields"]}
        self.assertIn("Share this Stealth HTTPS port by hostname?", fields)
        self.assertIn("Let's Encrypt email", fields)
        self.assertNotIn("Switch between TLS and WSS after repeated failures?", fields)

    def test_usage_counts_deduplicate_across_days(self):
        with tempfile.TemporaryDirectory() as root, patch.object(kerov, "KEROV_ETC", Path(root)):
            archive = ops.UsageArchive(config())
            rows = [
                dict(port=23456, protocol="tcp", received=100, sent=200),
                dict(port=23456, protocol="udp", received=10, sent=20),
            ]
            archive.observe(rows)
            archive.observe(rows)
            for _ in range(2):
                archive.connection("[id] [k" + "c"*20 + ".tcp-23456] get a user connection [192.0.2.2:11100]")
            today = date.today().isoformat()
            yesterday = (date.today()-timedelta(days=1)).isoformat()
            with archive.db() as db:
                db.execute("INSERT INTO clients SELECT ?,port,hash FROM clients WHERE day=?", (yesterday,today))
            summary = {(row["period"], row["protocol"]):row for row in ops.report("regression")}
            self.assertEqual(summary["today","tcp"]["received"], 100)
            self.assertEqual(summary["7days","tcp"]["uniqueIPs"], 1)
            self.assertEqual(summary["all","tcp"]["uniqueIPs"], 1)
            self.assertIsNone(summary["today","udp"]["uniqueIPs"])

    def test_gateway_detects_duplicate_sni(self):
        with tempfile.TemporaryDirectory() as root, patch.object(gateway, "RUNTIME", Path(root)):
            for name in ("alpha","beta"):
                folder = Path(root) / ("kerov-overal-"+name) / "overal-1234"
                folder.mkdir(parents=True)
                (folder/"gateway.ready").write_text('{"hostname":"edge.example.com","port":443}')
                (folder/"gateway.site").write_text("server {}")
            with self.assertRaisesRegex(ValueError, "already serves"):
                gateway._records()


if __name__ == "__main__":
    unittest.main()
