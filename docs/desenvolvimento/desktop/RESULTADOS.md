# Verificações das candidatas desktop

A rodada mais recente vem primeiro. As rodadas da 0.1.7 (14 e 15/11/2026) estão no fim do arquivo.

## 10/12/2026 — F-6: amostra limpa no lote bloqueava o `DETECTED` das outras

- Encontrado no ensaio de lote da Fase A do protocolo de validação (`validacao_fase_A/ensaio_lote_f3.py`, WSL2 com o ambiente travado do Motor).
- **Valor anterior:** a comparação com o controle negativo de cada amostra exigia medida de suporte de todas as linhas do grupo (lote, alvo); uma amostra analítica limpa (`NA`) deixava todas `NOT_EVALUATED`, no máximo `REVIEW`.
- **Valor novo:** a comparação usa a própria amostra e os controles negativos; doadora de index hopping que compartilha sequência do alvo e não tem medida continua retendo a comparação.
- **Motivo:** a regra documentada (`DETECTED` exige controle negativo validado no lote) não depende das outras amostras; na prática quase todo lote real tem amostra limpa, e o `DETECTED` ficava inalcançável. Correção conservadora: não cria `DETECTED` sem controle negativo medido.
- **Efeito medido:** `LOTE_F3_MISTO` — `AMOSTRA_POS` de `REVIEW`/`NOT_EVALUATED` para `DETECTED`/`CONTROL_NOT_DETECTED` (198.666,67 RPM, negativo 0); `AMOSTRA_NEG` continua `NOT_EVALUATED`; `LOTE_F3_SO_POS` igual. Testes: `test_batch_control_support.py` (3 casos novos; o principal falhava antes). Mesmo arquivo, byte a byte, no Motor.

## 10/12/2026 — correções do parecer do painel crítico (madrugada)

