param([string]$ResumeExe = '')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
if ([Environment]::OSVersion.Version.Build -lt 22000) { throw 'Esta candidata requer Windows 11 x64.' }
$process = Start-Process -FilePath "$env:SystemRoot\System32\wsl.exe" -ArgumentList '--install','--no-distribution','--web-download' -Verb RunAs -PassThru -Wait -WindowStyle Hidden
if ($process.ExitCode -notin @(0, 3010)) { throw "O Windows nao concluiu a preparacao do WSL (codigo $($process.ExitCode)). Verifique virtualizacao, permissao de administrador ou liberacao da TI." }
if ($ResumeExe -and (Test-Path -LiteralPath $ResumeExe)) {
  $key = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce'
  New-Item -Path $key -Force | Out-Null
  New-ItemProperty -Path $key -Name 'GeneInDesktopResume' -Value ('"' + $ResumeExe + '" --resume-setup') -PropertyType String -Force | Out-Null
}
if ($process.ExitCode -eq 3010) { Write-Output 'Reinicie o Windows para concluir a preparacao. O Gene-In sera reaberto no proximo logon.' }
else { Write-Output 'Preparacao WSL solicitada. Se o recurso ainda nao estiver disponivel, reinicie o Windows. O Gene-In sera reaberto no proximo logon.' }
