param([string]$ResumeExe = '')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
if ([Environment]::OSVersion.Version.Build -lt 22000) { throw 'Esta candidata requer Windows 11 x64.' }
$system = Join-Path $env:SystemRoot 'System32'

function Install-VerifiedWslPackage {
  # The versioned download also works when the WSL CLI cannot query releases/latest.
  $url = 'https://github.com/microsoft/WSL/releases/download/3.0.5/wsl.3.0.5.0.x64.msi'
  $expectedHash = '2313efc5873e3f8552f42e77f950fabd913c0289078fa89d2100f3421a525eaa'
  $directory = Join-Path ([IO.Path]::GetTempPath()) ('genein-wsl-' + [guid]::NewGuid().ToString('N'))
  $package = Join-Path $directory 'wsl.x64.msi'
  New-Item -ItemType Directory -Path $directory | Out-Null
  try {
    $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $package -TimeoutSec 900
    # Deny writes and replacement of the verified file until Windows Installer is done with it.
    $locked = [IO.File]::Open($package, 'Open', 'Read', 'Read')
    try {
      if ((Get-FileHash -InputStream $locked -Algorithm SHA256).Hash -ne $expectedHash) {
        throw 'A integridade do instalador oficial do WSL falhou.'
      }
      $signature = Get-AuthenticodeSignature -LiteralPath $package
      if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '^CN=Microsoft Corporation(,|$)') {
        throw 'A assinatura Microsoft do instalador do WSL nao foi validada.'
      }
      $msi = Start-Process -FilePath (Join-Path $system 'msiexec.exe') -ArgumentList '/i', ('"' + $package + '"'), '/quiet', '/norestart' -Verb RunAs -PassThru -Wait -WindowStyle Hidden
      if ($msi.ExitCode -notin @(0, 3010)) { throw "O instalador oficial do WSL falhou (codigo $($msi.ExitCode))." }
    } finally { $locked.Dispose() }
  } finally {
    Remove-Item -LiteralPath $package -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $directory -ErrorAction SilentlyContinue
  }

  $platform = Start-Process -FilePath (Join-Path $system 'dism.exe') -ArgumentList '/Online', '/Enable-Feature', '/FeatureName:VirtualMachinePlatform', '/All', '/NoRestart' -Verb RunAs -PassThru -Wait -WindowStyle Hidden
  if ($platform.ExitCode -notin @(0, 3010)) { throw "O Windows nao habilitou a Plataforma de Maquina Virtual (codigo $($platform.ExitCode))." }
  if (3010 -in @($msi.ExitCode, $platform.ExitCode)) { return 3010 }
  return 0
}

$process = Start-Process -FilePath (Join-Path $system 'wsl.exe') -ArgumentList '--install','--no-distribution' -Verb RunAs -PassThru -Wait -WindowStyle Hidden
$exitCode = $process.ExitCode
if ($exitCode -notin @(0, 3010)) {
  try { $exitCode = Install-VerifiedWslPackage }
  catch { throw "O comando do WSL falhou (codigo $($process.ExitCode)). A instalacao pelo MSI tambem falhou: $($_.Exception.Message)" }
}
$result = @{ exitCode = $exitCode; resumeRegistered = $false; resumeError = $null }
if ($ResumeExe) {
  try {
    if (-not (Test-Path -LiteralPath $ResumeExe -PathType Leaf)) { throw 'Executavel do Gene-In indisponivel.' }
    $command = '"' + $ResumeExe + '" --resume-setup'
    if ($command.Length -gt 260) { throw 'Caminho do Gene-In excede o limite de reabertura do Windows.' }
    $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce'
    if (-not (Test-Path -LiteralPath $key)) { New-Item -Path $key | Out-Null }
    New-ItemProperty -LiteralPath $key -Name 'GeneInDesktopResume' -Value $command -PropertyType String -Force | Out-Null
    $result.resumeRegistered = $true
  } catch {
    $result.resumeError = $_.Exception.Message
  }
}
$result | ConvertTo-Json -Compress
