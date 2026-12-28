#Requires -Version 5.1


<#
.SYNOPSIS
Build and install Bend 2.0.41 and BendTT for Windows x64.
.DESCRIPTION
Run in 64-bit Windows PowerShell 5.1 or PowerShell 7 on Windows 10/11.
Uses Windows curl.exe and .NET. Allow 951 MB of downloads and about 5 GB
of free space. No administrator rights, Git, Python, GPU or SDK required.

This is an unofficial Windows build for the interpreter and proof workflow.
It patches path handling and kernel discovery in a temporary source copy.
It does not port the native C or GPU backends. To update, review the pinned
versions and Windows changes here. The upstream "bend update" targets Unix.

On repeat runs, the script tests an existing installation and repairs PATH.
It will not overwrite existing bin, bend2 or guide directories.
.PARAMETER InstallDir
Installation root. Defaults to the current user's .bend directory.
.PARAMETER NoPath
Leave the current process and saved user PATH unchanged.
.PARAMETER ArchiveDirectory
Read three verified ZIPs from this directory instead of using the network.
The filenames are bend-4196f03.zip, bun-windows-x64.zip and lean-4.34.0-windows.zip.
Use the URLs in Build-Bend2. Save the Bend commit archive as bend-4196f03.zip.
.EXAMPLE
.\Install-Bend2.ps1
.EXAMPLE
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\Install-Bend2.ps1
.EXAMPLE
.\Install-Bend2.ps1 -InstallDir C:\Tools\Bend2 -NoPath
.EXAMPLE
.\Install-Bend2.ps1 -ArchiveDirectory D:\Downloads
#>
[CmdletBinding()]
param(
    [ValidateNotNullOrEmpty()][string] $InstallDir = (Join-Path $env:USERPROFILE '.bend'),
    [switch] $NoPath,
    [ValidateNotNullOrEmpty()][string] $ArchiveDirectory
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
    throw 'Use a 64-bit PowerShell session on Windows x64.'
}
$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)
if (-not $NoPath -and $InstallDir.Contains(';')) {
    throw 'PATH cannot contain a directory with a semicolon. Choose another directory or use -NoPath.'
}
if ($ArchiveDirectory) {
    $ArchiveDirectory = (Resolve-Path -LiteralPath $ArchiveDirectory).ProviderPath
}
$commit = '4196f030447ad669a56a6fefa061203d8d0c1d5b' # bendlang/bend v2.0.41
$utf8 = [Text.UTF8Encoding]::new($false)
$bin = Join-Path $InstallDir 'bin'

function Invoke-BuildTool([string] $Program, [string[]] $Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE." }
}

function Expand-VerifiedZip([string] $Name, [string] $Url, [string] $Sha256) {
    if ($ArchiveDirectory) {
        $file = Join-Path $ArchiveDirectory $Name
    } else {
        $file = Join-Path $work $Name
        Write-Host "Downloading $Name"
        $curl = Join-Path $env:SystemRoot 'System32\curl.exe'
        Invoke-BuildTool $curl @('-q', '--fail', '--location', '--proto', '=https',
            '--retry', '3', '--connect-timeout', '30', '--output', $file, $Url)
    }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $Sha256) {
        throw "SHA-256 mismatch for $Name. Check the source and pinned version before retrying."
    }
    Write-Host "Verified $Name. Extracting..."
    [IO.Compression.ZipFile]::ExtractToDirectory($file, $work)
}

# Treat any upstream drift as an error. Use literal, case-sensitive replacements.
function Replace-Source([string] $Text, [string] $Old, [string] $New, [int] $Count = 1) {
    if ([regex]::Matches($Text, [regex]::Escape($Old)).Count -ne $Count) {
        throw "Unexpected Bend source. Check the Windows patch for '$Old'."
    }
    return $Text.Replace($Old, $New)
}

function Set-WindowsSources([string] $Source) {
    # Keep real filenames native for identity checks. Bend module names use '/'.
    $file = Join-Path $Source 'bend.ts'
    $text = [IO.File]::ReadAllText($file)
    $start = $text.IndexOf('export const BEND_DIR =', [StringComparison]::Ordinal)
    $end = $text.IndexOf('export const BASE_BEND =', [StringComparison]::Ordinal)
    if ($start -lt 0 -or $end -le $start) { throw 'Unexpected Bend resource path definition.' }
    $paths = @'
export const BEND_DIR = path.resolve(path.dirname(fs.realpathSync(process.execPath)), "..", "bend2");
function modulePath(from: string, to: string): string {
  return path.relative(from, to).split(path.sep).join("/");
}

'@
    $text = $text.Substring(0, $start) + $paths + $text.Substring($end)
    $text = Replace-Source $text 'real.slice(0, real.lastIndexOf("/") + 1)' 'path.join(path.dirname(real), path.sep)'
    $text = Replace-Source $text 'path.posix.resolve(dir, rel)' 'path.resolve(dir, rel)'
    $text = Replace-Source $text 'path.posix.relative(' 'modulePath(' 2
    $text = Replace-Source $text 'fs.realpathSync(BEND_LIB) + "/"' 'fs.realpathSync(BEND_LIB) + path.sep'
    $text = Replace-Source $text 'got.slice(lib.length)' 'got.slice(lib.length).split(path.sep).join("/")' 2
    [IO.File]::WriteAllText($file, $text, $utf8)

    $file = Join-Path $Source 'main.ts'
    $text = Replace-Source ([IO.File]::ReadAllText($file)) 'const BUILD = "";' 'const BUILD = "+win";'
    [IO.File]::WriteAllText($file, $text, $utf8)

    # Use the bundled kernel unless the caller explicitly selects another one.
    $file = Join-Path $Source 'safe.ts'
    $text = [IO.File]::ReadAllText($file)
    $start = $text.IndexOf('function kernel_bin(): string {', [StringComparison]::Ordinal)
    $end = $text.IndexOf('// a child run to its end:', [StringComparison]::Ordinal)
    if ($start -lt 0 -or $end -le $start) { throw 'Unexpected BendTT discovery code.' }
    $kernel = @'
function kernel_bin(): string {
  return process.env.BENDTT || path.join(path.dirname(fs.realpathSync(process.execPath)), "bendtt.exe");
}

'@
    [IO.File]::WriteAllText($file, $text.Substring(0, $start) + $kernel + $text.Substring($end), $utf8)
}

