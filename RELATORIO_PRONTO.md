# Gene-In Desktop — relatório de prontidão

## Candidato testado

- Desktop 0.1.7, motor 2.0.2.
- Commit empacotado `09ae5825ac10cd0f74e342cd7ec5627fc6d33f38` na branch `fix/windows-ready-20261109`.
- Instalador `candidato-final/Gene-In-Desktop-0.1.7-Windows-x64.exe`.
- SHA-256 `a6d54594ff19746bd2f59b7ab085459035fb20e6b3c588f4d334e9e1ef9637ed`.
- SHA-256 da fonte empacotada `35d65ee44d0e4c0941e9cf29a9156c32060e325d1f4ade3a555dfdfdd246b79f`.
- Recibo em `candidato-final/CANDIDATO.json`. Verificação do empacotamento em `evidence/build-approved-final.log`. Instalador, recibo, manifesto e bundle Git constam de `candidato-final/SHA256SUMS.txt`.

**Atualização da retomada (11/11):** esse EXE foi produzido do commit `09ae582`; a branch local avançou até `3040ca3` com os commits C3/C4 abaixo e ainda não há instalador/reteste do HEAD. As aprovações de instalação e interface abaixo são evidência histórica do candidato `09ae582`, não validação do código C3/C4.

Os caminhos de evidência são relativos à pasta `outputs` da GENEIN-TEST. O [relatório pré-publicação anterior](AVALIACAO_PRE_PUBLICACAO.md) contém o roteiro de instalação em Windows limpo. Para esse roteiro, use o instalador e o recibo identificados acima.

## Critérios e evidências do candidato

| # | Critério | Estado | Evidência |
|---|---|---|---|
| 1 | EXE verificável, instalação, abertura, desinstalação e reinstalação | PASSOU na GENEIN-TEST | Instalação sobre a versão anterior, desinstalação e reinstalação com código 0. O painel abriu novamente. Os hashes de uma entrada, do banco e dos recibos da SRR e do lote permaneceram iguais. `evidence/windows-installed-approved-final.json`, `evidence/final-09ae582/windows-uninstall-reinstall.json`. |
| 2 | Preparação inicial | PASSOU na VM com WSL2. Ramo sem WSL validado por simulação; PENDENTE em Windows limpo | O painel exibiu Dependências verificadas. Com `wsl.exe` simulado como ausente, o app retorna `wsl-unavailable`, exibe Preparar o Windows e encaminha para a instalação oficial elevada com orientação de reinício. Simulação de código/UI, não teste em VM limpa. `evidence/windows-clean-environment.txt`, `evidence/final-09ae582/windows-clean-environment-simulated.txt`. |
| 3 | Positiva, negativa e entrada inválida pela interface | PASSOU | A positiva recuperou `NC_001422.1`, a negativa teve zero candidatos e o ZIP foi recusado como FASTQ truncado no registro 1. `evidence/final-09ae582/positive/`, `negative/` e `invalid-native.txt` no mesmo diretório. |
| 4 | Braço curto e distinção entre zero e não avaliado | PASSOU para execução real do braço curto; FALHOU na meta C3 de disco; C4 completo PENDENTE | No commit C3, Velvet gerou 3.060 fragmentos de 20–100 pb, executou o BLAST curto (32.274 hits brutos, 388 filtrados) e produziu 118.160 IDs de resgate únicos sem `FASTA temporario de resgate invalido`. C3 foi interrompido em `locus_building` com pico de 10.104.429.965 bytes, sem laudo Evidence V2. C4 passou equivalência de loci em 18/18 SHA-256 B0, mas a medição da SRR foi cancelada pelo piso de disco e não chegou ao output completo. Evidências: `evidence/streaming-c3/srr-c3-summary.json`, `evidence/streaming-c3/srr-c3-pipeline.log`, `evidence/streaming-c4/loci_ab.json`, `evidence/streaming-c4/srr-loci-c4-summary.json`; validações em `docs/desenvolvimento/desktop/VALIDACAO_RESCUE_STREAMING_C3.md` e `VALIDACAO_RESCUE_STREAMING_C4.md`. |
| 5 | Evidência graduada, empate, controles e registro externo | PASSOU no escopo dos testes | Níveis `SINAL_POR_SIMILARIDADE`, `ATRIBUIDO_A_REFERENCIA`, `SUPORTADO_POR_READS` e `CONFIRMACAO_EXTERNA_REGISTRADA`; leitura retrocompatível do alias `CONFIRMADO_EXTERNAMENTE`; métricas, empate, comparação com negativo da mesma referência, limite interpretativo e motivo do NA. Sem ensaio registrado pelo usuário, não há confirmação externa. `evidence/approved-report-comparison/`, `evidence/final-09ae582/targeted.log`, `evidence/final-09ae582/batch/native-ui.txt`. |
| 6 | Versão, commit, banco e origens no laudo | PASSOU | Os relatórios da positiva e do perfil C registram a compilação, o hash do banco e origens. `evidence/final-09ae582/positive/evidence_report.md`, `evidence/final-profile-c/evidence_report.md`. |
| 7 | Lote | PASSOU pela interface em 2 bibliotecas e pela CLI em 12 | Lote `db8b9e31fa13464b8374c8b496107801` concluiu com positiva e negativa e laudo disponível. O lote `audit-width-12-09ae582` concluiu 12 bibliotecas de 600 pares cada, em 221 segundos, no commit do EXE. `evidence/final-09ae582/batch/` e `batch-12/`. |
| 8 | Cancelamento sem promover resultados parciais | PASSOU | A interface confirmou cancelamento da amostra de 300.000 pares durante QC e manteve o estado `cancelled`. O lote iniciado depois concluiu. `evidence/final-09ae582/cancel/run_state.json`, `batch/SUCCESS.json` no mesmo diretório. |
| 9 | `make test` e `make test-operational` | PASSOU | Ambas as suítes retornaram 0 no checkout exato. Os 19 testes dirigidos também passaram, incluindo os 14 testes do conversor de resgate. `evidence/final-09ae582/`. |

