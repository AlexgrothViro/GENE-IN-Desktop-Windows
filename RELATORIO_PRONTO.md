# Gene-In Desktop — relatório de prontidão

## Candidato testado

- Desktop 0.1.7, motor 2.0.2.
- Commit empacotado `09ae5825ac10cd0f74e342cd7ec5627fc6d33f38` na branch `fix/windows-ready-20261109`.
- Instalador `candidato-final/Gene-In-Desktop-0.1.7-Windows-x64.exe`.
- SHA-256 `a6d54594ff19746bd2f59b7ab085459035fb20e6b3c588f4d334e9e1ef9637ed`.
- SHA-256 da fonte empacotada `35d65ee44d0e4c0941e9cf29a9156c32060e325d1f4ade3a555dfdfdd246b79f`.
- Recibo em `candidato-final/CANDIDATO.json`. Verificação do empacotamento em `evidence/build-approved-final.log`. Instalador, recibo, manifesto e bundle Git constam de `candidato-final/SHA256SUMS.txt`.

Os caminhos de evidência são relativos à pasta `outputs` da GENEIN-TEST. O [relatório pré-publicação anterior](AVALIACAO_PRE_PUBLICACAO.md) contém o roteiro de instalação em Windows limpo. Para esse roteiro, use o instalador e o recibo identificados acima.

## Critérios e evidências do candidato

| # | Critério | Estado | Evidência |
|---|---|---|---|
| 1 | EXE verificável, instalação, abertura, desinstalação e reinstalação | PASSOU na GENEIN-TEST | Instalação sobre a versão anterior, desinstalação e reinstalação com código 0. O painel abriu novamente. Os hashes de uma entrada, do banco e dos recibos da SRR e do lote permaneceram iguais. `evidence/windows-installed-approved-final.json`, `evidence/final-09ae582/windows-uninstall-reinstall.json`. |
| 2 | Preparação inicial | PASSOU com WSL2 ativo. PENDENTE em Windows inicialmente sem WSL | O painel exibiu Dependências verificadas. A VM disponível já tem WSL e dados. `evidence/windows-clean-environment.txt`. |
| 3 | Positiva, negativa e entrada inválida pela interface | PASSOU | A positiva recuperou `NC_001422.1`, a negativa teve zero candidatos e o ZIP foi recusado como FASTQ truncado no registro 1. `evidence/final-09ae582/positive/`, `negative/` e `invalid-native.txt` no mesmo diretório. |
| 4 | Braço curto e distinção entre zero e não avaliado | PASSOU | Perfil A+C, contigs de 20, 50, 100 e 300 pb, modo fragmento e BLAST curto executados. Execução negativa sem braço solicitado permanece `not_run`. `evidence/final-profile-c/` e `evidence/final-09ae582/negative/evidence_report.md`. |
| 5 | Evidência graduada, empate, controles e registro externo | PASSOU no escopo dos testes | Alias de leitura, métricas de suporte, cobertura e empate, sinal recolhido, comparação com negativo da mesma referência, limite interpretativo e motivo do NA. Sem registro do usuário, não há grau externo. `evidence/approved-report-comparison/`, `evidence/final-09ae582/targeted.log`, `evidence/final-09ae582/batch/native-ui.txt`. |
| 6 | Versão, commit, banco e origens no laudo | PASSOU | Os relatórios da positiva e do perfil C registram a compilação, o hash do banco e origens. `evidence/final-09ae582/positive/evidence_report.md`, `evidence/final-profile-c/evidence_report.md`. |
| 7 | Lote | PASSOU pela interface em 2 bibliotecas e pela CLI em 12 | Lote `db8b9e31fa13464b8374c8b496107801` concluiu com positiva e negativa e laudo disponível. O lote `audit-width-12-09ae582` concluiu 12 bibliotecas de 600 pares cada, em 221 segundos, no commit do EXE. `evidence/final-09ae582/batch/` e `batch-12/`. |
| 8 | Cancelamento sem promover resultados parciais | PASSOU | A interface confirmou cancelamento da amostra de 300.000 pares durante QC e manteve o estado `cancelled`. O lote iniciado depois concluiu. `evidence/final-09ae582/cancel/run_state.json`, `batch/SUCCESS.json` no mesmo diretório. |
| 9 | `make test` e `make test-operational` | PASSOU | Ambas as suítes retornaram 0 no checkout exato. Os 19 testes dirigidos também passaram, incluindo os 14 testes do conversor de resgate. `evidence/final-09ae582/`. |

O botão **Voltar aos resultados** também passou na interface do mesmo EXE. Após abrir o explorador da positiva, o clique retornou ao mesmo ID de execução. `evidence/final-09ae582/navigation-native.txt`.

## Resgate da SRR35877151

O cherry-pick `f86b779` aplicou o PR #2 (`ca0e89e`) preservando os commits locais. O resgate chegou ao BLAST com 118.158 queries em cada repetição CLI com os FASTQs ENA integrais, os mesmos parâmetros do reteste anterior e os montadores SPAdes e Velvet. Os spots foram separados em `SRR35877151.1/1`, `SRR35877151.1/2`, `SRR35877151.2/1` e `SRR35877151.2/2`.

O critério do FASTA passou nos dois montadores. A conclusão da CLI com o painel maior segue em verificação. Os logs e a prova dos IDs estão em `evidence/final-09ae582/srr/`.

A repetição pela interface no commit do instalador, `2869dafb783c4c9891f710f6355b47c7`, usou Velvet e o banco local com PhiX e a referência sintética, distinto do painel maior dos ensaios CLI. Validou 59.912 pares e encaminhou 118.160 leituras ao BLAST de resgate. O FASTA apresentou os quatro IDs corretos. A execução terminou com `done_with_warning` e laudo íntegro, com remapeamento, cobertura e controles indisponíveis nessa execução. O log registrou zero leituras aprovadas pelo filtro conservador de resgate e o laudo registrou que a busca suplementar curta executou e recuperou hits. O resultado computacional contém oito candidatos por similaridade. O perfil C explícito foi verificado separadamente no mesmo commit. Evidência em `evidence/final-09ae582/srr/`.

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

## Pendências

O Windows limpo sem WSL continua pendente por falta de uma VM descartável com virtualização disponível. Os testes de instalação realizados nesta VM comprovam o caminho com WSL já habilitado. A avaliação científica tem escopo de engenharia e ensaios controlados. O código foi enviado à branch própria. A publicação e o merge continuam pendentes.
