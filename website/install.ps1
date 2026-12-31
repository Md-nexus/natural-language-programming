# Installs High Native for you alone, on Windows. No administrator rights are used.
#   irm __ADDRESS__/install.ps1 | iex

function Install-HighNative {
    $ErrorActionPreference = "Stop"
    $address = if ($env:HN_ADDRESS) { $env:HN_ADDRESS } else { "__ADDRESS__" }
    $version = "__VERSION__"
    $wheel = "highnative-$version-py3-none-any.whl"
    $expected = "__SHA256__"
    $home_folder = if ($env:HN_HOME) { $env:HN_HOME } else { Join-Path $env:LOCALAPPDATA "HighNative" }

    $work = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid())
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Write-Host "Downloading High Native $version..."
        $file = Join-Path $work $wheel
        Invoke-WebRequest -UseBasicParsing "$address/downloads/$wheel" -OutFile $file
        # Not Get-FileHash: Windows PowerShell started from PowerShell 7 cannot find it.
        $sha = [Security.Cryptography.SHA256]::Create()
        $found = ([BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($file)))) -replace "-", ""
        if ($found -ne $expected) {
            throw "The download is damaged or has been changed, so nothing was installed."
        }

        # A private copy of Python, fetched with uv (https://docs.astral.sh/uv/) into the same folder.
        Write-Host "Setting up a private copy of Python in $home_folder..."
        New-Item -ItemType Directory -Force -Path $home_folder | Out-Null
        $uv_folder = Join-Path $home_folder "uv"
        $env:UV_UNMANAGED_INSTALL = $uv_folder
        # Its own PowerShell, because uv's installer refuses the default execution policy.
        # PowerShell 7 hands its module folders down, and Windows PowerShell cannot use them, so reset them.
        $said = powershell -NoProfile -ExecutionPolicy Bypass -Command "`$env:PSModulePath = [Environment]::GetEnvironmentVariable('PSModulePath', 'Machine'); irm https://astral.sh/uv/0.14.0/install.ps1 | iex"
        $uv = Join-Path $uv_folder "uv.exe"
        if (-not (Test-Path $uv)) { $said | Out-Host; throw "Could not set up Python. Check your internet connection and run this again." }
        $env:UV_PYTHON_INSTALL_DIR = Join-Path $home_folder "python"
        $env:UV_CACHE_DIR = Join-Path $work "cache"
        $env:UV_LINK_MODE = "copy"
        $env:UV_NO_CONFIG = "1"
        $venv = Join-Path $home_folder "venv"
        & $uv venv --quiet --clear --managed-python --python 3.12 $venv
        if ($LASTEXITCODE -ne 0) { throw "Python could not be set up in $venv." }
        & $uv pip install --quiet --python (Join-Path $venv "Scripts\python.exe") $file
        if ($LASTEXITCODE -ne 0) { throw "The installation did not finish. See the message above." }
    } finally {
        Remove-Item -Recurse -Force $work
        Remove-Item -ErrorAction SilentlyContinue Env:UV_UNMANAGED_INSTALL, Env:UV_PYTHON_INSTALL_DIR, Env:UV_CACHE_DIR, Env:UV_LINK_MODE, Env:UV_NO_CONFIG
    }

    # A folder holding only hn, so adding it to PATH does not also add another Python.
    $bin = Join-Path $home_folder "bin"
    New-Item -ItemType Directory -Force -Path $bin | Out-Null
    Set-Content -Encoding ascii (Join-Path $bin "hn.cmd") '@"%~dp0..\venv\Scripts\hn.exe" %*'

    if (-not $env:HN_NO_PATH) {
        $path = [Environment]::GetEnvironmentVariable("Path", "User")
        if (($path -split ";") -notcontains $bin) {
            [Environment]::SetEnvironmentVariable("Path", (@($path, $bin) | Where-Object { $_ }) -join ";", "User")
            $env:Path += ";$bin"
        }
    }
    & (Join-Path $bin "hn.cmd") --version
    Write-Host "Done. Try: hn --version   (in a new terminal if this one does not find it)"
    if (-not $env:HN_NO_SETUP) {
        & (Join-Path $bin "hn.cmd") --setup | Out-Null
        if ($LASTEXITCODE -eq 0) { Write-Host "Double-clicking a .hn file now runs it. To turn that off: hn --remove-setup" }
        else { Write-Host "Double-clicking could not be set up. Try later with: hn --setup" }
    }
}

Install-HighNative
