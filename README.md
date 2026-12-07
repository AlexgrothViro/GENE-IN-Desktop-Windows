# Gene-In Desktop 0.2.0 para reteste em VM

**[Baixar instalador completo (.exe, 116,9 MiB)](https://media.githubusercontent.com/media/AlexgrothViro/GENE-IN-Desktop-Windows/89f176899543e346b3c5031d4a0cb7098e64afdc/Gene-In-Desktop-0.2.0-Windows-x64.exe)**

Use esse download direto. O botão **Code → Download ZIP** entrega um ponteiro Git LFS com extensão `.exe`.

Build `3fad551ad61224145113dc7e3461199b6d840fb6`. A candidata corrige o caminho do `micromamba` usado pelo Builder, verifica a transferência e a contagem de registros do banco e inclui o SHA-256 de `resources/build.json` no recibo.

Confira o arquivo antes de executar `Get-FileHash -Algorithm SHA256 -LiteralPath .\Gene-In-Desktop-0.2.0-Windows-x64.exe`.

SHA-256 esperado `e3d33c7865b8cef6c2483f0ee183f5d674210ef269beb75ef7f496100cd99d59`.

[Passo a passo na VM](PASSO-A-PASSO-VM.txt) · [Recibo](CANDIDATO.json) · [Manifesto SHA-256](SHA256SUMS.txt) · [Verificador](Conferir-Desktop.ps1)
