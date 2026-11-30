# First-run setup, called by start.bat: installs anything that is missing.
Set-Location -LiteralPath $PSScriptRoot

function Update-SessionPath {
    # Picks up programs installed a moment ago without reopening the window.
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Find-Python {
    $candidates = @()
    $candidates += (Get-Command python.exe -All -ErrorAction SilentlyContinue).Source
    $candidates += Get-ChildItem "$env:LocalAppData\Programs\Python\Python3*\python.exe",
                                 "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue |
                   ForEach-Object { $_.FullName }
    foreach ($exe in $candidates) {
        if (-not $exe -or $exe -like '*\WindowsApps\*') { continue }  # Store placeholder
        & $exe -c "import sys, venv; sys.exit(0 if sys.version_info >= (3, 10) else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) { return $exe }
    }
}

function Test-Node {
    $node = (Get-Command node.exe -ErrorAction SilentlyContinue).Source
    if (-not $node) { return $false }
    $version = & $node --version
    return [int]($version.TrimStart('v').Split('.')[0]) -ge 22
}

function Install-Program($name, $id) {
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        throw "$name is missing and winget is not available. Install $name yourself (see README.md)."
    }
    Write-Host "`nInstalling $name..."
    winget install --exact --id $id --source winget --accept-source-agreements --accept-package-agreements
    Update-SessionPath
}

try {
    $missing = @()
    if (-not (Find-Python)) { $missing += 'Python' }
    if (-not (Test-Node)) { $missing += 'Node.js' }

    if ($missing) {
        Write-Host "This app needs: $($missing -join ' and ')."
        Write-Host "It can install them now with winget, which also accepts their licence terms."
        Write-Host "Windows may ask you for permission."
        if ((Read-Host "Install now? (Y/N)") -notmatch '^[Yy]') { throw 'Setup cancelled.' }
        if ($missing -contains 'Python') { Install-Program 'Python' 'Python.Python.3.13' }
        if ($missing -contains 'Node.js') { Install-Program 'Node.js' 'OpenJS.NodeJS.LTS' }
    }

    $python = Find-Python
    if (-not $python) { throw 'Python was not found. Restart the computer and run start.bat again.' }
    if (-not (Test-Node)) { throw 'Node.js 22 or newer was not found. Restart the computer and run start.bat again.' }

    Write-Host "`nInstalling the video tools. This takes a minute or two..."
    & $python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the .venv folder.' }
    & .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Could not install the video tools. Check your internet connection.' }

    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut("$PSScriptRoot\Video Cutter.lnk")
    $shortcut.TargetPath = "$PSScriptRoot\.venv\Scripts\pythonw.exe"
    $shortcut.Arguments = 'server.py'
    $shortcut.WorkingDirectory = $PSScriptRoot
    $shortcut.Save()
    Copy-Item -LiteralPath "$PSScriptRoot\Video Cutter.lnk" -Destination ([Environment]::GetFolderPath('Desktop'))

    Set-Content -LiteralPath .venv\installed.txt -Value 'ok' -Encoding ascii
    Write-Host "`nSetup finished. A Video Cutter shortcut is on your desktop."
} catch {
    Write-Host "`n$($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
