$ErrorActionPreference = 'Stop'
$process = Start-Process -FilePath "$env:SystemRoot\System32\wsl.exe" -ArgumentList '--install','--no-distribution','--web-download' -Verb RunAs -PassThru -Wait -WindowStyle Hidden
if ($process.ExitCode -notin @(0, 3010)) { throw "O Windows não concluiu a preparação do WSL (código $($process.ExitCode)). Verifique virtualização, permissão de administrador ou liberação da TI." }
Write-Output 'Preparação WSL solicitada. Reinicie o computador se necessário e abra novamente o Gene-In.'