O botão **Voltar aos resultados** também passou na interface do mesmo EXE. Após abrir o explorador da positiva, o clique retornou ao mesmo ID de execução. `evidence/final-09ae582/navigation-native.txt`.

## Resgate da SRR35877151

O PR #2 (`ca0e89e`) foi aplicado sobre `8c8a04c` no commit `f86b779`, preservando `d031063`, `71d3816` e `8c8a04c`. `python3 -m pytest -q scripts/tests/test_rescue_fastq_to_fasta.py` passou (14 testes).

Na interface do instalador final, o ensaio `2869dafb783c4c9891f710f6355b47c7` (ID de execução, não commit) terminou em `done_with_warning` com Velvet e o banco local; o relatório registrou oito candidatos apenas por similaridade e a busca suplementar curta executou. O FASTA continha 118.160 consultas, sem IDs duplicados, com os quatro cabeçalhos esperados. Esse teste de interface usa painel local e não substitui o reteste CLI com o painel maior. Evidências em `evidence/final-09ae582/srr/`.

No reteste CLI do commit congelado `09ae5825ac10cd0f74e342cd7ec5627fc6d33f38`, o Velvet validou 59.912 pares e o resgate encaminhou 118.158 leituras. O FASTA tem 118.158 IDs únicos, SHA-256 `a1976383e3dce669ae7db4dbab8c19d8ad38c3e87203be1018eb36c2565b54ef`, inclui `SRR35877151.1/1`, `.1/2`, `.2/1` e `.2/2`, e o log não contém `FASTA temporario de resgate invalido`. BLAST e agregação de HSPs terminaram. A construção de loci não concluiu; na inspeção posterior, o `run_state.json` ainda dizia `running`, mas nenhum processo da análise estava ativo. O helper de estado do checkout congelado reconciliou a execução para `failed`, `PROCESS_TERMINATED`, estágio `locus_building`. Isso registra uma interrupção; não é um resultado negativo. O snapshot prévio permanece preservado. Evidências: `evidence/final-09ae582/srr/cli-final-09ae582-velvet-rescue-proof.json`, `cli-final-09ae582-velvet-checks.txt`, `cli-final-09ae582-velvet-pipeline.log`, `cli-final-09ae582-velvet-run-state.json`, `cli-final-09ae582-velvet-run-state-reconciled.json` e `cli-final-09ae582-velvet-interruption-reconciled.txt`.

