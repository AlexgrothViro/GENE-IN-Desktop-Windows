# Rodada 0.1.6 — setup empacotado e diagnóstico — 06/11/2026

Consulte [CORRECOES_0.1.6.md](CORRECOES_0.1.6.md) para investigação, manifesto do ASAR e limites. O instalador original contém os assets; a falha externa não foi reproduzida após reinstalação da própria 0.1.5 na VM sem WSL. Não há causa raiz confirmada. A 0.1.6 acrescenta logs desde o início, preflight de assets e teste do executável real, sem entrada de teste no pacote. 24 testes Node e teste do win-unpacked aprovados. Evidências finais acompanham o recibo na pasta da candidata; o teste de abertura não comprova preparação integral do ambiente nem análises. Nenhuma alteração no WSL do host.

# Verificações da candidata desktop 0.1.5 — 05/11/2026

## Rodada atual: correções restantes do parecer da 0.1.4

23 testes Node e 32 Python aprovados, com ShellCheck. Os novos testes Windows usam arquivos reais e transporte WSL simulado para verificar falha de publicação, divergência de checksum, cleanup do parcial, preservação de parcial antigo, destino alheio e parcial substituído. Também há testes de reconhecimento por estágio, recibo de movimentação com falha de fsync, .new-* com conteúdo, guarda de receita e prazo de encerramento.

Correções e limites em REVISAO_0_1_5.md. A evidência antiga da 0.1.4 tinha campos declarativos em verify-recovery; esses valores não são uma medição independente da falha de reconhecimento. O verificador desta rodada tenta efetivamente escrever/acessar os diretórios e exige, no diagnóstico do Electron, a falha de movimentação correspondente ao cenário.

| Prova 0.1.5 | Resultado | Evidência |
|---|---|---|
| Node/Windows | 23 testes aprovados, incluindo cinco casos de falha do backup com arquivos Windows reais. | [Node](evidencias-0.1.5/node.txt) |
| Python/Shell | 32 testes aprovados e ShellCheck sem avisos. | [Python/Shell](evidencias-0.1.5/python-shell.txt) |
| WSL | Mesmo prefixo da 0.1.4 reutilizado, pip check e 167 identidades aprovados, abertura/reinício/remontagem/EOF aprovados. | [Runtime](evidencias-0.1.5/runtime.txt) |
| Permissão e reconhecimento pelo Electron | UID 1000, modo do diretório de revisão 0500 e estágio 0000; tentativas efetivas de escrita/acesso negadas. Diagnóstico contém o erro de rename para import-review e seu identificador exclusivo. Painel/importação e lock liberado conferidos. | [Recuperação medida](evidencias-0.1.5/recovery-measured.txt), [diagnóstico](evidencias-0.1.5/diagnostic.txt) |
| Backup normal | Exportação Windows/WSL e checksum aprovados; conteúdo externo de link presente como arquivo regular no TAR. | [Backup](evidencias-0.1.5/backup.txt) |

Essas provas usaram o código em `a56a1dc715df1dabaf9cddf43a012555a140417a`. A candidata final acrescenta estas evidências/documentação; recibo e checks identificam o commit exato, com logs finais de repetição junto do instalador. Três testes de documentação foram aprovados. O pacote de teste tem entrada e diálogos automatizados, não é NSIS instalado. Os cenários de disco cheio real, Windows limpo, suspensão e análise científica/lotes continuam sem aceite nesta rodada.

## Rodada anterior: candidata 0.1.4

### Revisão da 0.1.3

16 testes Node e 30 Python aprovados, com ShellCheck e três testes de documentação. Incluem conexão HTTP aceita sem resposta, timeout/fechamento de stdin, recuperação com erro por estágio, ack sem permissão com health disponível, parcial anterior preservado, TAR interrompido com limpeza, ciclo de link e recuperação de .new-* sem atingir criador vivo.