function Build-Bend2([string] $Stage) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    Expand-VerifiedZip 'bend-4196f03.zip' "https://codeload.github.com/bendlang/bend/zip/$commit" `
        'f911fe2c5352583e86ec9b90caeb11fbc3509c01d18e76660151db25924f8c14'
    Expand-VerifiedZip 'bun-windows-x64.zip' `
        'https://github.com/oven-sh/bun/releases/download/bun-v1.4.2/bun-windows-x64.zip' `
        'ce4c17497b2f29712a99d3d53f028de28cd42e3bacb8589599e7f000e49b6405'
    Expand-VerifiedZip 'lean-4.34.0-windows.zip' `
        'https://github.com/leanprover/lean4/releases/download/v4.34.0/lean-4.34.0-windows.zip' `
        'd382797e1abb1becd1b22593c059c223bf0698f6593bb9cdeddbf7fe23f54ca0'

    $repo = Join-Path $work "bend-$commit"
    $source = Join-Path $repo 'bend2'
    $bun = Join-Path $work 'bun-windows-x64\bun.exe'
    $lean = Join-Path $work 'lean-4.34.0-windows\bin'
    $out = Join-Path $Stage 'bin'
    $resources = Join-Path $Stage 'bend2'
    [void][IO.Directory]::CreateDirectory($out)
    [void][IO.Directory]::CreateDirectory($resources)
    Set-WindowsSources $source
    Copy-Item -LiteralPath (Join-Path $repo 'guide') -Destination $Stage -Recurse
    Copy-Item -LiteralPath (Join-Path $repo 'LICENSE') -Destination $resources
    foreach ($name in 'base.bend', 'bendtt.lean', 'effs') {
        Copy-Item -LiteralPath (Join-Path $source $name) -Destination $resources -Recurse
    }
    $oldPath = $env:Path
    Push-Location -LiteralPath $source
    try {
        Write-Host 'Compiling BendTT with Lean 4.34.0. This can take several minutes.'
        $env:Path = "$lean;$oldPath"
        Invoke-BuildTool "$lean\lean.exe" @('-c', 'bendtt.c', 'bendtt.lean')
        Invoke-BuildTool "$lean\leanc.exe" @('-O3', '-DNDEBUG', 'bendtt.c', '-o', 'bendtt.exe')
        Copy-Item -LiteralPath 'bendtt.exe' -Destination $out
        Write-Host 'Building Bend 2.0.41 with Bun 1.4.2.'
        Invoke-BuildTool $bun @('build', '--compile', '--no-compile-autoload-dotenv',
            '--no-compile-autoload-bunfig', '--outfile', "$out\bend.exe", 'main.ts')
    } finally {
        Pop-Location
        $env:Path = $oldPath
    }
    try {
        New-Item -ItemType HardLink -Path "$out\bend2.exe" -Target "$out\bend.exe" | Out-Null
    } catch {
        Copy-Item -LiteralPath "$out\bend.exe" -Destination "$out\bend2.exe"
    }
}

function Test-Bend2([string] $Root) {
    foreach ($item in 'bin\bend.exe','bin\bend2.exe','bin\bendtt.exe','bend2\base.bend','bend2\effs','guide\GUIDE.md') {
        if (-not (Test-Path -LiteralPath (Join-Path $Root $item))) {
            throw "Missing $item in $Root. Choose a new -InstallDir to keep the existing files intact."
        }
    }
    $test = Join-Path $work 'proof with spaces'
    [void][IO.Directory]::CreateDirectory($test)
    [IO.File]::WriteAllText("$test\LAWS.bend", "import Base`n`nlaw one:`n  {1n == 1n : Nat}`n", $utf8)
    [IO.File]::WriteAllText("$test\PROOF.bend", "import Base`nimport ./LAWS.bend as Laws`n`ndef Laws.one():`n  {==}`n", $utf8)
    $version = Invoke-BuildTool "$Root\bin\bend.exe" @('version')
    if ($version -cne 'bend 2.0.41+win') { throw "Found $version. Choose a different -InstallDir." }
    $result = Invoke-BuildTool "$Root\bin\bend2.exe" @("$test\PROOF.bend", '--verdict')
    if (($result -join ' ') -cne 'ALL PROOFS CHECK') { throw "BendTT verification failed. $result" }
    Write-Host "$version passed the import and BendTT proof test."
}