O registro da parada às 20:34 documenta a primeira tentativa, reconciliada como `failed / PROCESS_TERMINATED` após o processo desaparecer. Os seus intermediários foram removidos em 10/11, com resumo e logs preservados em `evidence/cleanup-2026-11-10.txt`. Em 11/11 houve nova tentativa no mesmo commit congelado, registrada em `cli-final-09ae582-velvet-run2-*`: QC, montagem Velvet, busca de fragmentos curtos, BLAST e agregação de HSPs terminaram; Evidence V2 foi cancelado em `locus_building`, com exit 130. O estado final é `cancelled`, sem laudo Evidence V2 nem marcador de sucesso; isso não é resultado negativo. Depois de copiar o resumo, relatório legado, log, recibo e estado, removi o staging incompleto (27.598.158.541 bytes) e duas tabelas brutas (7.043.332.512 bytes), totalizando 34.641.491.053 bytes lógicos. O C: tinha 2.374.893.568 bytes livres antes e 27.802.251.264 depois do `fstrim` (5,2 GiB reportados como descartados). A etapa parcial ocupou 27,6 GB; o espaço atual não dá margem comprovada para concluir as etapas restantes, que continuam pendentes. Evidências: `evidence/cleanup-2026-11-11.txt` e `evidence/final-09ae582/srr/cli-final-09ae582-velvet-run2-*`.

No commit congelado `09ae582`, o estágio SPAdes e o conversor de resgate reais foram executados com os FASTQs limpos do reteste e os mesmos parâmetros (`-m 3 --phred-offset 33`, 1 thread). A montagem terminou; o FASTA teve 118.158 IDs únicos, os quatro spots esperados e o mesmo SHA-256 do resultado Velvet. O log não contém o erro de FASTA temporário. Um verificador auxiliar inicial comparou a linha inteira do cabeçalho e marcou os IDs como ausentes por causa do texto de descrição; o verificador `check-srr-fasta-proof.py` compara o primeiro token usado como qseqid e confirmou os quatro IDs. Nenhum FASTA foi alterado. Evidências: `evidence/final-09ae582/srr/cli-final-09ae582-spades-rescue-proof.json`, `cli-final-09ae582-spades-rescue-validation.txt`, `cli-final-09ae582-spades-rescue-check.log` e `cli-final-09ae582-spades-assembly.stdout.log`.

Esse foi um teste direcionado de montagem e resgate, não uma execução CLI completa com SPAdes: BLAST e as etapas de evidência não foram iniciados. As provas SPAdes/Velvet arquivadas em `spades-fasta-proof.json` e `velvet-fasta-proof.json` continuam pertencendo à rodada anterior `f86b779`; não contam como conclusão do painel ampliado no commit final.

### Repetição Velvet no commit congelado após a limpeza

Em `2026-11-11T02:48:48Z` iniciou a execução `retest-srr-velvet-09ae582` no commit de código `09ae5825ac10cd0f74e342cd7ec5627fc6d33f38`, com os mesmos FASTQs e parâmetros: Velvet, perfil default, 1 thread, `-m 3 --phred-offset 33`, perfis A,B e Evidence V2. A montagem concluiu (contig máximo de 2.957 pb); o resgate produziu 118.158 IDs únicos, incluindo `SRR35877151.1/1`, `.1/2`, `.2/1` e `.2/2`, sem a mensagem `FASTA temporario de resgate invalido`. O BLAST inicial e a agregação de HSPs terminaram. O roteador por comprimento enviou 22.974 reads de 31–100 pb para as rotas convencional e curta; a provenance registra `blastn-short`, word_size 7 e e-value 1000. A V2 também executou BLAST curto para 21.081 consultas de contigs de 31–100 pb.