Correções por achado e limites em REVISAO_0_1_4.md. A receita agora tem versão explícita; a adoção desse identificador criou um prefixo novo uma vez, preservando os anteriores. Os testes abaixo usaram o adaptador em `328e3cad5b99ee9baeba4cdc35b89aa5bfe249e3`; a revisão final acrescenta estas evidências/documentação. Recibo externo e checks do GitHub identificam o commit exato do instalador final; logs de repetição final ficam junto dele. Testes unitários não são apresentados como instalação do produto.

| Ensaio 0.1.4 | Resultado | Evidência |
|---|---|---|
| Node/Python/Shell/documentação | 16 + 30 testes, ShellCheck e três testes de links aprovados. | [Node](evidencias-0.1.4/node.txt), [Python/Shell/docs](evidencias-0.1.4/python-shell-docs.txt) |
| WSL e identidade da receita | Novo prefixo com versão explícita, pip check e 167 identidades conferidas; abertura, reinício/remontagem e EOF aprovados. | [Runtime](evidencias-0.1.4/runtime.txt) |
| Falha real de permissão pelo Electron | Usuário genein sem escrita em data/import-review e sem acesso a um estágio: avisos visíveis, painel autenticado aberto, FASTQ artificial importado, shutdown e lock liberado. Permissões restauradas e artefatos preservados. | [Falha de permissão](evidencias-0.1.4/recovery-permission.txt), [imagem da preparação](evidencias-0.1.4/setup.png) |
| Backup Windows/WSL | TAR exportado e hash conferido; conteúdo de alvo externo de symlink inspecionado como arquivo regular. | [Backup](evidencias-0.1.4/backup.txt) |

O teste de timeout usa 100 ms para provocar e medir a interrupção sem esperar cinco segundos; o controle de produção é de cinco segundos. A injeção de permissão é em distribuição dedicada com usuário comum, além dos testes de erro simulados. O ensaio Electron continua usando entrada de teste e diálogos automatizados, sem instalá-lo via NSIS. Queda física, SIGKILL do backup, disco removido e todos os percursos científicos não foram aprovados nesta rodada.

## Rodada anterior: candidata 0.1.3

### Revisão da 0.1.2

15 testes Node e 26 Python aprovados, além de ShellCheck dos scripts desktop. Incluem stdin privado/EOF para ferramentas, watchdog com duas provas de ausência, compatibilidade HTTP com backend antigo, manifesto truncado, corrida de staging, fsync com falha, reconhecimento persistente de avisos, arquivamento de registros e backup real com alvo de symlink.

O pacote de teste Electron reproduziu uma falha real no carregamento file:// com os fuses restritos. A preparação passou a usar um protocolo próprio limitado a três arquivos. A repetição aprovou CSS/JS/preload, estado dos botões e exportação de diagnóstico pelo IPC real. Ainda não houve instalação NSIS. Captura de imagem indisponível no compositor desta estação foi registrada sem ser confundida com falha funcional.

A resposta por achado está em REVISAO_0_1_3.md. Os registros da rodada 0.1.2 abaixo continuam como evidência histórica, com seus próprios commits e limites.

