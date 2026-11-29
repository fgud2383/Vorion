"""
VORION v2.1.0 — Faz 4 Testleri (Hibrit AI Router + Ollama Auto-Fallback, Rolling Memory Sıkıştırma,
Token/Maliyet Sayacı ve iOS PWA Service Worker)
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from core.ai_router import HybridAIRouter
from core.memory_compressor import TokenCostTracker, compress_rolling_memory


class TestPhase4V21AIRouterMemoryAndPWA(unittest.TestCase):
    def test_ai_router_keeps_private_rag_local_and_falls_back_on_cloud_error(self):
        cloud_calls = []

        def fake_cloud(p):
            cloud_calls.append(p)
            raise RuntimeError("429 Quota Exceeded")

        def fake_local(p):
            return f"LOCAL_OK:{p[:16]}"

        router = HybridAIRouter(cloud_fn=fake_cloud, local_fn=fake_local)

        # Gizli belge sorgusu asla buluta gitmemeli
        backend, ans = router.route("Gizli datasheet voltajı nedir?", category="private_rag")
        self.assertEqual(backend, "local_llm")
        self.assertTrue(ans.startswith("LOCAL_OK:"))
        self.assertEqual(len(cloud_calls), 0)

        # Bulut hata/kota verince otomatik yerel modele düşmeli
        backend2, ans2 = router.route("Genel bir soru", category="general_cloud")
        self.assertEqual(backend2, "local_llm")
        self.assertTrue(ans2.startswith("LOCAL_OK:"))
        self.assertEqual(len(cloud_calls), 1)

    def test_rolling_memory_compression_and_token_cost_tracker(self):
        entries = [{"role": "user", "text": f"Mesaj {i}"} for i in range(15)]
        compressed = compress_rolling_memory(entries, max_entries=10, keep_recent=5)
        self.assertEqual(len(compressed), 6)  # 1 rolling_summary + 5 recent
        self.assertEqual(compressed[0]["role"], "rolling_summary")
        self.assertEqual(compressed[0]["compressed_count"], 10)

        with tempfile.TemporaryDirectory() as td:
            tracker = TokenCostTracker(
                storage_path=Path(td) / "tokens.json",
                daily_token_limit=1000,
                monthly_token_limit=10000,
            )
            r1 = tracker.record_usage(400, 100)
            self.assertEqual(r1["day_tokens"], 500)
            self.assertEqual(r1["warning"], "")

            r2 = tracker.record_usage(300, 100)  # 900 / 1000 -> %90 uyarı
            self.assertEqual(r2["day_tokens"], 900)
            self.assertIn("%80", r2["warning"])
            self.assertGreater(r2["day_cost_usd"], 0.0)

    def test_ios_pwa_service_worker_exists(self):
        sw = Path("mobile_ui/sw.js").read_text(encoding="utf-8")
        self.assertIn("CACHE_NAME", sw)
        self.assertIn("addEventListener('push'", sw)


if __name__ == "__main__":
    unittest.main()