O processo foi cancelado de forma controlada às `2026-11-11T03:28:58Z`, durante `locus_building`, após o C: físico chegar a aproximadamente 2,6 GB livres. Essa etapa estimava precisar de 15,76 GiB adicionais; não deixei o disco chegar a zero. O estado final registra `cancelled / CANCELLED`, sem processo da análise restante. A evidência temporária marca `sample_evidence.execution_status=failed`, mas não foi promovida e contém zero candidatos; o estado de execução registra cancelamento e não existe laudo final. As tabelas grandes e o staging incompleto foram preservados em `/home/genein/srr-cli-final-09ae582/full-retest-20261110-velvet-run1/velvet/`. Arquivos pequenos de estado, log e validação estão em `evidence/final-09ae582/srr/cli-final-09ae582-velvet-run2-*`.

Evidências: `cli-final-09ae582-velvet-run2-state.json`, `cli-final-09ae582-velvet-run2-sample-evidence.json`, `cli-final-09ae582-velvet-run2-rescue-proof.json`, `cli-final-09ae582-velvet-run2-fragment-routing.json`, `cli-final-09ae582-velvet-run2-pipeline.log` e `cli-final-09ae582-velvet-run2-resource-stop.txt`. O run id é `retest-srr-velvet-09ae582`; os arquivos de BLAST com vários GiB foram mantidos no WSL e não copiados para a pasta de evidências.
## Mudanças e limites científicos

- `8c8a04c` restringiu o RPM do controle ao alvo declarado. Sobre as mesmas 8.000 reads pós-QC, PhiX conservou 99.875 RPM. Lambda passou a zero medido e T7 a NA. Os dois alvos trocados passaram a `NOT_QUALIFIED`.
- `09ae582` ajustou apresentação e semântica do laudo. As mesmas amostras mantiveram os graus computacionais. No controle positivo sintético, 821 sinais ficaram recolhidos e seis loci conservaram suporte. A negativa sem alvo teve 448 sinais nível 1 e nenhum locus suportado. O nível `CONFIRMACAO_EXTERNA_REGISTRADA` representa um ensaio informado pelo usuário.
- Em 18 bibliotecas sintéticas, as três negativas de diluição zero tiveram 444–454 sinais nível 1 e nenhum suporte. Cada uma das três réplicas em 24, 96 e 384 pares-alvo apresentou algum locus suportado para PhiX. A mistura registrou suporte de remapeamento para PhiX e Lambda, com os candidatos no nível de similaridade por falta de atribuição suficiente no painel. O decoy isolado não apresentou suporte nos alvos. Consulte `evidence/validation-complementary/synthetic-summary.json`. Essas condições controladas não estabelecem sensibilidade, especificidade clínica ou limite de detecção.
- No lote de escala, as cinco bibliotecas com PhiX recuperaram candidatos. Das sete sem alvo, quatro geraram sinais nível 1 e três não geraram candidatos. A escala mede conclusão e preservação dos resultados. A rodada de 100.000 pares por biblioteca foi cancelada após uma biblioteca concluída por causa do tempo de QC, com cancelamento preservado em `evidence/validation-complementary/large-cancellation/`.
- As comparações antes/depois e o motivo de cada mudança estão em `docs/desenvolvimento/desktop/MUDANCAS_CIENTIFICAS.md` no repositório e em `MUDANCAS_CIENTIFICAS.md` nesta entrega.

## Commits relevantes

