# Installs High Native for you alone, on Windows. No administrator rights are used.
#   irm __ADDRESS__/install.ps1 | iex

function Install-HighNative {
    $ErrorActionPreference = "Stop"
    $address = if ($env:HN_ADDRESS) { $env:HN_ADDRESS } else { "__ADDRESS__" }
    $version = "__VERSION__"
    $wheel = "highnative-$version-py3-none-any.whl"
    $expected = "__SHA256__"
    $home_folder = if ($env:HN_HOME) { $env:HN_HOME } else { Join-Path $env:LOCALAPPDATA "HighNative" }

    # "py" is the launcher from python.org. A bare "python" may only be the Store's placeholder.
    $python = $null
    foreach ($name in "py", "python", "python3") {
        if (Get-Command $name -ErrorAction SilentlyContinue) {
            try {
                & $name -c "import sys; sys.exit(sys.version_info < (3, 10))" 2>$null
                if ($LASTEXITCODE -eq 0) { $python = $name; break }
            } catch { }
        }
    }
    if (-not $python) {
        throw "High Native needs Python 3.10 or newer. Get it from https://www.python.org/downloads/ and run this again."
    }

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

        Write-Host "Installing into $home_folder..."
        $venv = Join-Path $home_folder "venv"
        & $python -m venv --clear $venv
        if ($LASTEXITCODE -ne 0) { throw "Python could not make its own folder in $venv." }
        & (Join-Path $venv "Scripts\python.exe") -m pip install --quiet $file
        if ($LASTEXITCODE -ne 0) { throw "The installation did not finish. See the message above." }
    } finally {
        Remove-Item -Recurse -Force $work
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
    Write-Host "To run .hn files by double-clicking them: hn --setup"
}

Install-HighNative