| Ensaio 0.1.3 executado | Resultado | Evidência |
|---|---|---|
| Node e Python | 15 + 26 testes aprovados; ShellCheck aprovado. | [Node](evidencias-0.1.3/node.txt), [Python/Shell](evidencias-0.1.3/python-shell.txt) |
| Carregamento anterior file:// | Falha reproduzida ERR_FILE_NOT_FOUND no pacote com fuses restritos. Não é um aceite aprovado. | [Falha inicial](evidencias-0.1.3/electron-file-failure.txt) |
| Preparação corrigida no Electron | CSS, JS, preload, estado dos botões e exportação de diagnóstico por IPC aprovados. A primeira repetição sem painel não conseguiu capturar a imagem no compositor; isso foi registrado separadamente. | [Janela corrigida](evidencias-0.1.3/electron-ui.txt) |
| Electron + backend atual | Painel autenticado, FASTQ artificial importado pelos botões reais e encerramento aprovados; sem erros registrados no renderer. Captura de tela disponível nesta repetição. | [Percurso atual](evidencias-0.1.3/electron-current-backend.txt), [imagem](evidencias-0.1.3/setup.png) |
| Electron + backend 0.1.1 | Fonte antiga reproduzida com SHA fdd67649…, aviso artificial de interrupção exibido, painel e importação aprovados apesar da rota ack ausente; shutdown liberou lock. | [Compatibilidade legada](evidencias-0.1.3/electron-legacy.txt) |
| Ambiente e receita | Novo prefixo criado pela inclusão da receita na identidade; pip check, 167 identidades, abertura, reinício/remontagem e EOF com grace period aprovados. Prefixo anterior preservado. | [Runtime](evidencias-0.1.3/runtime.txt) |
| Backup Windows/WSL | Exportação e hashes aprovados; TAR inspecionado contém bytes de arquivo externo apontado por symlink, como arquivo regular. | [Backup](evidencias-0.1.3/backup.txt) |

Estes ensaios de runtime usaram o adaptador em `c6e226fd28915812caf6049100567bed45fad77b`; os ajustes posteriores até a candidata final são nos verificadores e na documentação. O recibo externo identifica o commit exato do instalador final. Os logs finais de construção/repetição e os checks desse commit ficam junto do recibo e no GitHub. A receita de CI agora inclui a janela empacotada com seus fuses e IPC real, sem WSL, além dos testes anteriores.

O pacote de teste usa uma entrada adicional que automatiza os diálogos; o código de main/preload/UI é o mesmo do produto. Esse executor não entra no instalador entregue, com ausência conferida em verify-package.cjs. Não houve instalação NSIS nem teste humano dos seletores nativos. Importações e dados usados foram inteiramente artificiais; não constituem equivalência científica.

## Rodada anterior: 0.1.2

Estado: candidata de engenharia, com correções após a revisão independente da 0.1.1 (`4954fb4`). Não representa aceite do produto completo ou equivalência científica.

## Executado e registrado

| Verificação | Resultado e alcance | Evidência |
|---|---|---|
| Node | 13 testes aprovados: políticas, descoberta WSL, identidade de dependências, estado, autenticação e empacotamento TAR. | [node.txt](evidencias-0.1.2/node.txt) |
| Python | 17 testes aprovados, incluindo sessão HTTP, recuperação de importação após SIGKILL, manifesto já concluído, reconhecimento de avisos, canal stdin e cancelamento de grupo com neto sem atingir grupo alheio. | [python-shell-docs.txt](evidencias-0.1.2/python-shell-docs.txt) |
| Shell e documentação | ShellCheck dos scripts desktop sem avisos; três testes de links de documentação aprovados. | [python-shell-docs.txt](evidencias-0.1.2/python-shell-docs.txt) |
| Distribuição WSL realmente nova | Ubuntu Base 24.04.5, imagem com checksum fixado e marcador inserido antes da importação real. Preparação completa, 167 identidades Conda conferidas, pip check aprovado, `/home/genein` pertencente a genein e backend autenticado com HOME correto. | [fresh-distro.txt](evidencias-0.1.2/fresh-distro.txt) |
| Reinício da distribuição | Após fechamento normal do backend, somente a distribuição de teste foi terminada e aberta novamente. Remontagem e health aprovados; encerramento por EOF de stdin retornou código zero. | [fresh-distro.txt](evidencias-0.1.2/fresh-distro.txt) |
| Importação artificial | 544.320.000 bytes FASTQ, compressão nível 6, integridade conferida e nenhum staging restante. Não é um ensaio de dezenas de GB ou dados científicos. | [volume.txt](evidencias-0.1.2/volume.txt) |
| Inventário Linux | Pacotes de sistema efetivamente instalados na distribuição nova. O inventário não equivale a um lock reproduzível de apt nem a uma SBOM completa. | [system-packages.tsv](evidencias-0.1.2/system-packages.tsv) |