| Commit | Alteração |
|---|---|
| `d031063` | Preserva referências e gerações anteriores do índice BLAST. |
| `71d3816` | Botão de retorno preserva o resultado selecionado. |
| `8c8a04c` | Suporte de controles por alvo. |
| `f86b779` | Identidade dos mates SRA no resgate. |
| `09ae582` | Laudo revisado conforme o parecer do orientador. |
| `c89ccd7` | Congela evidências e relatório do instalador final na branch própria. |
| `ad3d46b` | Registra a interrupção do reteste CLI ampliado por limite de armazenamento. |
| `529276c` | Registra o resultado da recuperação parcial de espaço via TRIM. |
| `c46d11d` | Registra a execução direcionada de montagem e resgate com SPAdes. |
| `dd249f9` | Registra a simulação do fluxo de preparação sem WSL instalado. |
| `4b5ca1d` | Registra a limpeza de intermediários e o espaço recuperado. |
| `9979fcd` | Registra a conciliação do estado e atualiza a lista de commits da branch. |
| `cc30181` | Comprime os fluxos TSV grandes do Evidence V2 sem mudar o conteúdo. |
| `ff9e5ef` | Registra a interrupção da SRR C3 em `locus_building` (10,10 GB de pico). |
| `6ce3069` | Comprime os runs temporários do sorter de loci; equivalência exata em 18/18 controles. |
| `3040ca3` | Registra que a repetição C4 foi interrompida pelo limite físico do C:. |

## Pendências

- **Windows inicialmente sem WSL:** pendente. A GENEIN-TEST já tem WSL2 e não oferece virtualização aninhada nem VM descartável; a instalação comprovada não representa uma instalação limpa sem WSL.
- **Reteste CLI ampliado da SRR35877151:** pendente. A segunda tentativa Velvet, no commit congelado, completou BLAST e agregação de HSPs, mas foi cancelada durante `locus_building` (exit 130), sem laudo Evidence V2. O resumo, relatório legado, log, recibo e estado foram preservados; os intermediários cancelados foram removidos (`evidence/cleanup-2026-11-11.txt`). SPAdes ainda só passou pelo estágio direcionado de montagem e resgate. O C: tem 27.802.251.264 bytes livres, mas a etapa incompleta havia ocupado 27,6 GB e a conclusão ainda requer margem adicional.
- **Reauditoria do armazenamento (11/11/2026):** C: tem 2.601.005.056 bytes livres; o disco virtual tem 100 GiB e a partição de recuperação ocupa o fim do disco, restando só cerca de 1 MiB não alocado. D: é mídia CDFS sem espaço; G: é recuperação. O WSL mostra 913 GiB virtuais livres, mas `/mnt/c` confirma que o limite real é C:. Os caches e temporários medidos somam menos de 0,85 GiB e não foram removidos; isso não cobre a estimativa de 15,76 GiB para loci. A análise DISM da loja de componentes exigiu elevação (erro 740), então nenhuma limpeza do Windows foi feita. Os resultados e distribuições foram preservados. Para retomar, é necessário ampliar o disco ou anexar volume gravável; reservar pelo menos 30 GiB livres é prudente para as etapas restantes. Evidência: `evidence/storage-capacity-2026-11-11.txt`.
- **Medição C3/C4 após essa auditoria:** C3 (`cc30181`) encerrou pelo monitor em `locus_building`, exit `-15`, pico do run root de 10.104.429.965 bytes (~9,41 GiB) e mínimo de 3.068.108.800 bytes livres no C:. C4 (`6ce3069`) reproduziu exatamente os 18 loci B0, mas seu teste da tabela completa da SRR foi interrompido após 60 s quando o C: chegou a 2.102.779.904 bytes livres; a saída loci completa não foi criada. Após a limpeza de seus temporários próprios, o C: ficou com 3,18 GiB livres. O WSL reporta 941 GiB livres no filesystem interno; `fstrim` e o modo esparso da distro não recuperaram espaço material no C:. Nenhum resultado prévio foi apagado. Evidências: `evidence/streaming-c3/`, `evidence/streaming-c4/`, `docs/desenvolvimento/desktop/VALIDACAO_RESCUE_STREAMING_C3.md` e `VALIDACAO_RESCUE_STREAMING_C4.md`.
- **Publicação e merge:** não realizados. A branch própria `fix/windows-ready-20261109` é o único destino de push.

O instalador e os critérios já passados continuam válidos para o commit identificado acima. O trabalho só pode ser encerrado como completo depois de testar em Windows limpo sem WSL e concluir SPAdes e Velvet no painel ampliado, com laudo final e estado de execução registrados.
