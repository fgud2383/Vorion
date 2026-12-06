# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

_YTDLP_SUBMODULES = collect_submodules("yt_dlp")

block_cipher = None
ROOT = Path(SPECPATH)

# NOT: config/ ve memory/ klasorleri komple eklenmez; yoksa api_keys.json ve
# kisisel hafiza .exe'nin icine girip paylasilirdi. Sadece ornek ayar dosyasi eklenir.
datas = []
for folder in ("Icon", "SFX", "Fonts", "core", "mobile_ui", "themes"):
    p = ROOT / folder
    if p.exists():
        datas.append((str(p), folder))
example_cfg = ROOT / "config" / "api_keys.example.json"
if example_cfg.exists():
    datas.append((str(example_cfg), "config"))

icon_path = ROOT / "Icon" / "vorion.ico"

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
        "services.focus_guard",
        "services.math_formatter",
        "yt_dlp",
    ] + _YTDLP_SUBMODULES + [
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
        "pystray",
        "keyboard",
        "pypdfium2",
        "core.vad_engine",
        "core.pin_security",
        "services.meeting_recorder",
        "services.spaced_repetition",
        "services.ollama_client",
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
        "numpy.testing",
        "numpy.f2py",
        "numpy.distutils",
        "numpy.doc",
        "PIL.AvifImagePlugin",
        "PIL.WebPImagePlugin",
        "PIL.ImageCms",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=True,
)

# Kullanilmayan buyuk binary ve Tcl/Tk yerellestirme/demo dosyalarini cikar
_DROP_BIN_SUBSTRINGS = (
    "opencv_videoio_ffmpeg",
    "pil\\_avif",
    "pil/_avif",
    "pil\\_webp",
    "pil/_webp",
    "pil\\_imagingcms",
    "pil/_imagingcms",
)
a.binaries = [
    b for b in a.binaries
    if not any(s in b[0].lower() for s in _DROP_BIN_SUBSTRINGS)
]

_DROP_DATA_PREFIXES = (
    "_tcl_data\\tzdata\\",
    "_tcl_data/tzdata/",
    "_tcl_data\\msgs\\",
    "_tcl_data/msgs/",
    "_tk_data\\msgs\\",
    "_tk_data/msgs/",
    "_tk_data\\demos\\",
    "_tk_data/demos/",
    "_tk_data\\images\\",
    "_tk_data/images/",
    "tcl\\tzdata\\",
    "tcl/tzdata/",
    "tcl\\msgs\\",
    "tcl/msgs/",
    "tk\\msgs\\",
    "tk/msgs/",
    "tk\\demos\\",
    "tk/demos/",
    "tk\\images\\",
    "tk/images/",
)
a.datas = [
    d for d in a.datas
    if not d[0].lower().startswith(_DROP_DATA_PREFIXES)
]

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
    icon=str(icon_path) if icon_path.exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="VORION",
)