O primeiro ensaio em uma outra distribuição nova encontrou falha fatal do Python ao encerrar com uma thread bloqueada no leitor bufferizado de stdin. Seu [log foi preservado](evidencias-0.1.2/primeiro-ensaio-falhou.txt); os rótulos PASS emitidos por aquela primeira versão do verificador não constituem aceite. O leitor passou a usar `os.read`, o verificador passou a exigir código de saída zero e todo o percurso foi repetido em outra distribuição nova. O log `fresh-distro.txt` é a repetição aprovada.

Os ensaios completos de distribuição nova foram feitos no código `57212c8965fa7476ccae48055f272f1ad457f8b0`. Os testes de grupo com neto e o detalhe do aviso de recuperação foram acrescentados depois; os logs unitários já incluem essas alterações. O recibo externo `CANDIDATO.json` identifica o commit exato do instalador entregue, seus bytes e SHA-256. Construções finais executam conferência de todos os arquivos de código distribuídos, fonte, recursos externos e fuses do Electron; a identidade científica permanece em `desktop/BASE.json`.

## Como repetir

- `npm --prefix desktop test`
- Em Linux: `python3 -W error::ResourceWarning -m unittest discover -s desktop/tests -p 'test_*.py' -v`
- Em Linux: `shellcheck --severity=warning desktop/linux/*.sh`
- Em Linux: `python3 -m pytest scripts/tests/test_repository_links.py -q`
- Em Linux: `python3 desktop/scripts/verify-volume.py` (dados artificiais; veja opções no script).
- Em Windows com WSL2: `npm --prefix desktop run prepare:source` e `node desktop/scripts/verify-fresh.cjs`. **Esse ensaio cria e preserva uma distribuição dedicada de teste e consome espaço/rede.** `--reuse` usa o perfil gravado em `desktop/generated/fresh-state.json`, confere reutilização das dependências e repete abertura/reinício/EOF.
- `npm --prefix desktop run dist` exige árvore Git limpa e gera recibo junto do instalador.

## Limites e aceites pendentes

Este computador já possuía WSL2. Uma distribuição nova não comprova habilitação do WSL num Windows limpo. Permanecem pendentes instalação NSIS e uso visual do aplicativo instalado, UAC/reinicialização do Windows/retomada, UAC negado e ambientes institucionais. Windows 11 x64 é a decisão técnica de suporte desta candidata; Windows 10 e ARM não foram validados.

Os testes automatizados de grupos e SIGKILL não comprovam todas as combinações de queda de Electron, backend, wsl.exe, suspensão física ou reinício da máquina. Também não foram aprovados disco cheio, OneDrive, unidade removível, proxy/VPN ou importação de dezenas de GB. O ensaio com 544 MB usa dados repetitivos e compressíveis.

Backup exportável existe, com bancos opcionais; restauração, rollback de schemas e remoção segura da distribuição não estão implementados como percursos completos. Catálogo/gestão unificada de bancos, assinatura, SBOM completa e rastreabilidade desktop em todas as saídas continuam necessários para o produto completo.

Não foram executadas análises biológicas nem aprovados todos os percursos de análise/lote/filogenia/bancos/exportação ou a equivalência científica. Fonte científica em `src/`, `scripts/`, `config/` e locks continua preservada em relação à base; adaptadores e testes novos ficam em `desktop/`.



---

# Gene-In Desktop — correções isoladas da fonte 0.1.7

Data: 07/11/2026, America/Sao_Paulo.

Foram preparadas correções de engenharia em uma cópia separada da candidata 0.1.6, commit de referência `7b18208288a4dff07e2fc92b838bfffc418e8cd2`. Este pacote contém um patch e os arquivos alterados. **Não contém instalador e não atualizou o aplicativo instalado.**

## Alterações

