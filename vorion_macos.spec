# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

block_cipher = None
ROOT = Path(SPECPATH)

datas = []
for folder in ("Icon", "SFX", "Fonts", "core", "mobile_ui", "themes"):
    p = ROOT / folder
    if p.exists():
        datas.append((str(p), folder))
example_cfg = ROOT / "config" / "api_keys.example.json"
if example_cfg.exists():
    datas.append((str(example_cfg), "config"))

icns_path = ROOT / "Icon" / "vorion.icns"

a = Analysis(
    ["main.py"],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "mascot_overlay",
        "wakeup_listener",
        "remote_server",
        "services.gemini_extended",
        "services.media_generation",
        "services.drive_service",
        "services.url_analyzer",
        "services.expert_modes",
        "services.study_briefing",
        "services.task_queue",
        "services.deep_research",
        "services.model_router",
        "services.self_verify",
        "services.update_checker",
        "services.morning_brief",
        "services.mcp_client",
        "services.pc_agent",
        "services.live_vision",
        "services.rag_service",
        "services.youtube_downloader",
        "pystray",
        "pypdfium2",
        "core.vad_engine",
        "core.pin_security",
        "services.meeting_recorder",
        "services.spaced_repetition",
        "services.ollama_client",
        "yt_dlp",
        "pypdf",
        "qrcode",
        "qrcode.image.pil",
        "PIL._tkinter_finder",
        "pyaudio",
        "cv2",
        "psutil",
        "google.genai",
        "mss",
        "pyperclip",
        "pyautogui",
        "cryptography",
        "cryptography.hazmat.primitives.kdf.pbkdf2",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "setuptools",
        "pkg_resources",
        "distutils",
        "unittest",
        "pydoc",
        "pydoc_data",
        "doctest",
        "test",
        "tkinter.test",
        "lib2to3",
        "pip",
        "wheel",
        "pytest",
        "matplotlib",
        "scipy",
        "pandas",
        "IPython",
        "jupyter",
        "notebook",
    ],
    cipher=block_cipher,
    noarchive=True,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VORION",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icns_path) if icns_path.exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="VORION",
)

app = BUNDLE(
    coll,
    name="VORION.app",
    icon=str(icns_path) if icns_path.exists() else None,
    bundle_identifier="com.vorionrobotics.vorion",
    info_plist={
        "CFBundleName": "VORION",
        "CFBundleDisplayName": "V.O.R.I.O.N",
        "CFBundleShortVersionString": "2.5.0",
        "CFBundleVersion": "2.5.0",
        "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
        "NSMicrophoneUsageDescription": "V.O.R.I.O.N sesli sohbet için mikrofon erişimi gerektirir.",
        "NSCameraUsageDescription": "V.O.R.I.O.N canlı kamera analizi için kamera erişimi gerektirir.",
        "NSAppleEventsUsageDescription": "V.O.R.I.O.N Spotify, Music ve uygulama otomasyonu için izin gerektirir.",
    },
)
