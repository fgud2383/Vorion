import unittest
from pathlib import Path


class TestVorionV250Mobile(unittest.TestCase):
    def test_mobile_ui_v250_features_and_strict_mobile_separation(self):
        html = Path("mobile_ui/index.html").read_text(encoding="utf-8")
        js = Path("mobile_ui/vorion_modules.js").read_text(encoding="utf-8")
        sw = Path("mobile_ui/sw.js").read_text(encoding="utf-8")

        # 1. PC Sağlığı (CPU/RAM/DİSK/PİL) paneli mobilden tamamen kaldırılmış olmalı!
        self.assertNotIn('id="sCpu"', html)
        self.assertNotIn('id="sRam"', html)
        self.assertNotIn('id="sDisk"', html)
        self.assertNotIn('id="sBatt"', html)
        self.assertNotIn('data-widget-id="telemetry"', html)

        # 2. Sadece Mobil & Ortak v2.5.0 özellikleri
        for token in (
            'class="cmd-pill"',
            'openPcShutdownModal()',
            'executePcShutdown(',
            'openQrScannerModal()',
            'BarcodeDetector',
            '/api/pair_claim',
            'Bilgisayarda Aç',
            'openLiveCameraGuide()',
            'promptDeepResearch()',
            'openOfflineNotesModal()',
            'id="updateBanner"',
            'id="bgTaskPill"',
            'VORION_APP_VERSION',
            "localStorage.getItem('vorion_view_mode_v1') || 'zen'",
        ):
            self.assertIn(token, html, f"Eksik HTML/JS öğesi: {token}")

        for token in (
            "modelRouter",
            "selfVerify",
            "offlineCache",
            "indexedDB",
            "taskQueue",
            "updateChecker",
            "releases?per_page=10",
            "morningBrief",
            "/api/pc_shutdown",
            "/api/open_url",
            "/api/tasks/submit",
            "/api/live_vision",
            "/api/rag_query",
        ):
            self.assertIn(token, js, f"Eksik vorion_modules.js öğesi: {token}")

        self.assertIn("vorion-pwa-v4.4", sw)

        # 3. Android & Docs birebir byte senkronizasyonu
        self.assertEqual(html, Path("android_app/app/src/main/assets/index.html").read_text(encoding="utf-8"))
        self.assertEqual(html, Path("docs/index.html").read_text(encoding="utf-8"))
        self.assertEqual(js, Path("android_app/app/src/main/assets/vorion_modules.js").read_text(encoding="utf-8"))
        self.assertEqual(js, Path("docs/vorion_modules.js").read_text(encoding="utf-8"))
        self.assertEqual(sw, Path("android_app/app/src/main/assets/sw.js").read_text(encoding="utf-8"))
        self.assertEqual(sw, Path("docs/sw.js").read_text(encoding="utf-8"))

    def test_android_manifest_and_mainactivity_camera_security(self):
        manifest = Path("android_app/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
        ma = Path("android_app/app/src/main/java/com/vorionrobotics/vorion/MainActivity.java").read_text(encoding="utf-8")
        self.assertIn("android.permission.CAMERA", manifest)
        self.assertNotIn("BIND_NOTIFICATION_LISTENER_SERVICE", manifest)
        self.assertIn("onPermissionRequest", ma)
        self.assertIn("RESOURCE_VIDEO_CAPTURE", ma)
        self.assertIn("setAllowFileAccess(false)", ma)


if __name__ == "__main__":
    unittest.main()