- GID-001: a preparação passa a instalar os pacotes reais `gcc` e `git` dentro da distribuição administrada pelo aplicativo. A presença do antigo marcador de preparação não impede a detecção de ferramentas ausentes. A checagem original do motor não foi removida.
- GID-002: uma checagem compartilhada de dependências passa a preceder a publicação do estado pronto, a abertura e a promoção de uma preparação. O painel incorpora essa checagem e recusa novos trabalhos de análise com dependências ausentes. A resposta identifica o escopo como dependências; entradas e banco continuam sujeitos à validação da execução.
- GID-003, parcial: erros HCS conhecidos apresentam orientação de reinício/reabertura e repetição da preparação. Não foi implementada nem alegada autorretomada após reinício, e a causa histórica não foi reproduzida.
- GID-018: o cabeçalho passa a identificar 0.1.7, em avaliação, de acordo com os metadados desktop. Os relatórios históricos não foram reescritos.
- A receita de ambiente passou de 1 para 2, com hashes reconhecidos e inclusão do novo validador. Uma construção futura usará uma identidade de dependências nova; o código preserva os prefixos e resultados anteriores.
- Sem mudanças em algoritmos, perfis, limiares, locks científicos ou dados de referência.

## Verificação executada

- 32 testes Node passaram, incluindo os testes Windows preexistentes de backup, estado persistente, sessão e logs, e 8 testes novos de prontidão/HCS/receita.
- 8 testes Python portáveis passaram: dependências ausentes, executáveis quebrados, timeout, ferramentas no prefixo correto, contrato do motor e composição do estado do painel. Os executores de ferramentas são simulados nesses testes; eles não provam uma instalação Linux real.
- Sintaxe de `wsl.cjs`, compilação Python de `server.py` e `preflight.py`, e `git diff --check` passaram.
- Integridade do handoff: CRC e 63 entradas do manifesto SHA-256 conferidos. SHA-256 do ZIP recebido: `18a28df81be3277ae1c975db9cd2fd85f675f5f3f434a4fee6033e9f62f2220d`.
- 535 arquivos de origem da cópia inicial coincidiram com os blobs do commit de referência. `SOURCE_COMMIT` e `DESKTOP_BUILD.json` vêm da geração do pacote instalado e foram mantidos como evidência local, fora do patch.
- A primeira execução dos testes encontrou restrições do diretório temporário do sandbox; a rodada final usou um diretório temporário dedicado no workspace. Não houve mudança de código para esconder essas falhas.

Os logs acompanham a entrega. A conferência final da aplicação do patch é registrada em `verification/patch-verification.json`.

## O que continua pendente

GID-001 e GID-002 têm correção na fonte e cobertura automatizada; **não estão encerrados operacionalmente**. É necessário construir um instalador rastreável e demonstrar uma análise válida completa pela UI e pela CLI, sem shim nem reparo externo, em ambiente de teste separado.

Não foram executados: instalação limpa, upgrade controlado, provisionamento WSL, reboot/logon, autorretomada, importações/análises reais pela UI, cancelamento de análises, restauração de backup, suspensão, tray ou equivalência científica completa. Não foram executados os demais testes Python dependentes de Linux/fcntl, nem Bash/ShellCheck. A instalação do usuário e a VM usada pelo Grok ficaram intocadas. Nenhum processo foi encerrado e nenhum comando WSL foi emitido.

GID-006/GID-009 precisam do futuro instalador, recibo e smoke instalado. O repositório já possui geração de recibo, manifesto de assets e smoke de produção; ler esses scripts não comprova que um novo artefato foi construído ou instalado.

GID-008 requer comparação com normalização pré-definida e execução sem shims. GID-004/005/007/010–017 continuam conforme o CSV de acompanhamento. Ausência de teste não foi tratada como defeito confirmado.

## Aplicação posterior em um checkout separado

