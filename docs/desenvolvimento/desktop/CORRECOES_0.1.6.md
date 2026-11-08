# Candidata 0.1.6 — abertura e diagnóstico

## Conclusão e causa ainda não confirmada

O erro ERR_FAILED (-2) da avaliação externa é um fato relatado pelo autor. A inspeção do instalador original, SHA-256 9e5be90e2a33bf0c8eff631f325104de596e5564a159f07c5db0607cd4dbe711, encontrou app.asar com 96.113 bytes e os três assets íntegros, iguais ao commit 5418bf9. Portanto, não há evidência de ausência de setup.html nesse pacote.

Na VM GeneIn-Win11-015, Windows sem WSL, a versão de diagnóstico 84cfd06 abriu após instalação NSIS e também pelo atalho. Reinstalar o instalador original 0.1.5 nessa mesma VM também abriu a tela. A falha anterior não foi reproduzida nesta sequência. Não é possível atribuir uma causa raiz específica, nem afirmar que uma alteração de caminho a corrigiu. Cache, condições transitórias e diferenças anteriores do ambiente permanecem hipóteses não demonstradas. Não houve restauração de checkpoint, alteração do WSL do host ou preparação de Linux nesta rodada.

## Alterações

- Log JSONL desde o início do processo principal em %LOCALAPPDATA%\Gene-In Desktop\logs\main.log; inclui versão, caminhos, modo empacotado, pedidos/respostas do protocolo, exceções, preload, did-fail-load e falhas de bootstrap. Rotação em 2 MiB para main.log.previous.
- Resolução explícita dos assets por app.getAppPath(): resources/app.asar/ui no pacote, desktop/ui no desenvolvimento. process.resourcesPath continua reservado aos recursos externos já existentes. Não foram movidos os assets para extraResources.
- Conferência de existência e tamanho dos três arquivos antes de abrir a janela; arquivo ausente/vazio gera diagnóstico com o caminho específico.
- Verificação de empacotamento produz ASSETS.json com lista completa, bytes e SHA-256 de cada arquivo e do app.asar. CANDIDATO.json mantém os campos anteriores e acrescenta a identidade do ASAR e nome desse manifesto.
- Teste verify-production-setup.cjs inicia o executável real, sem substituir main.cjs ou diálogos. Primeiro abre sem flags de depuração, com perfil temporário; depois abre outra instância por CDP em loopback para conferir tela, assets, preload, status IPC e captura. Não aciona preparar Windows/Gene-In. A CI executa esse teste além do harness anterior.

## Pacote esperado

app.asar: **99.281 bytes**. SHA-256 esperado: **efcb8af207fd6bac29bdb9aeaccf17708bf0f4bed78e8d7fc75b10f1decfd14c**. O recibo e ASSETS.json do instalador final são a autoridade para os bytes distribuídos. Os executores de teste não entram no ASAR.

| Arquivo no app.asar | Bytes |
|---|---:|
| `BASE.json` | 206 |
| `build-identity.cjs` | 1086 |
| `environment-recipe.json` | 591 |
| `linux/backup.sh` | 1383 |
| `linux/cancel-prepare.sh` | 531 |
| `linux/import_job.py` | 11146 |
| `linux/launch.sh` | 833 |
| `linux/mount-data.sh` | 316 |
| `linux/prepare.sh` | 3564 |
| `linux/registry.py` | 5251 |
| `linux/server.py` | 20000 |
| `locations.cjs` | 808 |
| `main-log.cjs` | 611 |
| `main.cjs` | 16852 |
| `package.json` | 243 |
| `policy.cjs` | 852 |
| `preload.cjs` | 812 |
| `rootfs.json` | 283 |
| `session-api.cjs` | 2099 |
| `tar-utils.cjs` | 1253 |
| `ui/setup.css` | 1174 |
| `ui/setup.html` | 2272 |
| `ui/setup.js` | 3013 |
| `windows/enable-wsl.ps1` | 1223 |
| `wsl.cjs` | 16491 |

Recursos externos: source.tar, build.json, genein.ico, windows/enable-wsl.ps1 e elevate.exe do empacotador. O executável Electron e demais recursos do runtime também acompanham o pacote Windows.

## Verificações e limites

24 testes Node aprovados, incluindo persistência/rotação do log e os casos anteriores de API e backup. O sandbox inicialmente bloqueou dois testes de loopback com EACCES; a repetição autorizada fora dessa restrição aprovou todos.

Pacote 8b5ae7b: verify-package aprovado; teste do executável real aprovado na abertura normal e no exame de tela/IPC. Logs e imagem serão entregues junto do instalador final, identificados pelo recibo. O commit final também deve repetir essas verificações.

A prova visual na VM não habilita WSL nem demonstra instalação completa do ambiente, UAC/reinicialização, processamento científico ou lotes. O resultado desta rodada limita-se à abertura do setup instalado e à observabilidade. A causa exata do ERR_FAILED externo continua pendente caso o erro volte a ocorrer; o novo main.log deve ser preservado nessa ocorrência.

Base científica d3aab5742683a80a74c31f4f3d7786b400ec945b preservada: src, scripts, config, dashboard, bundle, Makefile, pyproject e locks sem diferenças. Receita do ambiente permanece versão 1, identidade 9dc9742f2f7ab63f093814c064f02e5ff507ce4331c5ff277894de2ce8b53885.

Entrega exclusivamente na branch fix/desktop-0.1.6-setup-protocol. Nenhum merge ou push para main autorizado.
