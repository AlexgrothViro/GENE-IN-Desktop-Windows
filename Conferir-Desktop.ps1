param(
    [string]$PastaInstalada,
    [string]$ArquivoDeTeste,
    [string]$HashDeDadosEsperado
)

$ErrorActionPreference = 'Stop'
$shaEsperado = '3fad551ad61224145113dc7e3461199b6d840fb6'
$hashEsperado = 'e3d33c7865b8cef6c2483f0ee183f5d674210ef269beb75ef7f496100cd99d59'
$nomeInstalador = 'Gene-In-Desktop-0.2.0-Windows-x64.exe'

function Get-Sha256([string]$Caminho) {
    (Get-FileHash -LiteralPath $Caminho -Algorithm SHA256).Hash.ToLowerInvariant()
}

$recibo = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'CANDIDATO.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$manifesto = (Get-Content -LiteralPath (Join-Path $PSScriptRoot 'SHA256SUMS.txt') -Raw -Encoding UTF8).Trim()
$instalador = Get-Item -LiteralPath (Join-Path $PSScriptRoot $nomeInstalador)
$hash = Get-Sha256 $instalador.FullName
if ($recibo.desktop_commit -cne $shaEsperado -or $recibo.desktop_version -cne '0.2.0' -or
    $recibo.installer -cne $nomeInstalador -or $recibo.installer_bytes -ne $instalador.Length -or
    $hash -cne $hashEsperado -or $hash -cne $recibo.installer_sha256 -or $manifesto -cne "$hash  $nomeInstalador") {
    throw 'O instalador, o recibo e o SHA-256 esperado nao coincidem.'
}

$evidencia = [ordered]@{ pacote = 'OK'; commit = $shaEsperado; sha256Instalador = $hash }
if ($PastaInstalada) {
    $recursos = Join-Path $PastaInstalada 'resources'
    $build = Get-Content -LiteralPath (Join-Path $recursos 'build.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $hashBuild = Get-Sha256 (Join-Path $recursos 'build.json')
    $asar = Get-Sha256 (Join-Path $recursos 'app.asar')
    $fonte = Get-Sha256 (Join-Path $recursos 'source.tar')
    if ($build.desktop_commit -cne $shaEsperado -or $build.desktop_version -cne '0.2.0' -or
        $hashBuild -cne $recibo.build_json_sha256 -or $asar -cne $recibo.app_asar_sha256 -or $fonte -cne $recibo.source_archive_sha256 -or
        $fonte -cne $build.source_archive_sha256) {
        throw 'Os recursos instalados divergem do recibo da candidata.'
    }
    $evidencia.instalacao = 'OK'
    $evidencia.sha256BuildJson = $hashBuild
    $evidencia.sha256AppAsar = $asar
    $evidencia.sha256Fonte = $fonte
}

if ($HashDeDadosEsperado -and !$ArquivoDeTeste) { throw 'Informe tambem o arquivo de teste.' }
if ($ArquivoDeTeste) {
    $hashDosDados = Get-Sha256 $ArquivoDeTeste
    $evidencia.sha256ArquivoDeTeste = $hashDosDados
    if ($HashDeDadosEsperado) {
        if ($hashDosDados -ine $HashDeDadosEsperado) { throw 'O SHA-256 do arquivo de teste mudou.' }
        $evidencia.arquivoDeTestePreservado = 'OK'
    }
}

[PSCustomObject]$evidencia | ConvertTo-Json -Compress
