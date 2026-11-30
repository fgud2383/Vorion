import base64
import datetime
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import remote_server
from services import (
    mcp_client,
    model_router,
    morning_brief,
    pc_agent,
    self_verify,
    task_queue,
    update_checker,
)


class TestVorionV250Backend(unittest.TestCase):
    def test_task_queue_lifecycle_and_progress(self):
        events = []

        def _cb(snap):
            events.append((snap["id"], snap["status"], snap["progress"]))

        task_queue.add_listener(_cb)
        try:
            def _work(x, progress_cb=None):
                if progress_cb:
                    progress_cb(40, "Yarıda")
                    progress_cb(90, "Bitiyor")
                return {"ok": True, "val": x * 2}

            tid = task_queue.submit("test_job", "Test Görevi", _work, 21)
            deadline = time.time() + 5.0
            st = task_queue.get(tid)
            while st.get("status") in ("queued", "running") and time.time() < deadline:
                time.sleep(0.03)
                st = task_queue.get(tid)
            self.assertEqual(st["status"], "done")
            self.assertEqual(st["progress"], 100)
            self.assertEqual(st["result"]["val"], 42)
            self.assertTrue(any(e[0] == tid and e[2] == 40 for e in events))
        finally:
            task_queue.remove_listener(_cb)

    def test_model_router_fast_vs_reasoning(self):
        fast = model_router.choose_model("Merhaba, saat kaç?")
        self.assertEqual(fast["tier"], "fast")
        self.assertEqual(fast["model"], model_router.FAST_MODEL)

        hard = model_router.choose_model(
            "Bu Python algoritmasının Big-O karmaşıklığını kanıtla ve optimize et:\n```python\ndef f(n): return n*n\n```"
        )
        self.assertEqual(hard["tier"], "reasoning")
        self.assertEqual(hard["model"], model_router.REASONING_MODEL)

    def test_self_verify_python_sandbox_and_math(self):
        good = self_verify.verify_reply("Sonuç:\n```python\nprint(6 * 7)\n```\nAyrıca 12 + 8 = 20 olur.")
        self.assertTrue(good["verified"])
        self.assertEqual(len(good["checks"]), 2)

        bad_math = self_verify.verify_reply("Hesap: 15 * 3 = 50")
        self.assertFalse(bad_math["verified"])
        self.assertEqual(bad_math["checks"][0]["kind"], "math")

        malicious = self_verify.verify_reply("```python\nimport os\nprint(os.getcwd())\n```")
        self.assertFalse(malicious["verified"])
        self.assertTrue(malicious["checks"][0].get("blocked"))

    def test_pc_agent_allowlist_and_path_restriction(self):
        planned = pc_agent.plan("İndirilenlerdeki pdf dosyalarını 'Dersler' klasörüne taşı")
        self.assertTrue(planned["ok"])
        self.assertTrue(len(planned["steps"]) >= 1)

        bad_act = pc_agent.execute_step({"action": "delete_everything", "params": {}})
        self.assertFalse(bad_act["ok"])

        bad_path = pc_agent.execute_step({"action": "list_dir", "params": {"path": "C:\\Windows\\System32"}})
        self.assertFalse(bad_path["ok"])

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "src"
            dst = root / "dst"
            src.mkdir()
            (src / "not1.txt").write_text("deneme", encoding="utf-8")
            res = pc_agent.execute_step(
                {"action": "copy_files", "params": {"src": str(src), "dst": str(dst), "pattern": "*.txt"}},
                extra_roots=[root],
            )
            self.assertTrue(res["ok"])
            self.assertTrue((dst / "not1.txt").exists())

    def test_mcp_client_config_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            cfg_path = Path(td) / "mcp_servers.json"
            with patch.object(mcp_client, "_config_path", return_value=cfg_path):
                bad = mcp_client.save_config({"servers": {"x": {"args": []}}})
                self.assertFalse(bad["ok"])

                ok = mcp_client.save_config({
                    "servers": {"demo": {"command": "python", "args": ["-V"], "env": {}, "enabled": True}}
                })
                self.assertTrue(ok["ok"])
                loaded = mcp_client.load_config()
                self.assertIn("demo", loaded["servers"])
                servers = mcp_client.list_servers()
                self.assertEqual(servers[0]["name"], "demo")

    def test_update_checker_compares_versions(self):
        fake = {
            "tag_name": "v2.6.0",
            "html_url": "https://github.com/fgud2383/Vorion/releases/tag/v2.6.0",
            "body": "Yeni özellikler",
            "assets": [
                {"name": "VORION-2.6.0-Windows-Setup.exe", "browser_download_url": "https://example.com/win.exe"},
            ],
        }
        with patch.object(update_checker, "_fetch_latest_json", return_value=fake):
            res = update_checker.check_latest("2.5.0")
            self.assertTrue(res["ok"])
            self.assertTrue(res["update_available"])
            self.assertEqual(res["latest"], "2.6.0")
            self.assertEqual(res["download_url_windows"], "https://example.com/win.exe")

            same = update_checker.check_latest("2.6.0")
            self.assertFalse(same["update_available"])

    def test_morning_brief_exam_countdown(self):
        today = datetime.date(2026, 12, 1)
        with patch.object(
            morning_brief,
            "get_app_config_value",
            return_value=[{"name": "Algoritma Finali", "date": "2026-12-06"}],
        ):
            res = morning_brief.build_morning_brief(today=today)
            self.assertTrue(res["ok"])
            self.assertTrue(any("5 gün" in item for item in res["items"]))

    def test_remote_v250_endpoints_pair_shutdown_and_open_url(self):
        srv = remote_server.VorionRemoteServer(port=0)
        srv.set_credentials("tester", "pass1234")
        handler_cls = None

        class _CaptureServer:
            def __init__(self, addr, hcls):
                nonlocal handler_cls
                handler_cls = hcls

            def serve_forever(self):
                pass

            def shutdown(self):
                pass

            def server_close(self):
                pass

        def dispatch(method, path, body_dict=None, token=""):
            raw_body = json.dumps(body_dict).encode("utf-8") if body_dict is not None else b""
            hdrs = {"Content-Length": str(len(raw_body)), "Content-Type": "application/json"}
            if token:
                hdrs["Authorization"] = f"Bearer {token}"
            h = handler_cls.__new__(handler_cls)
            h.path = path
            h.headers = hdrs
            h.client_address = ("127.0.0.1", 55556)
            h.rfile = io.BytesIO(raw_body)
            h.wfile = io.BytesIO()
            captured = {"code": 0}
            h.send_response = lambda code, msg=None: captured.__setitem__("code", code)
            h.send_header = lambda k, v: None
            h.end_headers = lambda: None
            if method == "GET":
                h.do_GET()
            else:
                h.do_POST()
            out = h.wfile.getvalue().decode("utf-8")
            return captured["code"], json.loads(out) if out else {}

        with patch.object(remote_server, "ThreadingHTTPServer", _CaptureServer):
            srv.start(with_tunnel=False)
            # 1. Create QR pair URI and claim it once (no auth needed for pair_claim)
            pair = srv.create_pair_uri()
            self.assertTrue(pair["ok"])
            self.assertTrue(pair["uri"].startswith("vorion://pair?d="))

            code, claimed = dispatch("POST", "/api/pair_claim", {"code": pair["code"]})
            self.assertEqual(code, 200)
            self.assertTrue(claimed["ok"])
            tok = claimed["token"]

            # Second claim with same one-time code must fail!
            code2, _ = dispatch("POST", "/api/pair_claim", {"code": pair["code"]})
            self.assertEqual(code2, 401)

            # 2. /api/pc_shutdown mocked (NEVER actually shut down the PC!)
            with patch.object(remote_server.subprocess, "run") as m_run:
                code, sd = dispatch("POST", "/api/pc_shutdown", {"action": "30m"}, token=tok)
                self.assertEqual(code, 200)
                self.assertTrue(sd["ok"])
                self.assertGreater(sd["scheduled_at"], 0)
                self.assertTrue(m_run.called)

                code, st = dispatch("GET", "/api/pc_shutdown", token=tok)
                self.assertEqual(code, 200)
                self.assertTrue(st["active"])

                code, cn = dispatch("POST", "/api/pc_shutdown", {"action": "cancel"}, token=tok)
                self.assertEqual(code, 200)
                self.assertTrue(cn["ok"])

            # 3. /api/open_url rejects dangerous schemes and allows https
            code, bad_u = dispatch("POST", "/api/open_url", {"url": "file:///C:/Windows/win.ini"}, token=tok)
            self.assertEqual(code, 400)
            code, bad_js = dispatch("POST", "/api/open_url", {"url": "javascript:alert(1)"}, token=tok)
            self.assertEqual(code, 400)

            with patch("webbrowser.open", return_value=True) as m_open:
                code, ok_u = dispatch("POST", "/api/open_url", {"url": "https://example.com/ders"}, token=tok)
                self.assertEqual(code, 200)
                self.assertTrue(ok_u["ok"])
                m_open.assert_called_once_with("https://example.com/ders")

            # 4. /api/model_route and /api/self_verify
            code, mr = dispatch("POST", "/api/model_route", {"prompt": "Merhaba"}, token=tok)
            self.assertEqual(code, 200)
            self.assertEqual(mr["tier"], "fast")

            code, sv = dispatch("POST", "/api/self_verify", {"text": "4 * 5 = 20"}, token=tok)
            self.assertEqual(code, 200)
            self.assertTrue(sv["verified"])

            srv.stop()


if __name__ == "__main__":
    unittest.main()
