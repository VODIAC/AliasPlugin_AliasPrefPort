$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $excludedModules = @(
        'numpy', 'PIL._avif', 'PIL._webp', 'PIL._imagingcms', 'PIL._imagingtk',
        'PIL.ImageQt', 'PIL.ImageShow', 'PIL.ImageTk', 'PIL.ImageCms', 'PIL.ImageWin',
        'PIL.ImageGrab', 'ssl', '_ssl', '_hashlib', 'sqlite3', 'unittest',
        'xmlrpc', 'pydoc', 'doctest'
    )
    $excludedModules += python -c "import PIL; print(*['PIL.' + name for name in PIL._plugins if name != 'PngImagePlugin'], sep=chr(10))"
    if ($LASTEXITCODE -ne 0) { throw 'Could not enumerate Pillow plugins.' }

    $excludeArguments = foreach ($module in $excludedModules) { '--exclude-module'; $module }
    python -m PyInstaller --clean --noconfirm --onefile --windowed --name AliasPrefPort --collect-data tkinterdnd2 --icon assets/port.ico --add-data "assets;assets" @excludeArguments app.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
} finally {
    Pop-Location
}
