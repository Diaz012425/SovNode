# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['src\\ui\\sovnode_qt.py'],
    pathex=['src', 'src/core', 'src/tools', 'src/ui'],
    binaries=[],
    datas=[('logo.ico', '.'), ('src/logo.png', 'src'), ('assets/fonts', 'assets/fonts'), ('src/core/estilos', 'estilos'), ('src/core/juegokit.js', '.'), ('src/core/kit_juego', 'kit_juego'), ('src/core/natura3d.js', '.'), ('src/core/plugins_catalogo.json', '.'), ('src/core/plugins_incluidos', 'plugins_incluidos'), ('src/core/sovnode3d.js', '.'), ('src/core/webkit.css', '.'), ('src/core/webkit.js', '.'), ('src/core/webkit_iconos.svg', '.'), ('src/core/webkit_iconos_alias.json', '.'), ('src/core/webkit_iconos_cat.json', '.'), ('src/core/webkit_temas.json', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SovNode',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['logo.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SovNode',
)
