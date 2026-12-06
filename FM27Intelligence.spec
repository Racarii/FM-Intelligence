# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for FM27 Intelligence (Windows x64 native WebView2 desktop app)."""

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

hidden_imports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "fmsave",
    "webview",
    "webview.platforms.edgechromium",
    "webview.platforms.winforms",
    "clr",
    "clr_loader",
    "pythonnet",
]
hidden_imports += collect_submodules("fmsave")
hidden_imports += collect_submodules("backend")
hidden_imports += collect_submodules("clr_loader")
hidden_imports += collect_submodules("pythonnet")

datas = [
    ("frontend", "frontend"),
    ("assets/icon.ico", "assets"),
]
datas += collect_data_files("webview")
datas += collect_data_files("clr_loader")
datas += collect_data_files("pythonnet")
datas += collect_data_files("fmsave")

a = Analysis(
    ["desktop_app.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "_tkinter",
        "unittest",
        "pytest",
        "pip",
        "setuptools",
        "wheel",
        "IPython",
        "matplotlib",
        "numpy",
        "scipy",
        "pandas",
        "PIL",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FM27Intelligence",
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
    icon="assets/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="FM27Intelligence",
)