function Send-EnvironmentChange {
    # Tell Explorer to pick up the new user PATH for future applications.
    try {
        if (-not ('BendInstaller.NativeMethods' -as [type])) {
            Add-Type -Namespace BendInstaller -Name NativeMethods -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("user32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
public static extern System.IntPtr SendMessageTimeout(System.IntPtr hwnd, uint msg,
    System.UIntPtr wParam, string lParam, uint flags, uint timeout, out System.UIntPtr result);
'@
        }
        $reply = [UIntPtr]::Zero
        $sent = [BendInstaller.NativeMethods]::SendMessageTimeout(
            [IntPtr]0xffff, 0x1a, [UIntPtr]::Zero, 'Environment', 2, 2000, [ref]$reply)
        if ($sent -eq [IntPtr]::Zero) { throw 'Broadcast timed out.' }
    } catch {
        Write-Warning 'PATH was saved. Sign out and back in if new terminals cannot find bend.'
    }
}

function Add-BendPath([string] $Directory) {
    # Preserve unexpanded entries such as %USERPROFILE% and the registry value type.
    $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Environment')
    $changed = $false
    try {
        $raw = $key.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        $expanded = $key.GetValue('Path', '')
        $entries = $expanded -split ';' | ForEach-Object { $_.Trim().Trim('"').TrimEnd('\') }
        if ($entries -notcontains $Directory) {
            $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
            if ($key.GetValueNames() -contains 'Path') { $kind = $key.GetValueKind('Path') }
            if ($raw -and -not $raw.EndsWith(';')) { $raw += ';' }
            $key.SetValue('Path', ($raw + $Directory), $kind)
            $changed = $true
        }
    } finally {
        $key.Close()
    }
    if ($changed) { Send-EnvironmentChange }
    $entries = $env:Path -split ';' | ForEach-Object { $_.Trim().Trim('"').TrimEnd('\') }
    if ($entries -notcontains $Directory) {
        $env:Path = "$env:Path;$Directory"
    }
    $command = Get-Command bend -ErrorAction SilentlyContinue
    if (-not $command -or $command.Source -ne "$Directory\bend.exe") {
        Write-Warning "Another command may shadow Bend. Use $Directory\bend.exe explicitly."
    }
    Write-Host 'User PATH configured. Restart other terminals and applications to pick up the change.'
}

$work = Join-Path $InstallDir ('.install-' + [guid]::NewGuid().ToString('N').Substring(0, 12))
$savedKernel = $env:BENDTT
$savedTelemetry = $env:BEND_NO_TELEMETRY
[void][IO.Directory]::CreateDirectory($InstallDir)
New-Item -ItemType Directory -Path $work | Out-Null
try {
    $env:BENDTT = $null
    $env:BEND_NO_TELEMETRY = '1'
    $parts = @('bend2', 'guide', 'bin')
    $existing = $parts | Where-Object { Test-Path -LiteralPath (Join-Path $InstallDir $_) }
    if ($existing) {
        Write-Host "Checking existing files in $InstallDir"
        Test-Bend2 $InstallDir
    } else {
        $stage = Join-Path $work 'stage'
        Build-Bend2 $stage
        Test-Bend2 $stage
        # Publish only after testing. Move directories on the same volume,
        # preserve other .bend data and roll back only our own moves on error.
        $moved = @()
        try {
            foreach ($part in $parts) {
                [IO.Directory]::Move((Join-Path $stage $part), (Join-Path $InstallDir $part))
                $moved += $part
            }
            Test-Bend2 $InstallDir
        } catch {
            foreach ($part in $moved) {
                [IO.Directory]::Move((Join-Path $InstallDir $part), (Join-Path $stage $part))
            }
            throw
        }
    }
} finally {
    $env:BENDTT = $savedKernel
    $env:BEND_NO_TELEMETRY = $savedTelemetry
    # Only remove the private build directory created by this run.
    $folder = Get-Item -LiteralPath $work -Force
    $parent = (Get-Item -LiteralPath $InstallDir -Force).FullName.TrimEnd('\')
    if ($folder.Parent.FullName.TrimEnd('\') -eq $parent -and
        $folder.Name -match '^\.install-[0-9a-f]{12}$' -and
        -not ($folder.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        try { [IO.Directory]::Delete($folder.FullName, $true) }
        catch { Write-Warning "Could not remove $work. $($_.Exception.Message)" }
    } else {
        Write-Warning "Unexpected build directory. Left $work untouched."
    }
}
if (-not $NoPath) { Add-BendPath $bin }
if ($savedKernel) { Write-Warning 'Your existing BENDTT variable overrides the bundled kernel.' }
Write-Host "Bend is ready in $bin"