Branch `madrugada/desktop-0.2.0-20261210`, sobre `b4baf1c`, sem push. Cada correção começou por um teste que falhou na revisão anterior; o detalhe de cada falha está no log da madrugada. Não é mudança científica: nenhum limiar de E-value/score, critério de veredito, `scientific_review`, corte de comprimento ou parâmetro de minimap2/MEGAHIT mudou. A validação de qualidade do FASTQ (#24) e a recusa de `resumo.json` incoerente (#5) recusam entradas inválidas; não mudam o que é aceito como evidência.

| Achado | Antes | Agora | Teste que falhou antes |
|---|---|---|---|
| #1 bloqueador | `collect_candidate_queries.py` aceitava só 1.0.1, 1.0.0 e 3.0.0b1: toda análise `--evidence-v2` com o Builder 1.1.0 embutido parava depois do BLAST (`ValueError`, exit 1, reproduzido com saída real do Builder 1.1.0) | Uma lista só, `MODERN_VERSIONS` do adaptador (1.1.1, 1.1.0, 1.0.2, 1.0.1, 1.0.0, 3.0.0b1), importada pelo coletor e pelo estado do Builder; versão desconhecida recusada com mensagem que nomeia a encontrada e as aceitas | `test_builder_version_contract.py` |
| #5 | Adaptador publicava com `resumo.json` ausente ou corrompido; o coletor exigia `fragmentos_restritos.fasta` mesmo com a ingestão desligada | `check_resumo`: ausente, corrompido, versão, status ou totais (contigs, fragmentos, restritos) em desacordo → falha registrada, nada publicado (também em `convert`); restritos só exigidos com `GENEIN_BUILDER_INCLUDE_RESTRICTED=1` | `test_builder_adapter_resumo.py` |
| #6 | `genein --version` caía com `PackageNotFoundError`; `git rev-parse` sem `safe.directory` | Portado do Motor | `tests/test_cli.py`, `tests/test_identity.py` (checkout de outro dono) |
| #7 | Traceback de Python na tela inicial para FASTQ duplicado, invertido ou inválido | Uma linha em português com o que fazer | `desktop/tests/test_import_messages.py` |
| #8 | Instalar o Builder travava a janela: sem progresso, Cancelar desabilitado, fechar dizia "Não há preparação ativa" | Operação ativa como a preparação: `setsid` com id de operação, andamento na linha de estado, **Cancelar instalação do Builder** funcional, aviso ao fechar que nomeia a operação | `builder-operation.test.cjs`, `test_install_builder.py` |
| #14 | Builder 1.0.2 instalado aparecia como pronto e não podia ser atualizado | Estado `outdated` (continua utilizável) e botão **Atualizar montador Gene-In Builder…**; atualização que não termina devolve a versão anterior | `test_builder_status.py`, `test_install_builder.py` |
| #15 | Sem checagem de espaço, cache em `~/micromamba`, trava bloqueante, erro offline cru | Recusa abaixo de ~2 GiB antes do download, `MAMBA_ROOT_PREFIX=$bundle_dir/mamba`, `flock -n` ("Já existe uma instalação do Gene-In Builder em andamento"), mensagem sem internet | `test_install_builder.py` |
| #21 | SPAdes travado prendia a análise sem fim | `GENEIN_SPADES_TIMEOUT_SECONDS` opcional, **desligado por padrão**; ao estourar encerra a árvore e sai 124 | `scripts/tests/test_spades_watchdog.sh` |
| #22 | Rótulos diferentes, dois "Salvar diagnóstico", `wsl-timeout` sem orientação, parciais ocultas após cancelar, "Revisar e reexecutar" em importação, `builder` cru, `previous` errado após reversão, timeout cru no `prepare()` | Rótulo único **Instalar montador Gene-In Builder…**; um botão de diagnóstico; **Verificar novamente** em destaque com orientação de `wsl --shutdown`; parciais após cancelar; nome **Gene-In Builder** na interface e no laudo (o JSON guarda `builder`); `previous` preservado e `failedSource` registrado | `builder-operation.test.cjs`, `js_modules.test.mjs`, `activation.test.cjs`, `test_report_execution_choices.py` |
| #9 | Sem passo a passo do SmartScreen | `COMECAR.md` e guia do Desktop: SHA-256 → **Mais informações** → **Executar mesmo assim** | `product_copy.test.cjs` |
| #24 | Qualidade com espaço, DEL ou acento passava | Faixa ASCII 33–126, como o Builder | `test_input_validation.py` |
| #25 | Sem `X-Frame-Options`, `base-uri`, `form-action` | Iguais ao `session.py` do Motor | `test_security.py` |
| #26 | Limpeza sem novas tentativas | `maxRetries: 5` | `revision.test.cjs` |
| #27 | `verify-package.cjs` não olhava o Builder no `source.tar` | `scripts/source-archive.cjs` exige fonte, lock, instalador e versão igual à do adaptador | `source-archive.test.cjs` |

Também corrigido: as mensagens do adaptador e o `check_env.sh` mandavam rodar `bundle/install_builder.sh`, que não existe.

### Verificações

- Suíte engineering: 815 passed, 2 skipped; 157 passed; JS do painel 43/43; ShellCheck sem avisos nos scripts alterados. `node --test`: 71 pass, 11 skipped, 0 fail. Python de `desktop/tests` (unittest, como na CI): 96 OK.
- Builder real 1.1.0 (venv local, MEGAHIT 1.2.9, minimap2 2.28) com leituras sintéticas de semente fixa: `test_builder_installed.py` 2 passed; adaptador + coletor `exit 0` (o coletor da `b4baf1c` saiu com `exit 1`). Com o Builder 1.1.1 da madrugada: `convert` e coletor `exit 0`, `BUILDER_VERSION="1.1.1"`.
- `package-source.cjs` em Linux, num clone: `source.tar` com o Builder 1.1.0 conferido; `environment_id` igual ao da `b4baf1c` (a próxima preparação não reinstala o ambiente).
- Receita: nenhum script listado em `environment-recipe.json` mudou; hashes e `version` ficam iguais.

### Não verificado e decisões do autor

- Nada foi rodado em Windows: cancelamento real do `setsid`, diálogo ao fechar, SmartScreen, limpeza com `powershell.exe`.
- Ligar um tempo-limite padrão do SPAdes; assinatura Authenticode (`signExecutable` continua `false`).
- *(Feito na mesma madrugada: ver "Builder 1.1.1 embutido e paridade com o Motor" abaixo.)* Quando o `third_party/genein-builder` passar a 1.1.1, `EXPECTED_VERSION`, `PINNED_BUILDER_COMMIT` e o `PIN` do teste mudam juntos; `test_builder_version_contract.py` e `source-archive` acusam a divergência.
- `desktop/BASE.json` e `RELEASE.json` dependem da escolha do repositório público do Motor; ficaram como estão.

### Builder 1.1.1 embutido e paridade com o Motor (mesma madrugada)

Não é mudança científica: a ciência do Builder 1.1.1 é a da 1.1.0 (o `pcv2_pequeno` deu os mesmos produtos, conferido pelo agente do Builder); só mudam versão, validação de entrada e textos.

- `third_party/genein-builder` = `git archive c7a3121` do Builder com a regra da `b4baf1c` (CHANGELOG, LICENSE, MANIFEST.in, README, pyproject e `src/`; `COMMIT` com o commit completo). O teste opt-in `scripts/tests/test_builder_vendored_parity.py` (`GENEIN_BUILDER_SOURCE_REPO`) compara byte a byte: passou com o `0479899` antes da troca (prova a regra), falhou com o pin novo e a cópia antiga, passou depois. `diff -r` independente: vazio. `c7a3121` é da branch `madrugada/correcoes-1.1.1-20261210`, sem tag nem push: até o push, o `install-spec` (`git+https…@c7a3121`) não resolve fora desta máquina; a instalação pelo Desktop usa a fonte embutida e não depende dele. A tag `genein-builder-1.1.1` é decisão do autor.
- `EXPECTED_VERSION` = `1.1.1`, `PINNED_BUILDER_COMMIT` e `PIN` = `c7a3121…ddd6`. `builder_status.py` e `install-builder.sh` leem a versão do adaptador e da fonte embutida; um Builder 1.1.0 instalado aparece como desatualizado. Receita: nenhum script listado mudou, o lock do ambiente do Builder (`environment.yml` do Builder) não mudou; `version` fica 2.
- `package-source.cjs` num clone em Linux: `source.tar` com o Builder 1.1.1 (`COMMIT` `c7a3121…`, `__version__ = "1.1.1"`, `diff -r` com o archive vazio); `verifySourceArchive` aceita (517 arquivos); `environment_id` `cbbbf02d…6f56`, igual ao da `b4baf1c` (a próxima preparação não reinstala o ambiente científico).
- Ressincronização às 09:05 de 10/12: `third_party/genein-builder` = `git archive 141a505` (rodada 2 do Builder, mesma regra). `PINNED_BUILDER_COMMIT`/`PIN`/`RELEASE.json`/`THIRD_PARTY_NOTICES.md`/`MONTADOR-BUILDER.md` passam a `141a505…092f`. Conferido: `test_builder_vendored_parity.py` com `GENEIN_BUILDER_SOURCE_REPO` passa; `src/` idêntico byte a byte (SHA-256 por arquivo); `test_builder_installed.py` com o Builder 1.1.1 real: 2 passed. Os registros acima com `c7a3121` ficam como histórico.
- `test_builder_installed.py` com o Builder real 1.1.1: 2 passed. Novo `test_builder_pipeline_log.py` (opt-in, Builder real 1.1.1 + `run.sh` completo, leituras sintéticas de semente fixa): falhou antes (`Montador: builder` no log), passa depois.
- Laudo de `--contigs`: dizia `Montador selecionado | velvet` (padrão da configuração) sem o Velvet ter rodado; agora `Nenhum (contigs fornecidos)`, mesmo código do Motor (`test_report_execution_choices.py`, falhou antes).
- Testes de regressão trazidos do Motor e que já passavam aqui: `test_dashboard_manifest_import.py`, `evidence/test_run_failure_type.py`, `manifest_import.test.mjs`, `test_report_minimal_profiles.py`.

## 09/12/2026 — achado 7: o Motor abre as execuções do Desktop

O autor pediu a correção do achado 7 com teste e registro. Revisões de partida: Desktop `3138afa`, Motor `ddca3aa`. Não é mudança científica: nenhum parâmetro, limiar ou regra de decisão mudou. Mudaram a leitura de arquivos no Motor e a mensagem da página nos dois.

### Mudanças

| Onde | Antes | Agora | Motivo |
|---|---|---|---|
| Motor: leitura das tabelas (`common.iter_tsv`, `validate_run_artifacts.py`, `evidence_dashboard.py`, `evidence_analytics.py`, `report_details.py`, `apply_control_status.py`, `export_evidence.py`, leitor do grafo de evidências) | Só `.tsv`. A execução do Desktop era recusada com `missing or empty artifact: fragment_evidence.tsv` | `.tsv` ou `.tsv.gz`, com o mesmo código do Desktop. O Motor continua gravando `.tsv` | O Desktop grava `fragment_evidence`, `hsp_evidence` e as tabelas brutas do BLAST compactadas |
| Os dois: download de tabela pelo painel (`handler.py`) | Um `.tsv.gz` sairia como `text/plain` | `application/gzip`, em anexo | Bytes gzip não devem abrir como texto |
| Os dois: página de resultados (`adapters.js`, `operational.js`) | Execução recusada pela validação aparecia como "Execução: Falha — A análise não concluiu" e "Interrompida" | "Arquivos não validados: a análise terminou, mas os arquivos não passaram na validação deste aplicativo", com a mensagem da validação, o botão Revalidar arquivos e a data como "Finalizada". A falha real continua com "A análise não concluiu" | A mensagem antiga era falsa e levava a reexecutar sem necessidade |

O cache de otimização da validação no Motor (`optimization_pipeline.py`) não foi alterado: ele só roda sobre execuções do próprio Motor, que gravam `.tsv`. A versão do Desktop desse arquivo também tem uma diferença de regra (`analysis_recovered`), que não é de formato e fica fora deste achado.

A receita do ambiente não mudou, e nenhum script com hash na receita foi alterado.

### Testes que falham na revisão anterior

- **Motor, contra `ddca3aa`:** 4 testes Python falham e passam depois.
  - `test_evidence_analytics.py`: tabela analítica `.tsv.gz` (copiado do Desktop) e `test_desktop_layout_with_compressed_evidence_tables_is_read`, com `fragment_evidence` e `hsp_evidence` compactadas como o Desktop grava.
  - `test_validate_run_artifacts_headers.py`: cabeçalho de `hsp_evidence.tsv.gz`.
  - `tests/evidence_graph/test_mapper.py`: grafo com `fragment_evidence.tsv.gz`.
- **Motor, reclassificação do lote:** `test_audit_20261202.py` ganhou o teste da tabela de fragmentos compactada, copiado do Desktop. A checagem de texto do mesmo arquivo foi ajustada para a leitura das duas formas.
- **Os dois, página:** "results distinguish files that failed this app's validation from an analysis that did not finish" (`js_modules.test.mjs`) falha com o `adapters.js` e o `operational.js` anteriores, nos dois repositórios.
- **Desktop:** recebeu o mesmo teste da execução com tabelas compactadas. Ele passa também antes da mudança, porque o Desktop já lia `.gz`; serve para manter os dois iguais.

### Painel cruzado repetido

`painel_cruzado.sh` agora confere também a mensagem da página e o download da tabela de fragmentos. Mesmas 16 execuções de cada aplicativo da rodada anterior; Desktop `bb9e10c`, Motor `3c1a857`.

| Painel | Execuções de | Validação | Tabelas do explorador | Página | Download de fragmentos |
|---|---|---|---|---|---|
| Desktop | Desktop (controle) | 16 de 16 | 16 de 16 | Sem erro; "A análise não concluiu" em 0 | 200, `application/gzip` |
| Desktop | Motor | 16 de 16 | 16 de 16 | Sem erro | 200, `text/plain` |
| Motor | Motor (controle) | 16 de 16 | 16 de 16 | Sem erro | 200, `text/plain` |
| Motor | Desktop | **16 de 16** (antes 0) | **16 de 16** (antes 0) | Sem erro; "A análise não concluiu" em 0 (antes 3 de 3) | 200, `application/gzip` |

- **Mesma leitura nos dois painéis:** para cada produtor, os dois leitores dão o mesmo status, veredito, `unique_templates`, contagem de linhas das 7 tabelas, artefatos ausentes e comparação. Foram 0 diferenças nas 32 leituras.
- **Mensagem nova no navegador (Motor `1ee4117`):** numa cópia descartável, o `fragment_evidence.tsv.gz` de S1 (Desktop) foi apagado e a execução aberta no painel do Motor. A página mostrou "Arquivos não validados" com a mensagem da validação, Revalidar arquivos e "Finalizada", sem "A análise não concluiu".

### Suítes

- **Motor:** pytest em `scripts/tests` e `tests`: 941 passaram, 4 pulados. Painel (`node --test`): 36 passaram. shellcheck sem aviso.
- **Desktop:** pytest em `scripts/tests` e `tests`: 976 passaram, 3 pulados. `unittest` de `desktop/tests`: 81 OK. `npm test`: 57 passaram, 11 pulados. Painel: 40 passaram. shellcheck sem aviso em `painel_cruzado.sh`.

### Limites

- Dados sintéticos; no navegador, 3 páginas por combinação e 1 página com arquivo removido.
- Lotes (`batch_evidence.json`) do Desktop não foram abertos no painel do Motor. A leitura de `fragment_evidence.tsv.gz` na reclassificação do lote tem teste próprio.

## 09/12/2026 — painel de cada aplicativo abrindo as execuções do outro

O autor pediu este teste depois da correção do achado 6. Revisões: Desktop `e701693`, Motor `ddca3aa`. Nada no código foi alterado nesta rodada.

### Método

- **Execuções:** as 16 da comparação repetida (8 cenários × 2 bancos) de cada aplicativo, copiadas para `results/evidence` de uma worktree descartável do outro.
- **Controle:** cada aplicativo também abriu as próprias execuções.
- **API:** os serviços que o painel usa: inspeção e validação, resultado, resumo, as 7 tabelas do explorador e os artefatos baixáveis.
- **Navegador:** Chromium com o painel real.
  - Desktop: o servidor do aplicativo (`desktop/linux/server.py`), com o cabeçalho de sessão que o aplicativo Windows envia e o `DESKTOP_BUILD.json` gerado como no empacotamento.
  - Motor: `scripts/ux_dashboard.py`.
  - Páginas de resultado de S1, S2 e S7 (NCBI).
- **Scripts:** `comparacao-motor/painel_cruzado.sh`, com `painel_api.py` e `painel_navegador.js`.

### Resultado

| Painel | Execuções de | Validação | Tabelas do explorador | Página de resultado |
|---|---|---|---|---|
| Desktop | Desktop (controle) | 16 de 16 válidas | 16 de 16 | Veredito, evidência graduada e dimensões; nenhum erro no console |
| Desktop | Motor | 16 de 16 válidas | 16 de 16 | Igual ao controle: mesmo veredito, mesma evidência graduada (S1: 58 e 51 templates). No S2, sem suporte medido, não aparece zero falso |
| Motor | Motor (controle) | 16 de 16 válidas | 16 de 16 | Veredito e dimensões; nenhum erro no console |
| Motor | Desktop | **0 de 16** (`EVIDENCE_INVALID`) | 0 de 16 | **"Execução: Falha — A análise não concluiu"** nas 3 páginas |

### Achado 7 (Motor): execuções do Desktop recusadas e mostradas como falha

- **Causa:** o Desktop grava `fragment_evidence`, `hsp_evidence` e as tabelas brutas do BLAST como `.tsv.gz`, a economia de disco que só o Desktop tem. A validação de artefatos e o painel do Motor procuram só `.tsv` e recusam a execução com `missing or empty artifact: fragment_evidence.tsv` e `hsp_evidence.tsv`.
- **Efeito:** a execução está completa e o documento de evidência é aceito pelo validador do Motor (rodada anterior). Mesmo assim, o painel diz que a análise não concluiu, o que é falso. Não há perda de dado nem veredito errado, mas o usuário é levado a crer que precisa reexecutar.
- **Correção possível:** levar ao Motor a leitura de `.tsv.gz` que o Desktop já tem. Ela fica em `validate_run_artifacts.py`, `evidence_dashboard.py`, `evidence_analytics.py`, `report_details.py`, `apply_control_status.py`, no leitor do grafo de evidência e no cache de otimização. A mensagem de falha também deveria distinguir "formato não reconhecido" de "análise não concluída". Não foi aplicada nesta rodada; foi aplicada na rodada seguinte (seção acima).

### Observações do teste

- **Rota `/api/desktop/graded`:** existe só no servidor do aplicativo Desktop. Aberto por `scripts/ux_dashboard.py`, o painel do Desktop mostra "Evidência graduada indisponível" com o HTML do erro 404 cru, também nas próprias execuções. No aplicativo isso não acontece. É defeito menor de apresentação, só fora do aplicativo.
- **Status do job:** nos dois painéis aparece "Status técnico do job: Não iniciada", porque as execuções vieram de `run.sh` e não de um job do painel. Isso vale também para o controle.
- **Limites:** dados sintéticos; 3 páginas por combinação no navegador, mas as 16 execuções pela API. Lotes (`batch_evidence.json`) não foram abertos, porque a comparação não gera lote pelo painel.

## 09/12/2026 — achado 6: um só contrato para métrica não medida

O autor pediu também a correção do achado 6. Base: Desktop `82ebe8e`, Motor `bffea3d`.

### Antes, depois e motivo

- **Antes:** o Motor gravava `0` em métrica não medida (suporte, cobertura, contagem de promoção, concordância de montagem), e o validador dele exigia esse `0`. Por isso recusava todo documento do Desktop, que grava `null`. O Desktop já lia os documentos do Motor como documentos antigos.
- **Depois:** o Motor adota o contrato do Desktop.
  - `classify_sample.py` grava `null` e declara `metrics.unavailable_metric_encoding = "null"`.
  - `evidence_contract.py` é o mesmo arquivo nos dois: recusa `0` onde o documento declara `null`, e aceita `0` em documento sem o campo. Isso cobre os documentos antigos do Motor, inclusive os da candidata 2.1.0 gerados antes desta mudança.
  - Leitores do Motor que viam o `0`: o gráfico do painel deixa de converter `null` em zero (`number()` em `charts.js`, como no Desktop); o resumo de promoção grava `null`; o laudo mostra "não avaliado" na linha dos gates de promoção. Os textos das ressalvas e o domínio de validação continuam próprios de cada aplicativo.
- **Motivo:** um zero que não foi medido já tinha aprovado controles no lote (achado 3). Com o mesmo contrato, um aplicativo lê os resultados do outro sem converter ausência em medição.

Nenhuma busca, regra, limiar ou veredito mudou. Muda só como o Motor grava o que não foi medido.

### Testes

| Teste | Na revisão anterior | Agora |
|---|---|---|
| `scripts/tests/evidence/test_cross_document_contract.py` (4), idêntico nos dois, com um documento real de cada aplicativo como fixture (cenário S2 da comparação, caminhos locais trocados por neutros) | Motor `bffea3d`: 3 falham. Recusa o documento do Desktop (`must be numeric`), grava `0` e não recusa `0` no documento `null`. Só o documento antigo do Motor passa | 4 passam nos dois |
| `dashboard/tests/js_modules.test.mjs`, teste novo do gráfico de suporte com `null`, nos dois | Motor: falha, porque o gráfico recebia três zeros | Passa nos dois |
| Motor: `test_sample_classes`, `test_alpha2_regressions`, `test_scientific_corrections`, `test_evidence_analytics` | Esperavam `0` | Esperam `null` e a recusa de `0` com o marcador |
| `comparacao-motor/contrato_cruzado.py` sobre os 64 documentos das duas rodadas (antes e depois da mudança) | Validador do Motor `bffea3d`: 16 de 64 aceitos (só os próprios documentos antigos) | Desktop: 64 de 64; Motor: 64 de 64 |

### Comparação repetida

- **Cenários:** nos 16, os vereditos, as métricas e as 9 tabelas são iguais. As diferenças de JSON entre os documentos caíram de 14–144 por cenário para 3–8. Sobram só o texto das ressalvas e os campos `validation_domain` e `validation_domain_not_evaluated`, que só existem no Desktop.
- **Lotes:** os três continuam com tabelas idênticas byte a byte entre os dois. No lote `ideal`, a amostra termina `CONTROL_NOT_DETECTED` nos dois.
- O `resumo.json` é desta rodada.

### Verificação

| Verificação | Desktop | Motor |
|---|---|---|
| `pytest scripts/tests tests` | 975 passaram, 3 ignorados (antes 971) | 936 passaram, 4 ignorados (antes 932) |
| `unittest desktop/tests` | OK | — |
| `npm test` (desktop) | 57 passaram, 11 ignorados | — |
| `node --test dashboard/tests` | 39 passaram | 35 passaram |
| `shellcheck --severity=warning` | scripts de `comparacao-motor/` sem aviso | — |

### Limites

- Fora do contrato do documento, as diferenças intencionais continuam (seção da comparação): armazenamento `.tsv.gz` no Desktop e importação do Builder por pasta no Motor, entre outras. O painel de um aplicativo não foi testado abrindo uma pasta de execução do outro; o teste cruzado cobre o validador e a exportação do documento. Testado na rodada seguinte (seção acima): o Motor recusa as execuções do Desktop por causa do `.tsv.gz`.
- Os demais limites da rodada anterior continuam.

## 09/12/2026 — correções da comparação Desktop × Motor

O autor pediu para corrigir os achados 1 a 5 da comparação (seção abaixo). Cada achado tem um teste que o reproduz e o registro de antes, depois e motivo.

- Base: Desktop `59f05e0`, Motor `457873e`.
- As correções do Motor copiam o código do Desktop, sem reescrever.
- O achado 6 (contratos de documento) continua só registrado.

### Antes, depois e motivo

| # | Onde | Antes | Depois | Motivo |
|---|---|---|---|---|
| 1 | Motor, `aggregate_hsps.py` | O `sseqid` guardava o invólucro do NCBI (`ref\|NC_900001.1\|`). O remapeamento abortava e os hits ficavam sem rótulo. | `canonical_subject_id` (mesmo código do Desktop) converte para `accession.version` os invólucros `ref`, `gb`, `emb`, `dbj`, `tpg`, `tpe` e `tpd`, com ou sem `gi\|N\|`. Identificadores próprios com `\|` ficam intactos, e os campos brutos do BLAST continuam em `raw_fields`. | Os rótulos, o FASTA e o índice do Bowtie2 usam `accession.version`. |
| 2 | Motor, `collect_batch_metrics.py` | O numerador do controle positivo era o maior suporte entre todos os candidatos da biblioteca. | Só contam os loci do alvo declarado, pelo identificador da referência ou pelo táxon do painel. Sem eles, o suporte é `NA` e o controle fica `NOT_QUALIFIED`. | Declarado para um vírus ausente, o positivo saía `QUALIFIED` com o suporte de outro vírus. |
| 3 | Motor, `collect_batch_metrics.py` e `evaluate_controls.py` | Suporte não medido, gravado como `0` no documento, entrava no lote como RPM 0. A amostra ficava `CONTROL_NOT_DETECTED`. | O coletor só lê o suporte com status `SUPPORT_AVAILABLE`; nos outros casos grava `NA`. Com `NA`, o avaliador dá `NOT_EVALUATED` (`MISSING_NORMALIZED_READ_SUPPORT`) e não calcula razão. A codificação do documento do Motor (`0` para métrica não medida) não muda. | Um zero que não foi medido aprovava o controle. A amostra suja S2, sem reads, terminava `DETECTED`. |
| 4 | Motor, `sample_steps.sh` | O AWK do resgate tomava o spot `.1`/`.2` do SRA como marca do mate: 10 registros, 8 cabeçalhos únicos. A checagem de unicidade abortava o resgate. | `rescue_fastq_to_fasta.py` (o mesmo do Desktop) separa os mates pelo arquivo ou pela descrição do FASTQ e preserva o spot. A unicidade dos `qseqid` é conferida no FASTA temporário, antes de ele substituir o definitivo. A mensagem do Motor para resgate vazio foi mantida. | Todo arquivo pareado do SRA tem os spots 1 e 2. |
| 5 | Desktop e Motor, `collect_batch_metrics.py` | Um negativo sem locus do alvo recebia `NA`. Uma amostra com 58 RPM medidos e negativo limpo ficava `NOT_EVALUATED`. | Os negativos somam todos os loci do alvo com suporte medido, candidatos e exploratórios. Sem locus do alvo, o negativo conta `0` medido só se `blast_search_complete` for `true` na proveniência e a etapa `read_remapping` estiver `done` em `run_state.json`. Sem isso, continua `NA`. Amostras e positivos continuam contando só os candidatos. | O negativo limpo é o lote bom mais comum. A ausência só vale como medida quando a busca e o remapeamento rodaram. Contar os loci exploratórios no negativo é mais conservador: um hit curto, ou com melhor hit fora do alvo, que tenha reads medidas no negativo agora pesa contra a amostra. |

A regra 5 é científica e está registrada também em `MUDANCAS_CIENTIFICAS.md`. A nota de RPM do laudo (`graded_evidence.py`) passou a dizer quando o negativo sem locus do alvo conta como zero. Nenhum limiar, perfil, busca ou alinhamento mudou. Também não mudaram a revisão científica (`scientific_review_20261202_v1`) e a receita do ambiente, porque nenhum script listado em `sources` mudou. A decisão de criar uma revisão científica nova para a regra 5 fica com o autor.

### Testes que reproduzem

| Teste | No código anterior | Com a correção |
|---|---|---|
| Desktop, `scripts/tests/evidence/test_batch_control_support.py` (6) | 2 falham: zero medido no negativo limpo e locus exploratório no negativo | 6 passam |
| Motor, o mesmo arquivo | 6 falham. O coletor antigo recusa suporte `null` e não separa os alvos | 6 passam |
| Motor, `test_ncbi_subject_identity.py` (2) | Não carrega: `canonical_subject_id` não existe | 2 passam |
| Motor, `test_rescue_fastq_to_fasta.py` (14) | Não carrega: o conversor não existe. A checagem do `sample_steps.sh` recusa o padrão `[.][12]` do AWK | 14 passam |
| Motor, `test_etapa5_artifacts_metrics.py` | Esperava RPM 0 sem candidato e erro com `NA` | Trocado pela versão do Desktop (sem o bloco de `desktop/package.json`). Passa com `tests/test_batch.py`, o lote real |

`comparacao-motor/sra_rescue.sh` agora roda os três conversores sobre os mesmos FASTQs do SRA: o AWK do Motor em `457873e` deu 8 cabeçalhos únicos em 10, o conversor novo do Motor deu 10 em 10, com FASTA idêntico ao do Desktop.

### Comparação repetida

Rodada com os mesmos scripts, semente e ferramentas da seção abaixo. O `resumo.json` foi atualizado.

- **Cenários (8 × 2 bancos):**
  - Com IDs locais, nada mudou em relação à rodada anterior.
  - Com accessions do NCBI, o Motor agora termina S1 e S3, que antes abortavam, e o S7 dá `NO_SIGNAL`, que antes dava `REVIEW`. Os 16 vereditos são iguais nos dois, e as 9 tabelas são idênticas em todos.
  - Sobram diferenças de documento sem efeito no veredito: suporte e cobertura não medidos (`null` no Desktop, `0` no Motor, o achado 6), o texto das ressalvas e o domínio de validação, que só existe no Desktop.
- **Lotes:** as tabelas de métricas e de controles são idênticas byte a byte entre os dois repositórios.

| Lote | Antes, Desktop | Antes, Motor | Depois, nos dois |
|---|---|---|---|
| `certo`: amostra S2, sem reads | Amostra `NOT_EVALUATED`, veredito `REVIEW` | Amostra `CONTROL_NOT_DETECTED`, veredito `DETECTED` | Amostra `NOT_EVALUATED`, veredito `REVIEW` |
| `alvo_errado`: positivo declarado para o vírus vizinho | Positivo `NA`, `NOT_QUALIFIED` | Positivo 58 RPM, `QUALIFIED` | Positivo `NA`, `NOT_QUALIFIED` |
| `ideal`: amostra com 58 RPM e negativo limpo | Amostra `NOT_EVALUATED` | Amostra `CONTROL_NOT_DETECTED` | Amostra `CONTROL_NOT_DETECTED` (58 contra 0 RPM) |

### Verificação

Ferramentas instaladas como na rodada anterior: BLAST+ 2.12.0, Bowtie2 2.5.2 e samtools 1.19.2 do Ubuntu, além do BLAST+ 2.17.0 no `PATH`.

| Verificação | Desktop | Motor |
|---|---|---|
| `pytest scripts/tests tests` | 971 passaram, 3 ignorados (antes 965) | 932 passaram, 4 ignorados (antes 909) |
| `unittest desktop/tests` | 81 OK | — |
| `npm test` (desktop) | 57 passaram, 11 ignorados | — |
| `node --test dashboard/tests` | 38 passaram | — |
| `shellcheck --severity=warning` e `bash -n` | scripts de `comparacao-motor/` sem aviso | `sample_steps.sh` sem aviso |

### Limites

- Continuam os limites da comparação: dados sintéticos de um alvo e uma semente, Bowtie2 e samtools fora das versões fixadas e o lote rodado pelos scripts. Somam-se a eles o `tests/test_batch.py` do Motor e o `test_etapa5` dos dois.
- Nenhum dado real foi reprocessado. A regra 5 muda o resultado de lotes reais com negativo limpo, que antes ficavam `NOT_EVALUATED` e agora podem chegar a `DETECTED`. Vale repetir um lote real conhecido antes da entrega.
- Achado 6 em aberto nesta rodada: os documentos de um repositório ainda não eram lidos pelo outro. Corrigido na rodada seguinte (seção acima).

## 09/12/2026 — comparação científica Desktop × Motor

Comparação pedida pelo autor depois da revisão de `a4a2ec9`. Ela usou o Desktop em `964f6f2` e o Motor em `3c0771a` (branch do PR #1). Foi feita em duas partes: leitura do código científico regra a regra e execução das duas implementações com as mesmas entradas. Os scripts e o resumo estão em `comparacao-motor/`. Nada no código foi alterado nesta rodada.

### Método

- **Código:** foram comparados todos os arquivos de `scripts/evidence`, `scripts/pipeline` e `config` que diferem. Desde a base comum (`e6a9b1c` do Motor = `c4da44a`), só o Desktop alterou o código científico: o Motor mudou apenas painel, banco, laudo e validação de entrada.
- **Execução:** foram 8 cenários sintéticos (semente fixa) com dois bancos competitivos. Um usa IDs locais, como o painel de `build_competitive_db.sh`. O outro usa accessions do NCBI, montado com `makeblastdb -parse_seqids`.
- **Cenários:**
  - S1, positivo limpo com reads;
  - S2, amostra suja com hospedeiro, bactéria, vírus 5% divergente e quimera de 15 pb;
  - S3, negativo sujo com reads;
  - S4, bloco idêntico entre o alvo e o vírus vizinho;
  - S5, só fragmentos curtos;
  - S6, fita reversa;
  - S7, contig mais próximo do não-alvo;
  - S8, zero contigs.
- **Ferramentas:** BLAST+ 2.17.0, a versão fixada no ambiente, extraída do pacote bioconda `blast-2.17.0-h66d330f_0`. Bowtie2 2.5.2 e samtools 1.19.2 do Ubuntu; o ambiente fixa 2.5.5 e 1.24.
- **Lote:** `collect_batch_metrics.py`, `evaluate_controls.py` e `apply_control_status.py` de cada repositório, sobre as próprias execuções.

### Iguais nos dois

- `evidence_profiles.json`, `evidence_activation.json` e `analysis_profiles.json` são idênticos byte a byte.
- Os parâmetros do BLAST são os mesmos, assim como o QC padrão (20 pb e Phred 20).
- O coletor de candidatos tem as mesmas regras: reads de 20–100 pb, não montadas a partir de 20 pb e teto de 250.000.
- A competição, os loci, a qualificação e os rótulos do veredito têm a mesma lógica.
- **Com IDs locais, os 8 cenários deram o mesmo veredito nos dois.** As 9 tabelas de cada cenário são idênticas linha a linha: BLAST, fragmentos, HSP, competição, loci, suporte, cobertura e linhagem.
- No JSON da evidência, as diferenças são só de forma:
  - métrica não medida grava `null` no Desktop e `0` no Motor;
  - os textos das ressalvas diferem;
  - o Desktop tem os campos `validation_domain` e `unavailable_metric_encoding`.

### Achados

| # | Lado | Achado | Evidência | Gravidade |
|---|---|---|---|---|
| 1 | Motor | Sem a correção de identidade do NCBI (Desktop, 10/11/2026). Com banco competitivo montado com `-parse_seqids` sobre accessions, o BLAST 2.17 devolve `ref\|NC_900001.1\|`, que não casa com os rótulos. | Reproduzido. S1 e S3 (com reads) abortam com `locus … references unknown sequence ref\|NC_900001.1\|`. Sem reads, todos os hits ficam sem rótulo e a especificidade fica `NOT_EVALUATED`. No S2, contigs de hospedeiro (`NC_900003.1`) e de bactéria viram candidatos qualificados. No S7, o veredito vira `REVIEW` em vez de `NO_SIGNAL`. No S6, o locus do alvo deixa de qualificar. O painel de `build_competitive_db.sh` (IDs `GI2_…`) e o banco de perfil (sem `-parse_seqids`) não são afetados. | Alta quando ocorre |
| 2 | Motor | O controle positivo usa o maior suporte da biblioteca, e não o suporte do alvo declarado (corrigido no Desktop em 10/11/2026). | Reproduzido. O positivo do S1 declarado para o vírus vizinho, sem suporte, fica `QUALIFIED` com 58 RPM de outro vírus. No Desktop: `NA` e `NOT_QUALIFIED`. | Alta |
| 3 | Motor | Suporte não medido gravado como `0` entra no lote como medição. | Reproduzido. A amostra suja (S2), sem reads e portanto sem remapeamento, recebe RPM 0 e `CONTROL_NOT_DETECTED`, que conta como controle aprovado, e termina **`DETECTED`**. No Desktop termina `REVIEW` com controle `NOT_EVALUATED`. | Alta |
| 4 | Motor | No resgate, o spot `.1`/`.2` do SRA é tomado como marca de mate (corrigido no Desktop, `f86b779`). | Reproduzido com o trecho AWK do Motor isolado: 10 registros, 8 cabeçalhos únicos. Os spots 1 e 2 de R1 e R2 colidem e a checagem de unicidade aborta o resgate. Todo arquivo pareado do SRA tem esses spots. Desktop: 10 únicos. | Média |
| 5 | Desktop | Controle negativo limpo bloqueia o veredito do lote. O coletor grava `NA` quando o negativo não tem locus do alvo, e o avaliador não compara com `NA`. | Reproduzido. Amostra com 58 RPM medidos e negativo sem sinal do alvo resultam em `NOT_EVALUATED` (`MISSING_NORMALIZED_READ_SUPPORT`). No Motor: `CONTROL_NOT_DETECTED`. Os testes do Desktop cobrem o avaliador com `0` no negativo, mas o coletor nunca produz `0` quando falta locus. Assim, o caso mais comum de lote bom não chega a `DETECTED`. | Média-alta |
| 6 | Ambos | Contratos de documento divergentes. O validador do Motor exige `0` em métrica de candidato não medida e recusaria um documento do Desktop (`null`). O Desktop aceita o `0` do Motor como documento antigo. | Lido no código (`evidence_contract.py`); não executado. | Baixa enquanto um não lê os resultados do outro |

Diferenças intencionais, sem efeito no veredito:

- Só no Desktop:
  - evidência graduada no laudo;
  - armazenamento `.tsv.gz` e estimativas de disco com compressão;
  - Builder como montador;
  - origem de cada parâmetro na proveniência.
- Só no Motor:
  - importação de pasta do Builder (`--builder-dir`);
  - `GENEIN_ALLOW_TEST_PARAMS`, que aceita um perfil alterado marcado como `EXPERIMENTAL_UNFROZEN_TEST`.

### Testes que só rodam com as ferramentas reais

Com BLAST+ 2.12.0, Bowtie2 2.5.2 e samtools 1.19.2 do Ubuntu instalados, os testes que exigem essas ferramentas passaram a rodar. Sem elas, esses testes eram ignorados aqui e também no job `engineering` da CI, que roda a suíte geral sem instalar essas ferramentas.

Um deles falhava nos dois repositórios: `test_real_host_filter_drops_entire_pair_if_one_mate_maps_host`. Os dois mates não-hospedeiro do dado sintético eram idênticos (75 N com a mesma qualidade). A nova recusa de R1 e R2 com os mesmos registros, de `99a3c3c` no Desktop e `7c32434` no Motor, rejeitava a saída do filtro. A recusa está correta e o defeito era do dado de teste. O mate R2 não-hospedeiro passou a ter uma sequência própria. A regra de validação não mudou.

| Repositório | Antes da correção | Depois |
|---|---|---|
| Desktop (`scripts/tests` e `tests`) | 964 passaram, 1 falha, 3 ignorados | 965 passaram, 3 ignorados |
| Motor (`scripts/tests` e `tests`) | 1 falha em `test_host_filter.py` | 909 passaram, 4 ignorados (fastp real e ferramentas do Builder) |

### Recomendações (não aplicadas nesta rodada)

Aplicadas na rodada seguinte, registrada acima. O Motor manteve `0` no documento; o coletor do lote passou a ler só suporte medido.

- **Motor:** levar as correções 1 a 4 do Desktop, cada uma com o teste que reproduz o achado.
  - Para o achado 3, é preciso decidir antes: o Motor adota `null` para métrica não medida, como o Desktop, ou o avaliador passa a recusar `0` sem medição.
- **Desktop (achado 5):** decidir quando a ausência de locus do alvo no negativo conta como medida. Proposta: quando a busca do negativo foi completa e o remapeamento rodou, ausência de locus conta como `0` medido. Sem remapeamento, continua `NA`.
  - É uma mudança científica: precisa da decisão do autor, de teste e de registro de antes e depois.
- **Depois das correções:** rodar `comparacao-motor/` de novo até os dois darem o mesmo veredito em todos os cenários e lotes, ou até cada diferença restante estar justificada aqui.

### Limites

- Os dados são sintéticos, de um único alvo e uma única semente.
- A comparação cobre a etapa de evidência e o lote. Não cobre QC, filtro de hospedeiro, montagem, a fase do Builder nem o comparador do painel.
- O lote foi rodado pelos scripts diretamente, não pelo comando `genein batch`.
- Bowtie2 e samtools não são as versões fixadas no ambiente.

## 09/12/2026 — revisão independente de a4a2ec9 (Desktop) e 08366bf (Motor) e correções

Esta revisão foi feita sem depender dos registros anteriores. Cada achado foi conferido no código ou reproduzido em teste. As correções abaixo estão no commit seguinte a `a4a2ec9`. O instalador desse commit ainda não foi gerado nem testado no Windows.

| Achado | Antes | Agora | Motivo |
|---|---|---|---|
| Banco anterior ao recibo | Um FASTA de perfil sem `<ref>.ncbi.json` era tratado como não verificado e baixado de novo. Sem rede, a preparação falhava com um banco íntegro no disco. | `adopt_legacy_reference` emite um recibo com `origin: legacy_cache` (registros contados, `search_count` nulo) só quando o BLAST está completo, o manifesto do índice confere o SHA-256 do FASTA e o número de registros do BLAST é igual ao do FASTA. Nada é baixado. Um índice divergente não é adotado. No banco customizado, isso também exige a mesma consulta e o mesmo `NCBI_DB` dos metadados. | A atualização para a 0.2.0 não pode exigir download nem rede para bancos que já funcionavam. |
| Diagnóstico das falhas do banco | Só o limite tinha marcador. Consulta vazia, contagem indisponível e download inválido apareciam como código de erro genérico. | `fetch_ncbi_fasta` retorna 3 (sem registros), 4 (acima do limite, contagem em `.count`), 5 (contagem indisponível) ou 1 (download não verificado). O `db_manager.sh` grava `[DATABASE_NO_RECORDS]`, `[DATABASE_LIMIT_EXCEEDED] records=N limit=M`, `[DATABASE_COUNT_UNAVAILABLE]` e `[DATABASE_DOWNLOAD_INCOMPLETE]`, sempre informando que o FASTA e o banco anteriores foram preservados. `jobs.py` usa o mesmo leitor do Motor (`database_preparation_failure`). O painel mostra um título para cada causa e mantém **Voltar à seleção do banco**. | Cada causa pede ação diferente do usuário. |
| Abertura do painel | Uma única leitura lenta de `ready` (cliente `wsl.exe` sem resposta) encerrava a abertura. | `waitForBackend` repete a cada 500 ms até 120 s. Só desiste após 3 tempos esgotados seguidos do cliente ou diante de `HCS_E_CONNECTION_TIMEOUT`/`0x80370109`. Uma resposta comum zera a contagem. | O WSL ocupado responde devagar na primeira leitura, sem estar quebrado. |
| Falha ao ativar a versão nova | Se a fonte nova não ficava pronta, o Desktop terminava com erro e mantinha o estado apontando para ela. | `activate` guarda a versão ativa anterior. Se a nova não fica pronta e o esquema de dados não mudou, restaura a anterior, apaga a fonte pendente e informa que os dados não foram alterados. Com esquema diferente, não reverte e mostra o erro. | Uma atualização falha não deve deixar o aplicativo inutilizável. |
| Limpeza do Builder interrompido | `cleanup.sh` só reconhecia `env.interrupted.*`. | Reconhece também `builder-env.interrupted.*`, sem tocar no `builder-env` ativo. | Sobras do Builder ocupavam disco sem aparecer na limpeza. |
| FASTQ com `.` | A mensagem genérica "Símbolo incompatível" era exibida. | Uma mensagem própria pede a conversão de `.` em `N`. A regra de aceitação não mudou: `.` continua recusado. | É o caso mais comum de símbolo recusado, com correção conhecida. |
| Ordem R1/R2 | Sem aviso. | O painel e `docs/uso-e-bancos.md` informam que a ordem só é conferida quando os cabeçalhos marcam o membro do par (`/1`, `/2`, `1:N:`). Um teste fixa esse limite. | Arquivos do SRA sem marca passam sem conferência de ordem. |
| Laudo | O laudo usava "Decoy (configuração da execução)" com termos diferentes dos do comparador, e a montagem `consensus` aparecia sem descrição. | "Banco competitivo (decoy) na execução" com **Configurado**, **Sem banco configurado** ou **Não registrado**, e `consensus` como **MULTI — SPAdes, metaSPAdes e Velvet**. | O laudo e o comparador devem dizer o mesmo. |
| Limite do envio | `>= 500 MiB` só nos arquivos. Um envio logo abaixo do limite era recusado pelo servidor por causa dos campos do formulário. | Arquivos até 499 MiB, deixando margem para o formulário. | Evitar uma recusa sem explicação. |
| `desktop/BASE.json` | Dizia que o código era igual ao do Gene-In `e6a9b1c`. | Registra que `db_manager.sh` e `common.sh` divergem desde `3fad551` (recibo, adoção de banco antigo, códigos `[DATABASE_*]`). | A base declarada precisa corresponder ao código. |

Nenhum parâmetro, perfil ou limiar científico mudou nesta rodada. `DB_MAX_SEQUENCES` continua em 20.000. Os hashes `sources` de `desktop/environment-recipe.json` conferem e a versão da receita continua 2, porque nenhum script de instalação ou validação do ambiente mudou.

No Motor (PR de `08366bf`), a contagem e o download agora leem o mesmo resultado de `esearch`, salvo uma vez. Antes eram duas consultas, e um banco do NCBI atualizado entre elas aparecia como download incompleto. O Motor também recebeu as correções compartilhadas: mensagem do `.`, termos do laudo, aviso de R1/R2, margem do envio e ponto final na mensagem genérica de erro.

### Verificação

- Desktop, Python (`scripts/tests` e `tests`): 950 passaram, 18 ignorados (antes desta rodada: 940), nenhuma falha.
- Desktop, `desktop/tests` (unittest): 81 testes, todos passaram.
- Desktop, Node (`npm test` em `desktop/`): 68 testes, 57 passaram, 11 ignorados por exigirem Windows, nenhuma falha. Inclui 8 testes novos de abertura e ativação.
- Painel (`node --test dashboard/tests/*.test.mjs`): 38 no Desktop e 34 no Motor, todos passaram.
- Motor, Python (`scripts/tests` e `tests`): 895 passaram, 18 ignorados (antes: 890), nenhuma falha.
- `bash -n` sem erro em `common.sh`, `db_manager.sh` e `cleanup.sh`.
- Testes novos que reproduzem os achados:
  - códigos 3, 4 e 5 de `fetch_ncbi_fasta`;
  - marcadores de cada causa;
  - banco de perfil antigo reaproveitado sem rede;
  - índice divergente não adotado;
  - banco customizado antigo reaproveitado só com a mesma consulta;
  - leitura da falha pela API do painel;
  - `builder-env.interrupted`;
  - termos do laudo;
  - consulta única no Motor.

Instalação relatada pelo autor no Anexo A da revisão: instalador de `a4a2ec9`, SHA-256 `6df165ad0637a9d527716011cdf857363ec78f1fcfb5bbeda419ef1bba7e44dc`. Esse registro não foi conferido independentemente nesta rodada.

### Pendências para uma entrega estável

- Assinatura de código do instalador.
- Instalador gerado pela CI (as etapas de empacotamento Windows são ignoradas na CI atual).
- Instalação em Windows limpo.
- Atualização sobre uma instalação real com bancos reais, sobretudo bancos anteriores ao recibo.
- Download real do NCBI com a contagem obrigatória. Os testes usam EDirect simulado.
- Causa dos travamentos do SPAdes.
- `RELEASE.json` marcado como `research-release`: decisão do autor.

## 09/12/2026 — WSL e versão do Builder

- O WSL registrou `HCS_E_CONNECTION_TIMEOUT` em mais de uma distribuição. O Desktop distinguia incorretamente esse código como falta de virtualização. A tela agora orienta a verificar novamente e mantém o código no diagnóstico. A consulta inicial à distribuição e as leituras na abertura do painel têm limite de espera. Uma verificação posterior de leitura e gravação de 8 MiB funcionou no disco Linux e no volume Windows. Os registros de montagem anteriores mostram espera em I/O, com ocorrências nos dois volumes. A relação entre o timeout do serviço e o bloqueio do SPAdes segue indeterminada.
- Enquanto o servidor confirma um cancelamento, o painel mostra a solicitação em andamento, acompanha a resposta e evita um segundo pedido. A execução só aparece como cancelada após confirmação do servidor.
- O Builder 1.1.0 responde à consulta de versão, mas está fora da lista de compatibilidade desta candidata. A tela de preparação e o painel exibem a versão encontrada e a incluída, 1.0.2, e indicam a opção de instalação. A verificação distingue instalação ausente, incompleta, incompatível ou não verificável. A versão incluída e a lista de compatibilidade permanecem as mesmas. *(Superado: `b4baf1c` embute o 1.1.0, e em 10/12/2026 a lista passou a ser uma só, no adaptador: 1.1.1, 1.1.0, 1.0.2, 1.0.1, 1.0.0 e 3.0.0b1; ver a seção de 10/12.)*

## 09/12/2026 — correções da auditoria de usabilidade

- A importação confere a ordem dos mates quando marcada nos cabeçalhos, rejeita cópias do mesmo conteúdo e informa o arquivo em que encontrou corrupção. O upload aceita nomes acentuados, informa o limite do envio inteiro e impede seleção simultânea de ZIP e par. As importações do mesmo identificador usam o mesmo lock por amostra.
- O assistente guarda o rascunho na sessão, corrige o atalho para o conteúdo e valida entradas do formulário antes de iniciar o job. O acompanhamento informa falta de atualizações e preserva o comando de cancelamento. A causa do bloqueio intermitente do SPAdes no WSL permanece em investigação.
- O laudo identifica o montador selecionado e o estado registrado do decoy. Cada download leva o identificador da execução. O painel oculta o FASTA vazio de montagem. Quando todas as leituras são descartadas, o job termina no QC e guarda os relatórios de diagnóstico como saídas parciais.
- A preparação opcional do Builder só registra sucesso após a verificação e preserva o prefixo interrompido ao repetir. A interface aponta para a tela de preparação quando o Builder está indisponível. O adaptador desta versão reconhece o 1.0.2 incluído e recusa o wheel avulso 1.1.0. Os testes do Builder usam a verificação de versão real e processos fictícios para as falhas de preparação. *(Superado em 10/12/2026: o 1.1.0 é o incluído e o 1.0.2 instalado aparece como desatualizado, com atualização pela tela.)*

## 08/12/2026 — regressão local da candidata 7723ed2

Passaram 288 testes automatizados (58 Desktop no Windows, 37 JavaScript do painel, 78 Python do Desktop, 114 do backend e 1 cenário do instalador opcional do Builder no WSL) e 24 verificações de navegação e saídas no Chromium de teste. No primeiro percurso, o Chrome do computador inseriu tentativas de carregamento do antivírus que o teste bloqueou. A repetição no Chromium isolado passou também na checagem de rede.

No Electron, as três falhas simuladas de preparação de banco, por limite, retorno vazio e indisponibilidade, exibiram os diagnósticos e recuperaram o formulário enquanto preservavam os arquivos anteriores. O teste de falha durante uma análise manteve o parcial após reabrir e exportou o laudo da reexecução. As duas análises com o controle totalmente artificial executaram no WSL e exportaram pelo Windows, com e sem decoy. As duas conservaram 3.800 de 4.800 leituras e apresentaram os resultados de especificidade correspondentes.

O executável, `app.asar`, `source.tar` e `build.json` extraídos do instalador corresponderam à construção verificada. SHA-256 do instalador `6da7c089e2758b3cfc89e946d446c5ca4f900431cf6b7d1105a46e7ad94620c0`. O caso em Windows limpo e a atualização sobre dados reais ficaram fora desta rodada. O código e o instalador permanecem na mesma candidata. As evidências estão em `verificacao/regressao-desktop-7723ed2` no workspace.

### Atualização local da candidata 7723ed2

O NSIS de `7723ed23aad8a30f538e267ab3d2fbbe5e3f1add` atualizou a instalação local de `7e95033` com código de saída 0. O `build.json`, `app.asar` e `source.tar` instalados conferiram com o recibo da candidata. A fonte corrigida foi ativada na mesma distribuição WSL, reutilizando o prefixo e o esquema de dados.

O perfil principal estava vazio tanto antes como depois. Em um perfil separado de QA, o inventário de metadados foi idêntico antes e depois de ativar a nova fonte e incluiu dois FASTQ artificiais, um marcador fictício de banco e seis laudos de teste. Os inventários incluem caminho relativo, tamanho e data de modificação dos arquivos.

No executável instalado, uma resposta fictícia de 25.001 registros frente ao limite de 20.000 exibiu o diagnóstico e a ação **Voltar à seleção do banco**. A ação retornou ao campo com o texto preservado. O teste isolou o aviso no navegador interno do aplicativo, sem executar a consulta externa.

## 08/12/2026 — retorno do assistente após limite do banco

A versão anterior apresentava uma falha genérica de entrada e oferecia reexecução da amostra ao exceder o limite na preparação do banco. A correção ficou no commit `7723ed23aad8a30f538e267ab3d2fbbe5e3f1add`. O painel exibe as duas contagens e oferece **Voltar à seleção do banco**, com o rascunho vinculado ao job. A ação de reexecutar a amostra continua nos percursos de análise.

No reteste em Electron Windows e WSL, uma resposta fictícia retornou 25.001 registros e o limite foi 20.000. O preparo preservou os arquivos anteriores, não atingiu a etapa de download e o botão recuperou os campos após recarregar a página. Um campo obrigatório vazio foi identificado na própria interface. Passaram 37 testes JavaScript, 11 testes do estado dos jobs e 5 testes de integridade de transferência. O roteiro usou ferramentas de rede simuladas e registrou `reteste.json` em `verificacao/erro-limite-banco`.

## 08/12/2026 — controle artificial ruidoso com processamento real

No Gene-In Desktop 0.2.0 (`7e95033`), o Electron no Windows abriu o painel e submeteu o controle fictício `QA-CONTROLE-RUIDOSO` ao executor real no WSL. O perfil isolado usou somente sequências e referências artificiais, sem consulta a bancos externos. Foram importados uma vez 2.400 pares, dos quais 500 continham leituras de baixa qualidade. Em cada execução, o fastp recebeu 4.800 leituras, conservou 3.800 e descartou 1.000 por baixa qualidade. Os hashes de R1/R2 permaneceram iguais nas duas execuções.

- Sem decoy (`421d0da70ad94a6ab31cea57e589879e`), o laudo registrou um candidato fictício para revisão, com especificidade não avaliada.
- Com decoy (`8cabc3809fe64c0fbd24464ef5fc5437`), o laudo manteve um candidato fictício para revisão, com atribuição específica à referência artificial do ensaio.
- Os dois laudos Markdown foram baixados no Electron. O comparador apresentou a configuração de cada execução. O backend concluiu com ressalvas esperadas de remapeamento, cobertura e ausência de controles de lote. O remapeamento foi desligado nas duas execuções para isolar a comparação.

O roteiro de QA inicialmente aguardava uma resposta HTTP quando as opções estavam desligadas. Essa conferência ocorre localmente na interface. O roteiro passou a aguardar a confirmação exibida pelo painel. O reteste passou sem mudança no código do produto. Os laudos e `comparacao.json` estão em `verificacao/e2e-controle-ruidoso/exports/d2cb3d3b` no workspace de verificação.

## 08/12/2026 — fechamento local e recuperação de falha

**Aprovada para entrega local.** Gene-In Desktop 0.2.0 do commit `7e95033c2408db43d165acc17070d08d4a29862c`. Instalador Windows x64 SHA-256 `723d9349a4be3f304216ce6b75e442291ae0c6352c3bda19a8217f5e276d144a`. `app.asar` e `source.tar` da instalação conferiram com o recibo. Os arquivos do painel, servidor, fila e gerenciador usados no perfil isolado conferiram byte a byte com a fonte instalada.

| Verificação | Resultado |
| --- | --- |
| Aplicativo instalado | O painel do perfil de QA foi encerrado pela tela de preparação com confirmação de preservação de dados. **Abrir Gene-In** abriu uma nova janela com **Ambiente Pronto** e o Histórico carregou pelo WSL. |
| Falha e preservação | A execução `13b7e7cc64c348b89a2ae038a6258ac2` gravou um QC JSON fictício e um log, depois encerrou na etapa simulada de montagem (`assembly`) com código `23`. O painel exibiu a falha e as saídas parciais. Os downloads tiveram os mesmos SHA-256 antes de fechar, após reabrir pelo Histórico e após reexecutar. O painel não ofereceu laudo final, conclusão de ausência de candidatos ou link para o R1 limpo ausente nessa tentativa. |
| Reexecução | **Revisar e reexecutar** reaproveitou a amostra `QA-E2E-a1409241`, os arquivos de entrada e todos os parâmetros submetidos, inclusive o decoy fictício. Após confirmação, a nova execução `4cd7e5cfec2545fdaf939c623a34e878` concluiu e exportou o laudo Markdown. |
| Com e sem decoy | Mesma amostra e mesmos SHA-256 de entrada. Laudos de `qa-sim-off-214000e0` e `qa-sim-on-e93a1fc5` diferiram apenas em ID, `competition_enabled` e prefixo fictício do banco. O comparador exibiu os dois estados correspondentes. |
| Testes automatizados | 36 testes JavaScript do painel passaram. No Desktop, 58 passaram, nenhum falhou e 1 teste opcional do Builder foi ignorado. |

A simulação de recuperação usou a fila e o gerenciador de jobs do produto com um subprocesso fictício. O primeiro ensaio já preservava os arquivos, mas o simulador não marcava a etapa em que parou. O roteiro passou a marcar o controle de qualidade como concluído e a montagem como em andamento antes da falha. O reteste passou sem exigir correção no código do produto. A aprovação cobre os percursos locais de software com entradas e laudos fictícios.

Os comprovantes estão na pasta `verificacao/e2e-simulado-decoy/exports` do workspace de verificação. Arquivos `abertura-instalada-7e95033.json`, `recuperacao-a1409241/recuperacao.json` e `1870a0c7/comparacao.json`, acompanhados dos respectivos downloads.

## 08/12/2026 — execução simulada de ponta a ponta com e sem decoy

A cópia isolada do aplicativo usou os recursos verificados da candidata `7e95033` no Electron Windows. O executor de teste simulou apenas a etapa de processamento. A amostra fictícia `QA-E2E-4faec1b6` foi importada uma vez e reselecionada no segundo trabalho. A interface submeteu e acompanhou os dois trabalhos até Concluída. O aplicativo abriu os resultados, exportou os laudos pelo gerenciador de downloads do Electron e mostrou os dois estados do banco competitivo no comparador.

- Sem decoy, `qa-sim-off-04f91d13` registrou `competition_enabled=False` e prefixo vazio. Laudo de 8805 bytes, SHA-256 `986c272b645eb5423bda99c9d8be22800c33ad2513da6ac2ee6b253b6d4677df`.
- Com decoy, `qa-sim-on-9660d7c3` registrou `competition_enabled=True` e o prefixo fictício `/fixture/banco-decoy`. Laudo de 8823 bytes, SHA-256 `cf0b20d5f9ba547eafc5406213a36f45b1d60373d72d8a9146cbf3ded54032ed`.
- Os dois SHA-256 de entrada e o desfecho fictício sem sinal recuperado coincidiram. A comparação textual dos laudos apontou diferenças no ID, no parâmetro do decoy e no prefixo do banco. A validação recusou a configuração incompleta e depois um caminho fictício inválido, antes de aceitar os valores do ensaio.

A primeira tentativa do roteiro esperava que a amostra permanecesse selecionada depois da atualização da página de resultados. O roteiro passou a reselecionar explicitamente a mesma amostra na segunda análise. As duas submissões e exportações passaram em seguida. O ensaio cobre o ciclo de software e a rastreabilidade, incluindo o salvamento nativo com destino definido pelo teste.

## 08/12/2026 — rastreabilidade do decoy no comparador

Foram conferidos dois resultados de teste introduzidos no perfil isolado com a mesma amostra fictícia, sem candidatos. Os laudos registraram a configuração informada. O comparador nativo da candidata a16d27c não exibia essa configuração e usava uma mensagem de compatibilidade genérica. A tabela passou a mostrar o estado do banco competitivo a partir da proveniência registrada de cada execução. Registros antigos sem o campo recebem o estado Não registrado. A mensagem de compatibilidade identifica versões e políticas. Os 36 testes JavaScript do painel passaram, incluindo a regressão dos três estados. O ensaio cobre a apresentação e a rastreabilidade da configuração. Sensibilidade, especificidade e efeito biológico do decoy não foram medidos.

Reteste nativo da candidata `7e95033` instalada com o mesmo perfil. O comparador exibiu **Configurado** e **Sem banco configurado** nas linhas respectivas. Os dois casos fictícios mostraram zero candidatos e cobertura não medida. A revisão do assistente mostrou os campos do banco somente quando o decoy foi selecionado.

## 08/12/2026 — aceite do painel e do laudo pelo aplicativo Windows

- Com o WSL2 em NAT, o Windows alcançou o repositório do Ubuntu, mas o WSL, apesar de resolver o nome e alcançar o gateway, teve timeout nas conexões externas. Foi adicionado `networkingMode=mirrored` em `[wsl2]`, com cópia da configuração anterior. O modo foi confirmado após a retomada do WSL em ociosidade. A atualização APT passou a funcionar na distribuição de teste.
- No instalador `a16d27cca25df5f3651c8fd8f02697b9b6d78f6f`, a preparação pelo botão do aplicativo concluiu e verificou 167 identidades Conda exigidas. O botão **Abrir Gene-In** carregou o painel autenticado no Electron e a barra de contexto exibiu **Ambiente pronto**.
- O perfil de teste recebeu uma execução fictícia sem candidatos. A tela de resultados verificou os arquivos, exibiu a conclusão nas condições simuladas e abriu o diálogo do Windows para salvar o laudo graduado. O arquivo exportado tem 8430 bytes e SHA-256 `7af127d6c72102ad32dcb2d4e48f1b57d5c645e54a2808bd765e6b04bfdb360b`, idêntico ao conteúdo esperado do gerador de laudos para `qa-windows-cdb5236a`. O teste cobre a preparação do ambiente, a abertura nativa, a apresentação e a exportação do relatório de software. A execução científica do pipeline e o desempenho do decoy ficam fora deste aceite.

## 08/12/2026 — teste funcional do painel 0.2.0

Instalador `a16d27cca25df5f3651c8fd8f02697b9b6d78f6f`, SHA-256 `c5adfcb2ec4a1d8fc84c783df4a2b776fa63fbb28511cbb871f4c63744d0d258`. Máquina Windows 11 26H2, build 26300.9974, 31,2 GiB de RAM e Ubuntu 24.04 no WSL2. Os hashes dos recursos instalados conferiram com o recibo.

O servidor do Desktop e a interface vieram do `source.tar` do instalador e foram executados em uma cópia isolada. O acesso nativo do Windows à porta local do WSL foi recusado. Uma ponte de teste local encaminhou as requisições do Chromium para o servidor real, com a sessão autenticada do painel. A ponte foi encerrada ao fim do teste. Esse arranjo testa o painel e suas rotas HTTP. A abertura pelo Electron, usando a distribuição gerenciada pelo Desktop, continua pendente nesta máquina.

| Cenário | Resultado observado |
| --- | --- |
| Sessão, navegação e janela estreita | O servidor exigiu a sessão. As 11 áreas abriram. O menu de 390 px funcionou sem rolagem horizontal global. A sessão final do Chromium não registrou exceções JavaScript nem solicitações fora da origem local. |
| Ambiente e início da análise | O assistente exibiu as pendências de preparação e deixou desabilitado o início de uma análise. |
| Comparação competitiva (decoy) e remapeamento | Controles independentes. O painel apontou campos incompletos e o servidor recusou um caminho inexistente. Os testes de componente conferiram seleção, desligamento explícito, arquivos ausentes, componentes alterados e identidade dos arquivos fictícios. |
| Importação e lote | O par FASTQ fictício entrou com contagem de um par. Formato incorreto recebeu HTTP 400 e upload duplicado recebeu HTTP 409. O manifesto de lote inválido foi recusado. O manifesto válido entrou e pôde ser exportado em TSV. |
| Resultados e histórico | Execuções concluídas, falhas e canceladas apareceram no histórico. As saídas de falhas e cancelamentos ficaram identificadas como parciais. Um identificador inexistente teve mensagem própria. |
| Laudos e arquivos | O laudo fictício abriu na prévia e o Markdown baixado manteve os bytes. JSON, TSV e HTML foram entregues como arquivos. O laudo graduado sem candidatos apresentou o mesmo texto no JSON e no Markdown, sem registros de confirmação externa. |
| Explorador e comparação | Dois resultados artificiais carregaram no comparador com identidades e métricas lado a lado. Os testes de apresentação conferiram unidades e distinguiram valor zero, ausência de medição e execução inconclusiva. |
| Ciclo de vida e manutenção | Testes de componente cobriram cancelamento, diário, recuperação, preservação em backup, limpeza isolada e instalação simulada do Builder. |

Passaram 24 verificações no navegador e 186 testes de componente selecionados. Um teste Node específico de plataforma foi ignorado. Uma execução inicial da suíte Node falhou ao remover uma pasta temporária no Windows e passou quando repetida em uma pasta temporária dedicada. O ensaio avaliou funcionamento da interface, integridade e apresentação das saídas com arquivos fictícios. Permanecem pendentes a preparação integral do ambiente pela rede do WSL, a abertura nativa no Electron e a execução com os utilitários bioinformáticos instalados.

## 08/12/2026 — instalação no Windows com WSL já ativo

- O NSIS de `3fad551` instalou e o executável abriu a tela de preparação em um perfil isolado. Os hashes de `build.json`, `app.asar` e `source.tar` conferiram com o recibo. Uma tentativa na pasta de trabalho do Codex falhou porque a sandbox do Electron não tinha acesso àquela pasta. A segunda tentativa usou a pasta padrão do instalador.
- A distribuição de teste foi importada. O WSL resolveu os nomes dos repositórios do Ubuntu, mas as conexões expiraram. A mesma máquina acessou o repositório principal a partir do Windows. O `apt-get update` do build anterior retornou sucesso com avisos, fazendo a etapa seguinte reportar pacotes ausentes.
- Na correção, qualquer falha ao atualizar os índices APT interrompe a preparação antes da instalação de pacotes. A mensagem indica o problema de rede no WSL e o diagnóstico mantém o erro original. A lista de dependências e a identidade do ambiente permanecem iguais. A abertura do painel completo depende de concluir a preparação do ambiente.

## Reteste da candidata 0.2.0 após a VM Windows

- No build anterior, o instalador opcional do Builder procurava o `micromamba` em `~/.local/bin`. Ele agora usa `bin/micromamba` do runtime ativo. Um teste com ferramentas simuladas verifica a instalação e a reutilização do ambiente do Builder.
- A preparação de bancos e a referência legada da demonstração comparam o número de registros do FASTA com a contagem da mesma consulta e recusam tentativas com erro de transferência mesmo quando o comando sai com zero. No fluxo do painel, uma divergência no índice temporário impede sua promoção. Os testes cobrem perda de registros, erro com saída zero, reaproveitamento do cache somente após conferência do hash e preservação após falha de ativação. O primeiro teste na VM com o cache antigo precisa validar o download antes de substituí-lo.
- `CANDIDATO.json` agora inclui `build_json_sha256` calculado a partir de `resources/build.json` no pacote. A geração do recibo exige igualdade entre esse arquivo empacotado e o arquivo original do build.
- Verificações locais: 12 testes no Ubuntu WSL usando ferramentas simuladas e 58 testes Node aprovados no Windows, com 1 omitido pela plataforma. Permanecem pendentes o reteste desta candidata na VM e a confirmação do download real pelo ambiente da VM. A rodada não executou análises biológicas.

## Desktop 0.2.0: aceite do instalador pendente

- A [CI Windows da base](https://github.com/AlexgrothViro/GENE-IN-Desktop-Windows/actions/runs/46903338081/job/143538636206) gerou o pacote e abriu o executável empacotado. Não executou o instalador NSIS numa VM limpa. O artefato dessa execução não foi publicado pelo workflow.
- Para preparar uma candidata interna, executar **Desktop Windows** manualmente com **Somente empacotamento e testes do aplicativo Windows** habilitado. O artefato `Gene-In-Desktop-Windows-candidate` é coletado no mesmo job que compilou, verificou e abriu a aplicação, sem recompilar o instalador em outro job. No mesmo job, o instalador NSIS é executado silenciosamente em uma pasta inédita; a identidade e o hash do aplicativo instalado são comparados ao recibo. O aplicativo instalado deve abrir a tela de preparação. A evidência dessa abertura fica em `installed-setup-result.json`. Esse teste não ativa o WSL, não faz upgrade e ainda não foi executado para esta candidata.
- Conferir se o commit solicitado coincide com `desktop_commit` de `CANDIDATO.json` e de `build.json`. Conferir o SHA-256 do `.exe` com `Get-FileHash -Algorithm SHA256 <caminho-do-exe>` e comparar com `SHA256SUMS.txt`. Guardar os três arquivos com o instalador.
- Na VM Windows 11 x64, seguir **instalador → menu Iniciar → Preparar o Windows → reiniciar quando solicitado → abrir painel**. Em outro snapshot com WSL disponível e a versão anterior instalada, verificar upgrade, reabertura e preservação de dados de demonstração. Não usar a máquina de produção nem dados reais para o aceite. Registrar build do Windows, commit, SHA-256 e resultado de cada cenário antes de publicar.

## 01/12/2026 — coletor de qualquer tamanho levado à `main`

O PR #9 foi fundido na branch do PR #8 (`claude/builder-montador`), que já estava na `main`; o coletor não tinha chegado à `main`. Ele entra agora sobre a `main` com o PR #10, com dois ajustes de compatibilidade e sem mudar a rota curta:

- os fragmentos restritos do Builder seguem a regra da 0.1.8: ficam fora por padrão e só entram com `GENEIN_BUILDER_INCLUDE_RESTRICTED=1`, a mesma variável do adaptador (antes, o coletor os acrescentava sempre pelo manifesto);
- o manifesto do Builder 1.0.1, o embutido, é aceito.

Testes e remedições após os ajustes de compatibilidade (01/12/2026):

- **Windows 11 (`node v24.13.0`, `npm --prefix desktop test`):** 58 passaram, 0 falharam, 1 ignorado (`the optional Builder installs into its own prefix...`, teste Linux/WSL).
- **Builder 1.0.1 embutido real (`third_party/genein-builder/src` em `pcv2_pequeno`, 59 pares):** concluiu com `14` contigs (`>= 200 pb`), `10` fragmentos curtos (`50–199 pb`), `0` restritos e `0` pares não montados (`manifesto_execucao.json`).
- **A/B real com BLAST/Bowtie2/Samtools (`verify_query_sizes_real.py --builder-manifest` contra `origin/main`):** rota curta com `10 -> 10` consultas e `0` diferenças científicas nos 9 artefatos (`30 -> 30` candidatos, `18` linhas de empate, nível `DETECTED`); rotas longas `2 -> 4` consultas (`[150, 150, 350, 1770]`), `4` ocorrências de leitura, `1` template, `2` inícios; sobre a saída real do Builder `1.0.1` (`pcv2_pequeno`), `24 -> 24` consultas únicas (`merged_occurrences = 14`, `restricted_occurrences = 0`, `resource_precheck = PASSED`).
- **Padrão sem restritos no manifesto do Builder `1.0.1` (2 registros em `fragmentos_restritos.fasta`):** sem `GENEIN_BUILDER_INCLUDE_RESTRICTED`, `14` queries (`restricted_occurrences = 0`, restritos excluídos por padrão); com `GENEIN_BUILDER_INCLUDE_RESTRICTED=1`, `16` queries (`restricted_occurrences = 2`).
- **Pytest e ShellCheck no branch atualzado:** `test_candidate_query_sizes.py`, `test_spdx_headers.py` e `test_u18_byte_parity.py` → `15 passed in 0.32s`; `shellcheck --severity=warning scripts/pipeline/sample_steps.sh` sem avisos.

Nota: o ensaio A/B `verify_query_sizes_real.py` usa o painel sintético real e o conjunto de exemplo `pcv2_pequeno` com ferramentas reais (BLAST/Bowtie2/Samtools/Builder); validação biológica em amostras clínicas/de campo reais permanece pendente.

## 30/11/2026 — coletor de qualquer tamanho (mudança científica)

Origem: branch `trabalho/coletor-qualquer-tamanho` do motor (`d00b808`, `63684a0`, `1e41023`, `7eac4a5`), com pré-registro em `docs/desenvolvimento/coletor-qualquer-tamanho-20261111.md` daquele repositório. Motivo registrado ali: sequências longas, contigs e genomas completos não podem ser ignorados; em particular, o coletor descartava em silêncio as leituras de 150 pb que o Builder não montou.

**Defeito do desenho do motor no caminho normal, medido antes de portar.** O coletor novo aceita toda leitura de `--fastq` a partir de 20 pb, e no caminho sem Builder `sample_steps.sh` passa os FASTQ inteiros da amostra. Com 50.000 pares 2×150 pb (2% de insertos curtos): **2.101 consultas no B0 e 100.001 no coletor do motor**, isto é, toda leitura da amostra. Em 10 milhões de pares seriam cerca de 20 milhões de consultas BLAST convencionais. O motor só ensaiou esse coletor com o manifesto do Builder e com entradas sintéticas curtas.

**O que mudou (valor anterior → novo, e motivo):**

| Entrada | B0 (antes) | Agora | Motivo |
|---|---|---|---|
| FASTQ da amostra, 20–100 pb | coletada | coletada, idêntica | rota curta preservada |
| FASTQ da amostra, > 100 pb | ignorada em silêncio | não coletada, **contada** em `sample_fastq_above_100_not_taken_from_sample` | já representada pela montagem; coletá-la inundaria o BLAST |
| FASTQ < 20 pb | ignorada em silêncio | excluída, **contada** | decisão científica futura, como no pré-registro |
| Leituras que o montador declarou não montadas | inexistente | coletadas inteiras a partir de 20 pb; > 100 pb na rota convencional | o que de fato se perdia |
| Fragmentos restritos do Builder (< 50 pb) | publicados sem marca | com `ESPECIFICIDADE_NAO_VALIDADA` na proveniência | preservar a restrição do Builder |
| Com o Builder: resgate e leituras curtas | — (motor: desligados) | **mantidos**; o manifesto do Builder só soma | não perder braços de busca |
| Leituras não montadas acima de 250.000 | — | nenhuma coletada, aviso `UNASSEMBLED_READS_ABOVE_LIMIT` | limite de engenharia, não científico; ajustável por `UNASSEMBLED_MAX_READS` |

O manifesto do Builder passa a aceitar 1.0.0 e 3.0.0b1 e `sem_registros` (com aviso, já que os outros braços continuam). O balanço da coleta entra no fim do relatório.

**Salvaguarda de classificação.** No motor, o coletor exigiu `8698c92` porque um par isolado de 150 pb chegava a DETECTED. O Desktop não tem o nível REVIEW (DETECTED é o código de recuperação de candidatos), e o laudo graduado já exige pelo menos 2 templates e 2 inícios distintos medidos por remapeamento para SUPORTADO_POR_READS. Um teste fixa que 1 template e 2 inícios param em ATRIBUIDO_A_REFERENCIA. `8698c92` e `2c8ef7e` (limiares lidos do perfil e UNLABELED retido em REVIEW, com decisão do autor pendente sobre bancos sem `labels.tsv`) **não** foram portados.

| Verificação (Linux, BLAST 2.12, Bowtie2, samtools, fastp, MEGAHIT reais) | Resultado |
|---|---:|
| Caminho normal, 50.000 pares 2×150 pb | FASTA idêntico byte a byte ao B0 (2.101 consultas); 97.900 leituras > 100 pb contadas |
| A/B com o Evidence inteiro, rota curta | 10 → 10 consultas; 9 artefatos idênticos; 30 → 30 candidatos; mesmo nível; 18 linhas de empate entre alvos |
| Leituras longas não montadas | 2 → 4 consultas (150, 150, 350, 1.770 pb), todas na rota convencional |
| Par longo duplicado | 1 template e 2 inícios, iguais ao par sem duplicação |
| Builder 1.0.0 real com 25 pares não montáveis | 1 → 51 consultas; as 50 leituras de 150 pb entram inteiras |
| `genein run --assembler builder` de ponta a ponta | concluído; coleta com contig, leituras curtas, resgate, restritos, não montadas e manifesto |
| `test_candidate_query_sizes.py` | 11 passaram |
| `make test` completo | 741 + 150 passaram; Bash, compilação Python e JS do painel OK |

**Correções da revisão de 30/11/2026, reproduzidas antes de corrigir:**

| Problema | Reprodução | Correção |
|---|---|---|
| A checagem de RAM e disco contava o tamanho dos FASTQ da amostra | coleta comum bloqueada por "Memória RAM insuficiente", embora a amostra seja lida em fluxo e só guarde as leituras de 20–100 pb | a estimativa conta só o que vai inteiro para a memória: contigs, fragmentos, restritos, não montadas e resgate |
| Fragmento restrito contado duas vezes | 2 consultas, 3 ocorrências aceitas e 1 reunida para um contig e um restrito | o restrito que já chegou pelo FASTA publicado recebe a marca e uma entrada em `restricted_sources`, sem nova ocorrência |
| O coletor recusava o manifesto 0.4.0, que o adaptador aceita | `builder_inputs` levantava erro, o que pararia a coleta | 0.4.0 é aceito sem extras, com o aviso `BUILDER_LEGACY_0_4_0` |
| Linha enganosa no laudo | as 24 leituras não montadas apareciam também como "representadas pela montagem" | o motivo virou `sample_fastq_above_100_not_taken_from_sample`, e o balanço explica que as não montadas entram pelo braço próprio |

**Ensaio de ponta a ponta com o braço recebendo leituras.** Entrada: 167 pares de um genoma sintético de 1.200 pb mais 12 pares de repetições em tandem de 150 pb (unidades de 7 a 13 pb), que o MEGAHIT colapsa em contigs curtos e o Builder declara não montados. Com o QC normal (358/358 leituras passaram no fastp) e `genein run --assembler builder` pelo caminho do painel: o RESUMO do Builder registra 12 pares não montados e "25 = 1 fragmentos + 24 leituras não montadas"; o coletor registra 24 ocorrências `unassembled_read` em 24 consultas, rota longa 25 (o contig e as 24 leituras) e 12 ocorrências `ESPECIFICIDADE_NAO_VALIDADA`; o balanço aparece no `evidence_report.md` com esses números. O A/B com ferramentas reais segue sem diferença na rota curta (30 → 30 candidatos), e sobre esta execução do Builder vai de 1 para 37 consultas.

**Limites.** No primeiro ensaio de ponta a ponta o braço das não montadas recebeu 0 leituras: os pares com `N` usados para impedir a montagem foram removidos antes pelo QC (o fastp descarta leituras com mais de 5 `N`). Esse limite foi superado pelo ensaio com repetições em tandem acima. O limite de 250.000 é uma escolha de engenharia sem medida de tempo de BLAST que o sustente. Nada foi executado em Windows nem em dado biológico real; não há medida de sensibilidade.

## 30/11/2026 — montador Gene-In Builder como opção do Desktop

O braço do Builder existia só nos branches `trabalho/software-builder` e `trabalho/coletor-qualquer-tamanho` do motor, nunca na `main`, e não existia no Desktop. Esta rodada traz **somente o montador**: a mudança do coletor para aceitar leituras de qualquer tamanho, que vem no mesmo branch do motor, ficou de fora por alterar o que entra na análise científica.

**Versão.** O adaptador aceitava apenas 3.0.0b1 e 0.4.0; o Builder publicado é a **1.0.0** (código da 3.0.0rc1, `8574dea`; `main` em `5b507f6`). A 1.0.0 usa a mesma linha de comando da 3.0.0b1 (`run -1 -2 -o [-t]`), então o adaptador passou a tratar as duas como contrato moderno, com o legado 0.4.0 preservado. O commit fixado passou a ser `5b507f6`.

**Defeito corrigido: montagem sempre com uma thread.** `builder.sh` tinha `BUILDER_MOTOR=v1` como padrão e só repassava `-t` com `megahit`. Como a 1.0.0 monta sempre com MEGAHIT, qualquer execução pelo Desktop rodaria com uma thread. O padrão passou a ser `megahit`; `v1` continua aceito para o contrato legado. Correção posterior (revisão de 30/11/2026): esse ensaio chamava o `builder.sh` direto. O roteador passava `BUILDER_MOTOR="${BUILDER_MOTOR:-v1}"` e anulava o novo padrão, então pelo painel as threads continuavam sem chegar ao MEGAHIT. O roteador agora deixa o padrão com o `builder.sh`. O caso `success` do teste do braço, que exigia `v1` sem `-t` e por isso fixava o defeito, passou a pedir `v1` explicitamente, e um caso novo sem `BUILDER_MOTOR` exige `--motor megahit -t 4`; esse caso falha contra o roteador antigo. Medido pelo caminho do painel (`genein run --assembler builder --threads 3`, sem `BUILDER_MOTOR`, Builder real): o manifesto registra `-t 3` e a montagem registra `BUILDER_MOTOR="megahit"`. O painel empacotado em Windows não foi exercitado.

**Defeito corrigido: ferramentas fora do PATH.** O Builder procura `minimap2` e `megahit` no PATH, que durante uma análise é o do ambiente científico, não o do ambiente separado. O adaptador passou a pôr o diretório do Builder à frente do PATH quando as ferramentas estão ao lado dele. Medido: o roteador completou com `PATH` sem o `builder-env`, achando o Builder só por `GENEIN_BUNDLE_DIR`.

**Defeito corrigido: amostra single-end quebrava o braço.** A 1.0.0 monta só leituras pareadas. Com uma amostra single-end, `builder_argv` levantava `ValueError` fora de qualquer tratamento, e o usuário via um traceback de Python, sem registro de proveniência. Agora o adaptador responde com mensagem explícita, grava `BUILDER_STATUS="FAILED"` e sai com código 2, sem acionar outro montador. Achado pela suíte completa, que também mostrou que o teste do braço fixava o padrão `v1` ao proibir `-t` na entrada simples; essa asserção passou a cobrir apenas `--r2` e `--single`, que continuam proibidos.

**Instalação no Desktop.** O instalador do motor clona o repositório privado por Git, o que falha na máquina de quem não tem acesso, e o Desktop não tem terminal. Então: a fonte do Builder (MIT, 196 KB) está embutida em `third_party/genein-builder/`, com o commit em `COMMIT`; `desktop/linux/install-builder.sh` cria o ambiente separado a partir de `third_party/builder-env.linux-64.explicit.txt`; e a tela de ambiente ganhou **Instalar montador Builder…**, com confirmação, disponível só com o ambiente pronto e o painel encerrado.

**Tamanho do ambiente separado.** Medido: `minimap2=2.28` + `megahit=1.2.9` num prefixo com Python 3.11 custam **541 MB**, porque `k8` (dependência do minimap2, usada só pelo `paftools.js`, que o Builder não chama) arrasta `sysroot_linux-64` e `kernel-headers_linux-64`. Fixando `k8=0.2.5`, que não tem essa dependência, o custo cai para **43 MB** e o prefixo completo fica em **223 MB**. O lock registra esse motivo.

**O ambiente científico não muda.** `desktop/environment-recipe.json` não foi tocado e `install-builder.sh` não entra em `recipeSources`: instalar o Builder não gera prefixo novo nem reinstala as dependências existentes. O Builder é procurado em `$GENEIN_BUNDLE_DIR/builder-env`, caminho que o adaptador já previa.

**Proveniência.** Instalado a partir do pacote, o Builder não é um clone Git e o manifesto registra `sem git`, o que fazia o adaptador avisar de divergência de commit a cada execução. O commit empacotado passou a ser lido de `third_party/genein-builder/COMMIT` e reportado como `<commit>+empacotado`; sem esse arquivo, `sem_git` continua visível.

| Verificação (Linux, ferramentas reais) | Resultado |
|---|---:|
| Builder 1.0.0 no exemplo `pcv2_pequeno` | STATUS ok; 14 contigs, 10 fragmentos, conferência fechada |
| Conversão do adaptador sobre essa saída real | 24 registros publicados, 0 descartados |
| `test_builder_adapter.py`, `test_builder_selection.py`, `test_resolve_config.py` | 84 passaram |
| `test_builder_installed.py` com o Builder real (`GENEIN_BUILDER_REAL_BIN`) | 2 passaram |
| `install-builder.sh` executado como o Desktop faria | ambiente criado, `check` reportou 1.0.0 |
| Roteador com o Builder só em `GENEIN_BUNDLE_DIR` | contig publicado, `-t 2`, sem aviso de commit |
| Testes Node do Desktop, com 2 regressões novas do braço | 41 passaram, 11 exigem Windows |
| Testes Python do Desktop | 59 passaram |
| `shellcheck --severity=warning` em todos os `.sh` | sem avisos |
| `make test` completo (engenharia) | 729 + 150 passaram; braço do Builder, Bash, compilação Python e JS do painel OK |

**Limites.** Nada disto foi executado em Windows: a instalação pelo botão, o download dos 223 MB dentro da distribuição WSL e a escolha do Builder pelo painel seguem sem ensaio. Os pares não montados que o Builder entrega continuam sem uso pelo Gene-In, porque o coletor desta versão não os aceita. O filtro próprio do Builder não é acionado por esta integração. Se o Gene-In identifica mais com a saída do Builder do que sem ela continua uma pergunta aberta, não medida, aqui e no repositório do Builder.
## 30/11/2026 — reorganização das rotas do servidor desktop

A análise do Python próprio do Desktop (`desktop/linux`, `desktop/scripts`) não encontrou vulnerabilidade real nem código duplicado. As chamadas `subprocess` usam listas sem shell, e o PID interpolado no comando PowerShell é validado como número. O ponto fraco era `desktop/linux/server.py`: 48% de cobertura, `do_POST` com complexidade E (34) e `do_GET` com D (21).

Primeiro, `desktop/tests/test_routes.py` fixou o código de resposta e o corpo de cada rota desktop (17 testes, aprovados no código anterior). Depois, cada rota virou um método nomeado: `do_POST` despacha por tabela, a leitura do corpo JSON com limite de tamanho ficou em `read_json`, e a conversão de erros de pedido em 400 ficou num decorador. A validação dos arquivos da importação passou para `import_sources`. As mensagens, os limites de tamanho, a ordem das verificações e a comparação exata de `/api/desktop/health` foram mantidos. O import não usado de `tempfile` foi removido.

| Medida | Antes | Depois |
|---|---:|---:|
| Complexidade de `do_POST` / `do_GET` | E (34) / D (21) | A (3) / B (8) |
| Cobertura de `server.py` pelos testes do Desktop | 48% | 63% |
| Cobertura de `desktop/linux` | 68% | 75% |
| Testes Python do Desktop | 59 passaram | 76 passaram |

Ficaram fora, por tratarem de laudo e integridade de dados: `graded_records.annotated` (D), `import_job._import_locked` (C), `registry.Registry.reconcile` (C) e `preflight.check` (C). O código do motor não foi alterado.

## 30/11/2026 — detecção do WSL e remoção da edição manual

**Detecção.** A tela de ambiente pedia **Preparar o Windows** sempre que `wsl --version` falhava, antes mesmo de consultar as distribuições. Instalações antigas do WSL rejeitam `--version` e ainda assim listam distribuições, ou não têm nenhuma. Agora `probeWsl` consulta primeiro `wsl --list --quiet` e classifica a resposta:

| Resposta do WSL | Estado | Ação principal na tela |
|---|---|---|
| Lista com nomes, lista vazia, `WSL_E_DEFAULT_DISTRO_NOT_FOUND` ou código 1 sem texto | WSL disponível | **Preparar / reparar Gene-In Desktop** |
| `wsl.exe` inexistente, `WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED`, `0x8007019e` ou mensagem de WSL não instalado | `wsl-unavailable` | **Habilitar WSL no Windows** |
| Acesso negado, serviço indisponível, virtualização ausente ou tempo esgotado | `wsl-error` | Erro original, **Verificar novamente** e **Salvar diagnóstico** |
| Falha não reconhecida da lista, com `--version` funcionando | Abre a distribuição do Gene-In que já existe e responde à conferência de propriedade; sem ela, `wsl-error` (`listing`) | Erro original, **Verificar novamente** e **Salvar diagnóstico**; a preparação é recusada |
| Falha não reconhecida da lista e de `--version` | `wsl-error` (`unknown`) | Erro original, **Verificar novamente** e **Salvar diagnóstico**, sem oferecer habilitar o WSL |

Os dois casos ambíguos foram endurecidos depois da revisão de 30/11/2026: estado desconhecido não é tratado como WSL disponível nem como WSL ausente. Só a virtualização ausente mantém **Habilitar WSL no Windows**, porque a instalação também liga a Plataforma de Máquina Virtual. O `.coverage` gerado pelo pytest-cov, que tinha entrado no commit, saiu e passou para o `.gitignore`.

A resposta original do WSL entra no diagnóstico uma vez, para que **Salvar diagnóstico** a inclua. O padrão de nomes de mensagem cobre português, inglês e espanhol; os códigos de erro valem para qualquer idioma.

**Edição manual.** Saíram deste repositório os lançadores `.bat`, `LEIA_PRIMEIRO.md`, `bundle/run.bat`, `bundle/wait_for_server.ps1`, `bundle/install_wsl_dependencies.sh`, os empacotadores `scripts/ops/build_release.py`, `build_bundle_wsl.sh` e `test_bundle_wsl.sh` com o teste do empacotador, os lançadores Linux `install_linux.sh`, `run_linux.sh` e `uninstall_linux.sh`, e os guias `docs/installation-reproducibility.md` e `docs/instalacao-do-zero.md`. A seção de recursos e limites passou para `docs/uso-e-bancos.md`, que também é a ajuda exibida no painel. O README, o README em inglês e o guia do Desktop descrevem um único percurso: instalador `.exe`, menu Iniciar, preparação do ambiente e **Abrir Gene-In**. Os componentes usados pela preparação (`bundle/install_wsl.sh`, `install_environment.sh`, `verify_environment.py`, `run.sh`) permanecem, e a receita `desktop/environment-recipe.json` não mudou.

| Verificação (Linux, Node 22, Python 3.13) | Resultado |
|---|---:|
| Testes Node do Desktop, com 6 regressões novas da detecção | 43 passaram, 11 exigem Windows |
| Testes Python do Desktop | 59 passaram |
| Testes JavaScript do painel | 35 passaram |
| `scripts/tests` sem trilhas de otimização | 669 passaram, 16 pulados |
| `tests/` | 150 passaram |
| Tela de preparação renderizada no Chromium com os quatro estados simulados | Uma ação principal por estado |

**Limites.** Os padrões de mensagem foram escritos a partir das mensagens e códigos publicados do WSL, sem um Windows real nesta rodada. Falta testar no PC que apresentou o problema, depois em Windows 11 com WSL e Ubuntu existentes, com WSL sem distribuições e sem WSL, conferindo em cada caso a abertura pelo menu Iniciar, a preparação e, na atualização, os dados do Desktop e as outras distribuições. A verificação empacotada (`verify-production-setup.cjs`) agora espera o rótulo **Habilitar WSL no Windows** e só roda no CI Windows.

## 20/11/2026 — vínculo do laudo e da consulta customizada

As correções do motor (`186f6a6` e `0114677`) foram aplicadas ao Desktop (`240f212` e `589eb50`). A regressão do laudo cobre a abertura da execução acompanhada quando há uma mais recente e a mensagem para um identificador ausente. As 15 regressões do banco customizado cobrem consulta e coleção divergentes, escolha do mesmo prefixo para preparar e analisar, recibos antigos, troca de geração na fila e proteção da geração em uso.

| Verificação | Motor 2.0.0 | Desktop |
|---|---:|---:|
| Mesma seleção de testes Python do painel, do servidor e do contrato de índices | 72 passaram | 73 passaram |
| Suíte JavaScript do painel, incluindo a regressão do laudo | 32 passaram | 35 passaram |
| Contrato do adaptador Desktop | — | 4 passaram |
| Sintaxe Bash de `scripts/ops/db_manager.sh` e `scripts/pipeline/sample_steps.sh` | Válida | Válida |

Os testes Python e Bash rodaram no Ubuntu 24.04 via WSL. Os testes JavaScript rodaram no Node do Windows. A rodada exercitou o código-fonte do painel e o contrato do adaptador com metadados e índices fictícios.

## 19/11/2026 — instalação e retomada em Windows sem WSL

O instalador local do commit `3468742` foi executado em uma VM Hyper‑V com Windows 11 Pro build 26300, sem pacote WSL, com os dois recursos opcionais desabilitados e sem distribuições registradas. O NSIS concluiu com código 0 e criou o atalho. O SHA-256 do instalador foi `ba9cec01fdcb6de4c77a46a4045b5d6dd40732d37f20176162e3dec5612af0bf`.

Os comandos oficiais de instalação do WSL retornaram HTTP 403 quando a cota da API do GitHub se esgotou. O botão **Preparar o Windows** usou o MSI 3.0.5 da Microsoft, verificou seu SHA-256 e sua assinatura e habilitou a Plataforma de Máquina Virtual. A interface pediu o reinício e manteve a preparação das ferramentas bloqueada. Depois do reinício real da VM, o Windows consumiu o `RunOnce`, reabriu o Gene-In e apresentou a próxima etapa. O cenário de recusa do Registro foi exercitado separadamente e manteve a instrução de reinício com reabertura manual. [Instalação do WSL por MSI](https://learn.microsoft.com/windows/wsl/install#offline-install)

O botão **Preparar / reparar Gene-In** criou a distribuição própria, verificou 167 pacotes Conda e liberou o painel. O ensaio abriu o painel e executou 14 binários do ambiente, incluindo BLAST+ 2.17.0, Velvet 1.2.10, SPAdes, metaSPAdes, Bowtie2, SAMtools, fastp, MAFFT e IQ-TREE. Também passaram os 50 testes Node do Desktop, os 34 do painel e os ensaios de recusa de MSI com SHA-256 incorreto ou assinatura inválida.

O NSIS foi exercitado em modo silencioso. A habilitação do WSL partiu da interface em uma sessão de teste pré-elevada. A instalação das ferramentas e a abertura do painel ocorreram em sessão normal. A conversão do BitLocker foi pausada somente no disco da VM de teste para permitir o ensaio com o espaço físico disponível. [Registro do ensaio no Hyper-V](historico/evidencias-0.1.8/instalacao-windows-hyper-v-20261119.json)

## Integração do PR #3 com a candidata 0.1.8

A integração preserva a versão e as proteções de caminhos da 0.1.8, o diário de trabalhos e os workflows de engenharia e ShellCheck. As verificações automáticas do Desktop incluem o pipeline sintético e a janela do executável empacotado. Os uploads do Desktop são manuais porque a execução anterior atingiu a cota de armazenamento; o instalador gera SHA256SUMS.txt junto aos demais manifestos.

No Windows, passaram 49 testes Node do Desktop e 34 do painel. A instalação em perfil Windows limpo e o provisionamento WSL do zero precisam de aceite separado.

## 16/11/2026 — candidata 0.1.8: correções da análise de lançamento

Base: 0.1.7 (`175c967`). Esta rodada foi feita em Linux, sem Electron e sem WSL. Cada mudança está classificada pelo que realmente a exercitou; nenhuma delas foi usada em um Windows com WSL.

| Mudança | Testado nesta rodada (Linux) | Coberto pelo CI Windows (janela empacotada, sem WSL) | Não exercitado: precisa de Windows com WSL |
|---|---|---|---|
| Encerrar sem confirmação do ambiente | Fechamento do canal privado, inclusive ausente ou quebrado. | Carregamento do processo principal. | Diálogo real e cancelamento dos trabalhos pelo ambiente após 30 s. |
| Espaço antes de preparar | Recusa abaixo do piso antes de baixar/importar; aviso; medição indisponível não bloqueia. | Mesmos testes em Windows. | Preparação real em disco quase cheio. Os limites de 4 GB e 12 GB são estimativas. |
| Local dos dados | Padrão inalterado; pasta escolhida recebe o disco virtual; troca recusada depois que o ambiente existe. | Validação com pasta real do Windows. | `wsl --import` em outro disco e uso posterior do ambiente. |
| Não suspender durante trabalhos | Regra de reter e liberar, inclusive em todas as saídas. | Carregamento do processo principal. | Efeito sobre a suspensão do Windows. |
| Diário de trabalhos | Falha de escrita registrada uma vez por período, retomada, diário anterior ilegível ou malformado. | — | Disco cheio real dentro do ambiente. |
| Liberar espaço | Script real em árvore temporária: remove só `env.interrupted.<n>`, ignora links, recusa com lock ocupado; confirmação antes de remover. | Mesmos testes do lado Node. | Execução dentro da distribuição. |
| Preparação visível e retomada da importação | Sintaxe do script da janela. | Janela empacotada: botões, status, diagnóstico e ausência de erros no renderer. | Preparação longa e janela reaberta durante importação real. |
| Backup em disco sem hard link | — | Testes de falha do backup, que continuam exigindo erro em EIO. | Destino FAT32/exFAT real; os códigos EISDIR e ENOSYS acrescentados não foram observados. |
| Pacote sem `docs/desenvolvimento` | Exclusão conferida no arquivo gerado pelo Git; teste de links aprovado. | Construção e conferência do pacote. | — |
| Contrato com o painel | Teste novo: só GET/POST no painel, funções substituídas alcançadas pelo módulo, assinaturas usadas. | — | — |

Resultados locais: 48 testes Node (38 aprovados e 10 pulados, que só rodam em Windows), 54 testes Python com `-W error::ResourceWarning`, ShellCheck sem avisos em todos os scripts rastreados, três testes de links e `make test` aprovados. Na base 0.1.7, dois testes Node falhavam fora do Windows por dependerem de caminhos Windows; passaram a ser pulados fora dele, como os demais do mesmo arquivo, sem alteração do que verificam em Windows. O resultado do CI Windows fica nos checks do commit no GitHub.

Os cinco arquivos da receita guardados por hash não mudaram; `version` permanece 2 e o prefixo de dependências é reutilizado. Nenhum algoritmo, perfil ou limiar foi alterado. Não há ainda registro de uma preparação real com a receita 2.

Continuam sem aceite: habilitação do WSL em Windows limpo pelo aplicativo, análise real pela interface (PhiX e controle negativo), restauração e rollback, remoção da distribuição, assinatura do instalador, proxy institucional, suspensão física e limite de memória do WSL2.

## Rodada da 0.1.5: correções restantes do parecer da 0.1.4

23 testes Node e 32 Python aprovados, com ShellCheck. Os novos testes Windows usam arquivos reais e transporte WSL simulado para verificar falha de publicação, divergência de checksum, cleanup do parcial, preservação de parcial antigo, destino alheio e parcial substituído. Também há testes de reconhecimento por estágio, recibo de movimentação com falha de fsync, .new-* com conteúdo, guarda de receita e prazo de encerramento.

Correções e limites em REVISAO_0_1_5.md. A evidência antiga da 0.1.4 tinha campos declarativos em verify-recovery; esses valores não são uma medição independente da falha de reconhecimento. O verificador desta rodada tenta efetivamente escrever/acessar os diretórios e exige, no diagnóstico do Electron, a falha de movimentação correspondente ao cenário.

| Prova 0.1.5 | Resultado | Evidência |
|---|---|---|
| Node/Windows | 23 testes aprovados, incluindo cinco casos de falha do backup com arquivos Windows reais. | [Node](historico/evidencias-0.1.5/node.txt) |
| Python/Shell | 32 testes aprovados e ShellCheck sem avisos. | [Python/Shell](historico/evidencias-0.1.5/python-shell.txt) |
| WSL | Mesmo prefixo da 0.1.4 reutilizado, pip check e 167 identidades aprovados, abertura/reinício/remontagem/EOF aprovados. | [Runtime](historico/evidencias-0.1.5/runtime.txt) |
| Permissão e reconhecimento pelo Electron | UID 1000, modo do diretório de revisão 0500 e estágio 0000; tentativas efetivas de escrita/acesso negadas. Diagnóstico contém o erro de rename para import-review e seu identificador exclusivo. Painel/importação e lock liberado conferidos. | [Recuperação medida](historico/evidencias-0.1.5/recovery-measured.txt), [diagnóstico](historico/evidencias-0.1.5/diagnostic.txt) |
| Backup normal | Exportação Windows/WSL e checksum aprovados; conteúdo externo de link presente como arquivo regular no TAR. | [Backup](historico/evidencias-0.1.5/backup.txt) |

Essas provas usaram o código em `a56a1dc715df1dabaf9cddf43a012555a140417a`. A candidata final acrescenta estas evidências/documentação; recibo e checks identificam o commit exato, com logs finais de repetição junto do instalador. Três testes de documentação foram aprovados. O pacote de teste tem entrada e diálogos automatizados, não é NSIS instalado. Os cenários de disco cheio real, Windows limpo, suspensão e análise científica/lotes continuam sem aceite nesta rodada.

## Rodada anterior: candidata 0.1.4

### Revisão da 0.1.3

16 testes Node e 30 Python aprovados, com ShellCheck e três testes de documentação. Incluem conexão HTTP aceita sem resposta, timeout/fechamento de stdin, recuperação com erro por estágio, ack sem permissão com health disponível, parcial anterior preservado, TAR interrompido com limpeza, ciclo de link e recuperação de .new-* sem atingir criador vivo.

Correções por achado e limites em REVISAO_0_1_4.md. A receita agora tem versão explícita; a adoção desse identificador criou um prefixo novo uma vez, preservando os anteriores. Os testes abaixo usaram o adaptador em `328e3cad5b99ee9baeba4cdc35b89aa5bfe249e3`; a revisão final acrescenta estas evidências/documentação. Recibo externo e checks do GitHub identificam o commit exato do instalador final; logs de repetição final ficam junto dele. Testes unitários não são apresentados como instalação do produto.

| Ensaio 0.1.4 | Resultado | Evidência |
|---|---|---|
| Node/Python/Shell/documentação | 16 + 30 testes, ShellCheck e três testes de links aprovados. | [Node](historico/evidencias-0.1.4/node.txt), [Python/Shell/docs](historico/evidencias-0.1.4/python-shell-docs.txt) |
| WSL e identidade da receita | Novo prefixo com versão explícita, pip check e 167 identidades conferidas; abertura, reinício/remontagem e EOF aprovados. | [Runtime](historico/evidencias-0.1.4/runtime.txt) |
| Falha real de permissão pelo Electron | Usuário genein sem escrita em data/import-review e sem acesso a um estágio: avisos visíveis, painel autenticado aberto, FASTQ artificial importado, shutdown e lock liberado. Permissões restauradas e artefatos preservados. | [Falha de permissão](historico/evidencias-0.1.4/recovery-permission.txt), [imagem da preparação](historico/evidencias-0.1.4/setup.png) |
| Backup Windows/WSL | TAR exportado e hash conferido; conteúdo de alvo externo de symlink inspecionado como arquivo regular. | [Backup](historico/evidencias-0.1.4/backup.txt) |

O teste de timeout usa 100 ms para provocar e medir a interrupção sem esperar cinco segundos; o controle de produção é de cinco segundos. A injeção de permissão é em distribuição dedicada com usuário comum, além dos testes de erro simulados. O ensaio Electron continua usando entrada de teste e diálogos automatizados, sem instalá-lo via NSIS. Queda física, SIGKILL do backup, disco removido e todos os percursos científicos não foram aprovados nesta rodada.

## Rodada anterior: candidata 0.1.3

### Revisão da 0.1.2

15 testes Node e 26 Python aprovados, além de ShellCheck dos scripts desktop. Incluem stdin privado/EOF para ferramentas, watchdog com duas provas de ausência, compatibilidade HTTP com backend antigo, manifesto truncado, corrida de staging, fsync com falha, reconhecimento persistente de avisos, arquivamento de registros e backup real com alvo de symlink.

O pacote de teste Electron reproduziu uma falha real no carregamento file:// com os fuses restritos. A preparação passou a usar um protocolo próprio limitado a três arquivos. A repetição aprovou CSS/JS/preload, estado dos botões e exportação de diagnóstico pelo IPC real. Ainda não houve instalação NSIS. Captura de imagem indisponível no compositor desta estação foi registrada sem ser confundida com falha funcional.

A resposta por achado está em REVISAO_0_1_3.md. Os registros da rodada 0.1.2 abaixo continuam como evidência histórica, com seus próprios commits e limites.

| Ensaio 0.1.3 executado | Resultado | Evidência |
|---|---|---|
| Node e Python | 15 + 26 testes aprovados; ShellCheck aprovado. | [Node](historico/evidencias-0.1.3/node.txt), [Python/Shell](historico/evidencias-0.1.3/python-shell.txt) |
| Carregamento anterior file:// | Falha reproduzida ERR_FILE_NOT_FOUND no pacote com fuses restritos. Não é um aceite aprovado. | [Falha inicial](historico/evidencias-0.1.3/electron-file-failure.txt) |
| Preparação corrigida no Electron | CSS, JS, preload, estado dos botões e exportação de diagnóstico por IPC aprovados. A primeira repetição sem painel não conseguiu capturar a imagem no compositor; isso foi registrado separadamente. | [Janela corrigida](historico/evidencias-0.1.3/electron-ui.txt) |
| Electron + backend atual | Painel autenticado, FASTQ artificial importado pelos botões reais e encerramento aprovados; sem erros registrados no renderer. Captura de tela disponível nesta repetição. | [Percurso atual](historico/evidencias-0.1.3/electron-current-backend.txt), [imagem](historico/evidencias-0.1.3/setup.png) |
| Electron + backend 0.1.1 | Fonte antiga reproduzida com SHA fdd67649…, aviso artificial de interrupção exibido, painel e importação aprovados apesar da rota ack ausente; shutdown liberou lock. | [Compatibilidade legada](historico/evidencias-0.1.3/electron-legacy.txt) |
| Ambiente e receita | Novo prefixo criado pela inclusão da receita na identidade; pip check, 167 identidades, abertura, reinício/remontagem e EOF com grace period aprovados. Prefixo anterior preservado. | [Runtime](historico/evidencias-0.1.3/runtime.txt) |
| Backup Windows/WSL | Exportação e hashes aprovados; TAR inspecionado contém bytes de arquivo externo apontado por symlink, como arquivo regular. | [Backup](historico/evidencias-0.1.3/backup.txt) |

Estes ensaios de runtime usaram o adaptador em `c6e226fd28915812caf6049100567bed45fad77b`; os ajustes posteriores até a candidata final são nos verificadores e na documentação. O recibo externo identifica o commit exato do instalador final. Os logs finais de construção/repetição e os checks desse commit ficam junto do recibo e no GitHub. A receita de CI agora inclui a janela empacotada com seus fuses e IPC real, sem WSL, além dos testes anteriores.

O pacote de teste usa uma entrada adicional que automatiza os diálogos; o código de main/preload/UI é o mesmo do produto. Esse executor não entra no instalador entregue, com ausência conferida em verify-package.cjs. Não houve instalação NSIS nem teste humano dos seletores nativos. Importações e dados usados foram inteiramente artificiais; não constituem equivalência científica.

## Rodada anterior: 0.1.2

Estado: candidata de engenharia, com correções após a revisão independente da 0.1.1 (`4954fb4`). Não representa aceite do produto completo ou equivalência científica.

## Executado e registrado

| Verificação | Resultado e alcance | Evidência |
|---|---|---|
| Node | 13 testes aprovados: políticas, descoberta WSL, identidade de dependências, estado, autenticação e empacotamento TAR. | [node.txt](historico/evidencias-0.1.2/node.txt) |
| Python | 17 testes aprovados, incluindo sessão HTTP, recuperação de importação após SIGKILL, manifesto já concluído, reconhecimento de avisos, canal stdin e cancelamento de grupo com neto sem atingir grupo alheio. | [python-shell-docs.txt](historico/evidencias-0.1.2/python-shell-docs.txt) |
| Shell e documentação | ShellCheck dos scripts desktop sem avisos; três testes de links de documentação aprovados. | [python-shell-docs.txt](historico/evidencias-0.1.2/python-shell-docs.txt) |
| Distribuição WSL realmente nova | Ubuntu Base 24.04.5, imagem com checksum fixado e marcador inserido antes da importação real. Preparação completa, 167 identidades Conda conferidas, pip check aprovado, `/home/genein` pertencente a genein e backend autenticado com HOME correto. | [fresh-distro.txt](historico/evidencias-0.1.2/fresh-distro.txt) |
| Reinício da distribuição | Após fechamento normal do backend, somente a distribuição de teste foi terminada e aberta novamente. Remontagem e health aprovados; encerramento por EOF de stdin retornou código zero. | [fresh-distro.txt](historico/evidencias-0.1.2/fresh-distro.txt) |
| Importação artificial | 544.320.000 bytes FASTQ, compressão nível 6, integridade conferida e nenhum staging restante. Não é um ensaio de dezenas de GB ou dados científicos. | [volume.txt](historico/evidencias-0.1.2/volume.txt) |
| Inventário Linux | Pacotes de sistema efetivamente instalados na distribuição nova. O inventário não equivale a um lock reproduzível de apt nem a uma SBOM completa. | [system-packages.tsv](historico/evidencias-0.1.2/system-packages.tsv) |

O primeiro ensaio em uma outra distribuição nova encontrou falha fatal do Python ao encerrar com uma thread bloqueada no leitor bufferizado de stdin. Seu [log foi preservado](historico/evidencias-0.1.2/primeiro-ensaio-falhou.txt); os rótulos PASS emitidos por aquela primeira versão do verificador não constituem aceite. O leitor passou a usar `os.read`, o verificador passou a exigir código de saída zero e todo o percurso foi repetido em outra distribuição nova. O log `fresh-distro.txt` é a repetição aprovada.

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

## 14/11/2026 — revisão parcial da 0.1.7 para Windows

Base `5418bf9`; correções de Desktop e empacotamento selecionadas da candidata `c5f3d26` (PR #3). A revisão preserva o código do motor da base e os workflows de engenharia e ShellCheck.

| Cenário | Estado desta rodada |
| --- | --- |
| Preparação WSL, testes unitários e política de caminhos | Validação local por Node/Python e checks do PR. |
| Pacote Windows, identidade da fonte e abertura do executável | O recibo CANDIDATO.json identifica o SHA exato. A verificação do pacote e a abertura do executável usam a construção desse SHA. |
| Reinstalação via NSIS e reinício do Windows | Aprovados para abertura da tela de preparação com o perfil existente. Ver registros de 14 e 15/11 abaixo. |
| Tabela B0, PhiX e controle negativo pela interface | Sem resultados nesta revisão. As mudanças na regra competitiva, no resgate e no remapeamento ficaram fora do diff. |
| Restauração, rollback e schema | Fora da entrega 0.1.7. A exportação TAR e o SHA-256 preexistentes continuam disponíveis. |

No GitHub Actions, os checks de PR selecionam o SHA da ponta do PR. O upload do instalador fica no job opcional acionado manualmente, com retenção de três dias.


### 14/11/2026 — abertura e reabertura do pacote do PR #4

Instalador Windows x64 do commit `1814af5eb7988bcca50ee7d58c65aafa0ca8829b`, SHA-256 `8d420a498214efe90a5558cb823ec0e1cbc27bfd8f846ae9a10475c1ed8072c3`. O executável extraído do NSIS abriu duas vezes na VM-TESTE, na tela de preparação, em um perfil de dados inicialmente vazio. `app.asar` e `source.tar` coincidiram com os hashes do recibo. Na segunda abertura, a identidade WSL do perfil persistiu. O ambiente de análise do perfil não foi provisionado.

| Cenário | Resultado |
| --- | --- |
| Primeira abertura em perfil vazio | Aprovada. |
| Encerrar e abrir novamente o aplicativo | Aprovado, com a mesma identidade de runtime. |
| Instalação via NSIS e reboot do Windows | Exercitados na rodada seguinte com o perfil existente. Neste ensaio, o perfil vazio foi exercitado por extração do pacote. |
| `make test-operational`, PhiX e controle negativo pela interface | Não executados nesta rodada. |


### 14/11/2026 — reinstalação pelo NSIS na VM-TESTE

O Gene-In existente foi encerrado pelo menu e liberou o lock do backend. O desinstalador e o instalador NSIS de `1814af5eb7988bcca50ee7d58c65aafa0ca8829b` concluíram em modo silencioso para o usuário atual. A pasta de dados e a distribuição WSL existentes foram preservadas. O hash de `runtime.json` ficou igual durante a desinstalação e a instalação. O `build.json` instalado identifica o commit do recibo e o SHA-256 do `app.asar` confere.

A primeira abertura pelo executável instalado chegou à tela de preparação às 19h23 em Brasília, com HTML, CSS e JavaScript servidos pelo protocolo do aplicativo.

### 15/11/2026 — abertura após reinício do Windows

A VM-TESTE iniciou às 15h37 (Brasília). Após o logon, o executável instalado abriu a janela **Gene-In — Preparação** às 15h38. O log do processo novo registrou o carregamento de HTML, CSS e JavaScript, seguido de `setup-loaded`, sem erros de inicialização observados nessa abertura. O `build.json` e o SHA-256 do `app.asar` instalado conferiram com o recibo do commit `1814af5eb7988bcca50ee7d58c65aafa0ca8829b`.

O aceite cobre a reinstalação pelo NSIS e a abertura após reboot com os dados existentes. O provisionamento WSL do zero e a execução de análises ficaram fora deste ensaio.

### Recibo individual no Histórico da candidata 0.1.8

A cópia de código registra o recibo individual no snapshot e oferece o download pelo Histórico quando o arquivo existe. O teste com arquivos fictícios conferiu os bytes e o SHA-256 no manifesto. Uma execução sem recibo continua aparecendo sem esse link. O teste do adaptador de estado parcial passou separadamente. A alteração aguarda verificação na interface de um instalador recompilado.