1. Partir do commit `7b18208288a4dff07e2fc92b838bfffc418e8cd2` do repositório `AlexgrothViro/GENE-IN-Desktop-Windows`, em uma branch nova. A `main` consultada estava numa revisão anterior; não aplicar cegamente sobre ela.
2. Conferir `SHA256SUMS.txt`, executar `git apply --check genein-desktop-0.1.7.patch` e revisar o diff. Se a fonte tiver avançado, integrar as mudanças respeitando o trabalho concorrente; não sobrescrever arquivos a partir desta pasta.
3. Aplicar o patch, executar os testes Node e a suíte Python completa em Linux, conferir sintaxe Bash/ShellCheck e registrar o commit. O patch acrescenta as evidências e limites ao documento de resultados do projeto.
4. Construir pela rotina `npm run dist` de `desktop/`, que exige commit limpo e gera instalador, `CANDIDATO.json`, `ASSETS.json` e identidade da fonte. Não reutilizar recibos 0.1.6.
5. Testar em uma VM separada e descartável, preservando a VM do Grok e seus resultados. Só depois avaliar a atualização do app em uso.

Não há execução automática ao abrir este ZIP.

## Alinhamento de escopo e contrato de saídas — 2026-11-09

Ramo a partir do commit local `0694ec644aa41e54a1afe0c070880839d3b39984`. Não houve mudança de limiar, perfil, padrão científico, classificação nem lista de candidatos.

`desktop/BASE.json` `desktopVersion` passou de `0.1.6` para `0.1.7`, igual a `desktop/package.json`. O empacotador lê a versão do produto em `package.json` e o commit científico em `BASE.json` `commit`. A identidade de dependências usa `base.commit` e `environment-recipe.json` `version`, que permanecem `d3aab5742683a80a74c31f4f3d7786b400ec945b` e `2`. A data `2026-11-05` permanece a data do pin científico, não a data do rótulo do produto. Nenhum script listado na receita foi alterado; o hash da receita não foi reescrito.

Nesta VM, com fastp 0.23.4, SPAdes 3.15.5, BLAST+ 2.12.0+, Bowtie2 2.5.2 e dos2unix 7.5.1 do apt — não o prefixo travado do projeto — `scripts/tests/test_pipeline_e2e_canonical.sh` terminou com saída 0 antes e depois da mudança. FASTA de contigs, TSV de BLAST, FASTA/TSV de candidatos e os campos de identidade dos candidatos ficaram com o mesmo SHA-256. Diferenças em `sample_evidence.json` são de proveniência, domínio e métricas não medidas (`null` no lugar de 0 com estado não medido). O caso F gravou `failure_type=INPUT_INVALID` e `failed_command` com `subject-labels`.

`desktop/scripts/verify-pipeline.py` chegou a executar o teste canônico e falhou depois em `python -m genein run` com `GENEIN_ENV_DIR=/usr`, porque o interpretador desta VM é `/usr/bin/python3` e o verificador de ambiente exige `bin/python` nesse prefixo. Não foi criado atalho. Isso não é resultado científico.

A suíte `scripts/tests/evidence` (214 testes) passou depois do ajuste de RPM não medido para `NA`. `scripts/tests/test_search_profile_contract.py` ainda falha em `config.env.example` ausente; esse arquivo já não existia em `0694ec6`.

## Revisão da retomada e identidade da fonte — 09/11/2026

Revisão feita na VM `GENEIN-TEST`, em worktree próprio a partir de `7f482ec152e32ce36191caf39c3c1d39465cb6a0`, preservando a árvore e os commits locais da outra conversa. O fetch dessa revisão já havia terminado com sucesso; não era necessário repetir o download. Node, npm local e caches do empacotador também já estavam disponíveis no prefixo de trabalho da VM.

O empacotamento original foi executado e reproduziu uma divergência: `build.json.desktop_commit` identificava `7f482ec152e32ce36191caf39c3c1d39465cb6a0`, mas `SOURCE_COMMIT` dentro de `source.tar` identificava a base upstream `d3aab5742683a80a74c31f4f3d7786b400ec945b`. Portanto, um laudo poderia atribuir a fonte instalada ao commit histórico errado.

