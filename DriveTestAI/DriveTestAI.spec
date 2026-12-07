# -*- mode: python ; coding: utf-8 -*-
# Build on Windows:  build_exe.bat
# Output: dist\DriveTestAI.exe

from pathlib import Path

block_cipher = None
root = Path(SPECPATH).resolve().parent

a = Analysis(
    ["app.py"],
    pathex=[str(root), str(Path(SPECPATH).resolve())],
    binaries=[],
    datas=[],
    hiddenimports=[
        "analyze_volte_rca",
        "build_summary_ppt",
        "publish_report_v241",
        "DriveTestAI.engine",
        "DriveTestAI.ai_narrate",
        "openpyxl",
        "pptx",
        "pandas",
        "pyxlsb",
        "PIL",
        "matplotlib",
        "numpy",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="DriveTestAI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)
