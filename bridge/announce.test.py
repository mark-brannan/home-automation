#!/usr/bin/env python3
# Tests for announce. Run: python3 bridge/announce.test.py
#
# A local HTTP server stands in for Home Assistant; nothing is spoken.
#
# What matters: the guidelines' screen refuses what a guest must not hear and
# what is too long, and passes a plain sentence; an alarm posts one announce
# call to every configured Echo with the token as a bearer header; a nudge
# speaks only after its wait, and a cancel before then keeps it silent; HA
# down is exit 1, a refused text exit 2.
#
# Cost per push: about 5 seconds (two nudges wait ~1 s each).
import http.server
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
TOOL = Path(__file__).resolve().parent / "announce"


class FakeHA(http.server.BaseHTTPRequestHandler):
    calls = []

    redirect = None

    def do_POST(self):
        if FakeHA.redirect:
            FakeHA.calls.append((self.path, self.headers["Authorization"], None))
            self.send_response(302)
            self.send_header("Location", FakeHA.redirect)
            self.end_headers()
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeHA.calls.append((self.path, self.headers["Authorization"], body))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"[]")

    def do_GET(self):
        FakeHA.calls.append((self.path, self.headers["Authorization"], None))
        self.send_response(200)
        self.end_headers()

    def log_message(self, *a):
        pass


class AnnounceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), FakeHA)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        FakeHA.calls.clear()
        FakeHA.redirect = None
        self.tmp = tempfile.TemporaryDirectory()
        cfg = Path(self.tmp.name) / "config.json"
        cfg.write_text(json.dumps({
            "ha_url": f"http://127.0.0.1:{self.server.server_port}",
            "targets": ["media_player.a", "media_player.b"]}))
        self.env = {**os.environ, "ANNOUNCE_CONFIG": str(cfg), "HOME_ASSISTANT_TOKEN": "t0k",
                    "ANNOUNCE_STATE": str(Path(self.tmp.name) / "state")}

    def tearDown(self):
        self.run_tool("cancel", "--quiet")
        self.tmp.cleanup()

    def run_tool(self, *args, env=None):
        return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True,
                              env=env or self.env, timeout=20)

    def test_screen_refuses_what_a_guest_must_not_hear(self):
        for text in ["The password is hunter2.", "See https://example.com now.",
                     "Mail me at a@b.co please.", "Key ghp_abcdefghijklmnopqrstuvwxyz12 leaked.",
                     "Card 4111 1111 1111 1111 declined.", "Check ~/.claude/state now.",
                     "**Bold** text.", "word " * 31, "x" * 201, " "]:
            r = self.run_tool("check", text)
            self.assertEqual(r.returncode, 2, text)
            self.assertIn("not spoken", r.stderr)

    def test_screen_passes_a_plain_sentence(self):
        r = self.run_tool("check", "The printer bed is over temperature. Check the workshop now.")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "ok"))

    def test_alarm_posts_one_announce_to_every_target(self):
        r = self.run_tool("alarm", "Smoke reading rising in the workshop. Go look now.")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(FakeHA.calls), 1)
        path, auth, body = FakeHA.calls[0]
        self.assertEqual(path, "/api/services/notify/alexa_media")
        self.assertEqual(auth, "Bearer t0k")
        self.assertEqual(body["target"], ["media_player.a", "media_player.b"])
        self.assertEqual(body["data"], {"type": "announce"})
        self.assertTrue(body["message"].startswith("Alert from Claude. Smoke"))
        self.assertNotIn("t0k", r.stdout + r.stderr)

    def test_to_overrides_targets_and_dry_run_sends_nothing(self):
        r = self.run_tool("alarm", "Test.", "--to", "media_player.c", "--dry-run")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)["target"], ["media_player.c"])
        self.assertEqual(FakeHA.calls, [])

    def test_refused_text_sends_nothing(self):
        r = self.run_tool("alarm", "The token is abc.")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(FakeHA.calls, [])

    def test_nudge_speaks_after_its_wait(self):
        r = self.run_tool("nudge", "A session is waiting on you.", "--after", "0.01")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(FakeHA.calls, [])
        deadline = time.time() + 8
        while not FakeHA.calls and time.time() < deadline:
            time.sleep(0.1)
        self.assertEqual(len(FakeHA.calls), 1)
        self.assertTrue(FakeHA.calls[0][2]["message"].startswith("Claude here. "))
        self.assertEqual(self.run_tool("pending").stdout, "")

    def test_cancel_before_the_wait_keeps_it_silent(self):
        self.run_tool("nudge", "A session is waiting on you.", "--after", "0.05")
        self.assertEqual(len(self.run_tool("pending").stdout.splitlines()), 1)
        r = self.run_tool("cancel")
        self.assertIn("cancelled 1", r.stdout)
        time.sleep(3.5)
        self.assertEqual(FakeHA.calls, [])

    def test_a_nudge_long_past_due_is_dropped_unspoken(self):
        pend = Path(self.env["ANNOUNCE_STATE"]) / "pending"
        pend.mkdir(parents=True, exist_ok=True)
        item = {"id": "stale001", "due": time.time() - 3600,
                "body": {"message": "Claude here. Old.", "target": ["x"], "data": {}}}
        (pend / "stale001.json").write_text(json.dumps(item))
        self.run_tool("_fire", "stale001")
        self.assertEqual(FakeHA.calls, [])
        self.assertFalse((pend / "stale001.json").exists())

    def test_pending_drops_a_nudge_whose_sleeper_is_gone(self):
        pend = Path(self.env["ANNOUNCE_STATE"]) / "pending"
        pend.mkdir(parents=True, exist_ok=True)
        item = {"id": "dead0001", "due": time.time() - 3600, "body": {"message": "Old."}}
        (pend / "dead0001.json").write_text(json.dumps(item))
        self.assertEqual(self.run_tool("pending").stdout, "")
        self.assertFalse((pend / "dead0001.json").exists())

    def test_a_failed_nudge_is_recorded_and_listed(self):
        cfg = Path(self.tmp.name) / "down2.json"
        with socket.socket() as sk:
            sk.bind(("127.0.0.1", 0))
            port = sk.getsockname()[1]
        cfg.write_text(json.dumps({"ha_url": f"http://127.0.0.1:{port}", "targets": ["x"]}))
        pend = Path(self.env["ANNOUNCE_STATE"]) / "pending"
        pend.mkdir(parents=True, exist_ok=True)
        item = {"id": "fail0001", "due": time.time(),
                "body": {"message": "Claude here. Hi.", "target": ["x"], "data": {}}}
        (pend / "fail0001.json").write_text(json.dumps(item))
        r = self.run_tool("_fire", "fail0001", env={**self.env, "ANNOUNCE_CONFIG": str(cfg)})
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAILED", self.run_tool("pending").stdout)

    def test_nudge_after_must_be_positive(self):
        self.assertEqual(self.run_tool("nudge", "Hi.", "--after", "-5").returncode, 2)

    def test_unreadable_config_is_exit_2(self):
        r = self.run_tool("alarm", "Test.", env={**self.env, "ANNOUNCE_CONFIG": "/nonexistent"})
        self.assertEqual(r.returncode, 2)

    def test_a_redirect_is_not_followed_with_the_token(self):
        FakeHA.redirect = f"http://127.0.0.1:{self.server.server_port}/elsewhere"
        r = self.run_tool("alarm", "Test.")
        self.assertEqual(r.returncode, 1)
        self.assertEqual([c[0] for c in FakeHA.calls], ["/api/services/notify/alexa_media"])

    def test_ha_down_is_exit_1(self):
        cfg = Path(self.tmp.name) / "down.json"
        with socket.socket() as sk:  # a port just freed refuses at once
            sk.bind(("127.0.0.1", 0))
            port = sk.getsockname()[1]
        cfg.write_text(json.dumps({"ha_url": f"http://127.0.0.1:{port}", "targets": ["x"]}))
        r = self.run_tool("alarm", "Test.", env={**self.env, "ANNOUNCE_CONFIG": str(cfg)})
        self.assertEqual(r.returncode, 1)
        self.assertIn("unreachable", r.stderr)


if __name__ == "__main__":
    unittest.main()