Foi reaplicada à branch do GitHub a correção de metadados já existente na branch local: `SOURCE_COMMIT` recebe o commit exato arquivado, e `DESKTOP_BUILD.json` mantém a base científica separada em `upstream_commit`. A validação recusa a substituição do snapshot pela base. Isso não altera algoritmos, limiares, dependências ou identidade do ambiente.

Verificação: a linha de base passou 32/32 testes Node; após a correção, passaram 34/34, sem falhas, cancelamentos ou skips. `git diff --check` passou. A geração final deve partir deste commit limpo, verificando o marcador dentro do tar, o recibo e o SHA-256 do arquivo gerado. Essa revisão não comprova instalação, primeira execução, análise científica nem os nove critérios de prontidão. O aplicativo instalado deve continuar sendo tratado conforme sua versão e suas evidências próprias.

## Resgate SRA — FASTA temporário inválido — 10/11/2026

Branch `fix/rescue-reads-fasta-srr`, a partir de `fix/windows-ready-20261109` em `1badf627edca488cb04298fb5d45d9cd4f263625`. Os commits locais da VM `d031063`, `71d3816` e `8c8a04c` não estavam neste checkout.

Causa reproduzida, sem a SRR35877151 real: o awk do resgate tratava `.1` e `.2` no fim do primeiro token como etiqueta de mate. No defline padrão do fasterq-dump/fastq-dump (`@SRR35877151.1 1 length=151` e `@SRR35877151.1 2 length=151`) esse sufixo é o ordinal do spot, igual nos dois arquivos. Os spots 1 e 2 repetem o qseqid. `validate_fasta` rejeita o temporário e o shell encerrava com `[FATAL] [RESCUE_READS] — FASTA temporario de resgate invalido.` Cabeçalhos `/1` `/2`, Casava e `@SRR.spot.read` já passavam, o que cobre sintéticos e PhiX com esses formatos. CRLF, gzip, só N, IUPAC e arquivo sem leituras não produzem essa falha. FASTA vazio continua sucesso: o braço avisa e não aborta. `read_rescue_executed` segue o contrato e permanece `false` quando o FASTA não tem conteúdo.

Não houve mudança de word size, e-value, limiar, perfil ou de quais leituras entram no resgate. `desktop/environment-recipe.json` não foi alterado: os scripts listados na receita não mudaram e a versão permanece 2.

Verificação neste ambiente: `python3 -m pytest` nos módulos de resgate, validação de entrada, estágio, inventário curto, contrato de saída, filtro de hospedeiro e integridade de BLAST — 99 aprovados, 9 pulados por ausência de Bowtie2, samtools, fastp ou BLAST+ reais. `bash -n scripts/pipeline/sample_steps.sh` aprovado. ShellCheck não está instalado. Não houve execução da SRR35877151, nem BLAST de resgate, nem instalador.

## 13/11/2026 — Importação e verificações adicionais no Windows

No candidato 0.1.7 do commit 9cd35e2, a etapa Amostra exibe Adicionar amostra junto ao seletor. Na GENEIN-TEST, o botão levou ao formulário de importação. A análise de regressão usou VM_RANDOM_NEG, já importada.

Na etapa Configuração, foram usados os quatro seletores nativos com arquivos sintéticos no disco do Windows. O manifesto BLAST e o componente reverso Bowtie2 preencheram seus prefixos. O verificador recusou a tabela inicial que tinha apenas o alvo e aceitou o banco e a tabela com competidor, junto com o par FASTA/índice Bowtie2. Na execução f38ed2dd8f934d0d9b5f1f2af23e2af3, Busca competitiva, Remapeamento das reads, Cálculo de cobertura e Exportação do relatório chegaram a done. O recibo final registrou done_with_warning e 25 artefatos.

Os 69 testes JavaScript de dashboard e Desktop passaram. O empacotamento verificou fonte, manifesto e integridade do executável. A execução com amostra negativa é um teste de integração e não mede desempenho biológico. Os controles e limiares do motor permaneceram os mesmos.
