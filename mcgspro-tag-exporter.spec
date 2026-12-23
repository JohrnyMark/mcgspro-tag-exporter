# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：单文件 exe、窗口模式（无控制台）。

在 Windows 上执行（见 docs/build.md）：
    pyinstaller mcgspro-tag-exporter.spec
产物：dist/McgsProTagExporter.exe
"""

a = Analysis(
    ["run_gui.py"],
    pathex=["src"],
    binaries=[],
    datas=[],
    hiddenimports=[
        "access_parser",   # 纯 Python 解析后端（动态导入，显式声明防漏）
        "openpyxl",        # Excel 导出（动态导入，显式声明防漏）
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pyodbc"],   # ACE 备选后端不打进 exe，保持体积小、免驱动
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="McgsProTagExporter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,         # 窗口模式，不弹控制台黑框
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon="assets/icon.ico",  # TODO: 有图标后放 assets/icon.ico 并取消注释
)
