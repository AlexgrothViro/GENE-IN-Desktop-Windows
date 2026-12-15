# Contrato de saídas

Este documento fixa a leitura das saídas. Não altera limiar, perfil, classificação nem a lista de candidatos. Códigos internos antigos permanecem no JSON para compatibilidade. Relatório e interface não os exibem como alegação biológica.

[Guia de leitura dos resultados](leitura-dos-resultados.md) · [Pendências científicas](validacao.md)

## Níveis de leitura

A ordem é fixa: candidato, atribuição, suporte observado, confirmação externa.

| Nível | O que pode aparecer | Quem emite |
|---|---|---|
| Candidato | Sequência alinhada ao catálogo informado, disponível para revisão humana | Gene-In |
| Atribuição | Rótulo ou táxon já presente no catálogo ou no título da referência, restrito aos hits reportados | Gene-In, só nesse catálogo |
| Suporte observado | Templates, inícios ou cobertura quando o estado da métrica é medido | Gene-In, só se o módulo rodou |
| Confirmação externa | Ensaio ortogonal, fora deste programa | Não é emitida pelo Gene-In |

Sem controle negativo, a leitura fica em candidato ou atribuição. O estado já existente `UNCONTROLLED` significa isso. Não é um portão novo e não muda a lista de candidatos.

## Códigos internos e o nível correspondente

| Código interno | Onde vive | Nível de leitura | Não significa |
|---|---|---|---|
| `EVIDENCE_RECOVERED` | `analysis_outcome` | candidato | identificação, presença do alvo na amostra, confirmação externa |
| `NO_EVIDENCE_RECOVERED` | `analysis_outcome` | nenhum candidato acima do limiar nesta análise | alvo fora da amostra, resultado negativo biológico |
| `NOT_EVALUABLE` | `analysis_outcome` em falha | não avaliado | falso negativo |
| `DETECTED` | `evidence_level` | candidato para revisão humana | espécie, presença, causa |
| `NO_SIGNAL` | `evidence_level` | sem candidato nesta análise | exclusão do alvo |
| `CANDIDATOS_PARA_REVISAO` | rótulo exibido | candidato | identificação |
| `ACTIONABLE` e classes `STRONG`, `MODERATE`, `STRONG_DIVERGENT` | coluna de compatibilidade na tabela clássica | candidato exportado para revisão | alegação biológica; o relatório não mostra o código cru |
| `REVIEW` / `WEAK_RECOVERABLE` | mesma tabela | candidato que permanece para revisão humana | descarte silencioso |
| `UNLABELED` | categoria | candidato sem rótulo aplicado | táxon decidido |
| `PANEL_TAXON_PREFERRED` | `taxonomic_status` | atribuição só entre hits rotulados reportados | espécie |
| `NOT_EVALUATED` | qualificação, suporte, cobertura, especificidade | não avaliado | zero medido |

## Estados da execução

Os nomes novos são leitura. Os campos gravados não foram renomeados.

| Leitura | Campo existente | Não significa |
|---|---|---|
| `COMPLETED` | `execution_status=done` e recibo `completed` | domínio decidido ou confirmação externa |
| `COMPLETED_WITH_WARNINGS` | `done_with_warning` | falha biológica |
| `FAILED` | `failed` | candidato negativo |
| não avaliado | `analysis_outcome=NOT_EVALUABLE` quando a execução falha | falso negativo |

Falha operacional permanece `NOT_EVALUABLE`. Não vira “nenhum candidato” biológico.

`failure_type` possível: `INPUT_INVALID`, `DEPENDENCY_MISSING`, `CONFIG_INVALID`, `TOOL_FAILURE`, `ARTIFACT_INVALID`, `CANCELLED`, `CANCELLATION_FAILED`, `UNKNOWN`, `MEMORY_EXHAUSTED`, `PROCESS_KILLED`, `PROCESS_TERMINATED`.

| Campo | Significado | Unidade | Denominador | Estados | Não significa |
|---|---|---|---|---|---|
| `failure_type` | classe da falha | execução | a corrida que falhou | a lista acima | causa biológica |
| `failed_stage` | estágio em que a falha foi registrada | estágio | a mesma corrida | ids de estágio do Evidence | que etapas anteriores processaram FASTQ quando a entrada foi direta no runner |
| `failed_command` | comando ou preflight que disparou a falha | texto | a mesma corrida | texto não vazio | o builtin `false` como se fosse o BLAST |

Labels ausentes no banco composto, no runner, gravam `INPUT_INVALID`, estágio `initial_blast` e comando com `subject-labels`. O ponto de saída e o código de saída não mudam: a falha continua antes da busca, com saída diferente de zero.

`UNKNOWN` continua o valor inicial até um ramo escrever outro tipo. Não é, por si, “BLAST não correu”.

## Métricas

Vocabulário de leitura: `MEASURED`, `NOT_EVALUATED`, `NOT_APPLICABLE`. O JSON guarda os estados já existentes e o valor numérico só quando a medição ocorreu. Métrica não medida é `null` com o estado, nunca `0` por omissão. Zero numérico só permanece quando o estado diz que a medição ocorreu, por exemplo suporte `SUPPORT_AVAILABLE` ou cobertura `AVAILABLE` / `INSUFFICIENT_COVERAGE`.

Precedente de leitura, não resultado deste programa: no CheckV, `Not-determined` é a faixa de qualidade usada quando a completude não pode ser estimada. O geNomad calcula `fdr` só com a calibração de escore ligada, e essa calibração vem desligada por padrão. A regra local é outra: métrica não medida fica nula, não zero.

| Estado de leitura | Estados já gravados | Valor |
|---|---|---|
| `MEASURED` | `SUPPORT_AVAILABLE`, `AVAILABLE`, `COVERAGE_AVAILABLE`, `INSUFFICIENT_COVERAGE` | número, inclusive zero se a medição deu zero |
| `NOT_EVALUATED` | `NOT_EVALUATED`, `COVERAGE_UNAVAILABLE`, qualificação não feita | `null` |
| `NOT_APPLICABLE` | reservado para quando a métrica não se aplica à entrada | não é zero; o código atual ainda não renomeia estados para este token |

| Campo | Significado | Unidade | Denominador | Estados | Não significa |
|---|---|---|---|---|---|
| `candidate_count` | tamanho da lista de candidatos | candidato | a amostra nesta análise | inteiro ≥ 0 | sensibilidade |
| `promotion_eligible_candidate_count` | elegíveis à promoção | candidato | a mesma lista | `null` enquanto `qualification_status=NOT_EVALUATED` | zero elegível medido |
| `qualifying_loci` | loci qualificados | locus | a mesma lista | `null` no mesmo caso | loci reprovados |
| `unique_templates`, `distinct_starts`, `proper_pair_templates` | suporte por reads | template ou início | loci com suporte medido | número se `MEASURED`; `null` se não | profundidade da amostra inteira |
| `breadth_1x`, `breadth_3x`, `median_depth_covered`, `max_window_depth_fraction` | cobertura por reads | fração ou profundidade no locus | referência/locus coberto | número se `MEASURED`; `null` se não | genoma único somando referências |
| `total_nonredundant_reference_bp` | união de posições alinhadas | base na referência | referência/segmento com intervalos | número se o estado da cobertura de referência não é `NOT_EVALUATED`; senão `null` | origem biológica |
| `qualification_status` | se a qualificação científica rodou | amostra | a análise | `NOT_EVALUATED` neste classificador | aprovação |

O Gene-In não estabelece táxon novo e não estima completude de genoma.

## Melhor hit

São escores de ranqueamento, não probabilidade. A ordenação não foi alterada. Cada relatório usa a regra que já tinha:

| Relatório | Ordenação que o código aplica | Onde |
|---|---|---|
| Resumo clássico e FASTA de contigs | classe, identidade ajustada, bitscore, cobertura da query, e-value | `export_hit_contigs.py` e a frase em `report_minimal.sh` |
| Resgate de reads | maior bitscore por qseqid, entre os que passam o filtro | `filter_rescue_reads.py` |
| Tabela do relatório Evidence | maior bitscore entre HSPs elegíveis do locus, só para a linha exibida | `report_details.py` |

Empate explícito do melhor hit não é campo gravado.

## Coluna de máquina no TSV de contigs

`confidence_tier` em `*_hit_contigs_summary.tsv` e no cabeçalho FASTA continua com os códigos internos, entre eles `ACTIONABLE`. É código de máquina para compatibilidade. A coluna `reading_label` traz a leitura: candidato para revisão humana, ou candidato para revisão humana. O relatório em Markdown não repete o código.

## Proveniência

`provenance.json` já traz `software_version` e `source_commit` na raiz. São a versão do programa e o commit registrado, não o contrato Evidence `2.0.0-alpha.2` (`pipeline_version`).

O banco, quando a ligação fecha, traz caminho, `generation_id`, SHA-256 do FASTA fonte e SHA-256 do manifesto. `accession.version` só entra se o manifesto de geração já tiver o campo. Caso contrário fica `não verificado`. Taxonomia não é inferida.

Cada parâmetro de busca tem valor, texto de origem e `*_origin_code`.

Códigos de origem, convenção deste projeto, sem norma externa que os prescreva:

| Código | Uso neste PR | Não significa |
|---|---|---|
| `DEFAULT` | não é emitido: o manifesto atual não separa padrão de escolha do usuário | que o número coincidente com um padrão seja, por isso, o padrão |
| `USER` | não é emitido, pelo mesmo motivo | pedido do operador |
| `PRESET` | roteador interno quando ele de fato executou e os números são os do perfil do roteador | preset de outro programa |
| `EXTERNAL_UNVERIFIED` | ligação ausente, ou valor lido do manifesto sem classe DEFAULT/USER/PRESET | que a busca externa não ocorreu |
| `ADVISOR_RECOMMENDED` | reservado; não é emitido | recomendação de revisor |

`blast_search_complete=false` significa que o roteador interno do Evidence não executou a busca. Não significa que uma busca externa deixou de ocorrer. Leia `blast_router_executed`, `blast_execution_locus` e `blast_external_search_provenance`.

`blast_parameter_source=external_manifest_path_size_sha256` só aparece quando caminho, tamanho e SHA-256 do TSV coincidem com o manifesto. `path_matched_unverified` significa que só o caminho coincidiu, ou que o manifesto não tem SHA-256: os parâmetros da busca não são copiados. O nome antigo `external_search_profile_manifest_verified` não é mais emitido. `*_origin_code=EXTERNAL_UNVERIFIED` continua dizendo que DEFAULT, USER ou PRESET não foram provados, mesmo quando o arquivo do TSV foi conferido.

`fragment_recovery_20_100_v1` é política declarada. Solicitado não é executado.

## Campos de proveniência

| Campo | Significado | Unidade | Denominador | Estados | Não significa |
|---|---|---|---|---|---|
| `software_version` | versão do programa no recibo | texto | a execução | string | contrato Evidence |
| `source_commit` | commit registrado | hash | a execução | string | que a main pública seja esse commit |
| `blast_execution_locus` | onde a busca que o Evidence vê foi feita | execução | a corrida | `external_tsv`, `internal_router` | identificação |
| `blast_router_executed` | se o roteador interno rodou | execução | a corrida | `true`, `false` | que a busca externa não ocorreu |
| `blast_search_complete` | conclusão do roteador interno | execução | a corrida | `true`, `false` | busca externa ausente |
| `blast_external_search_provenance` | ligação do TSV externo ao manifesto | arquivo | o TSV de contigs | `verified_path_size_sha256`, `path_matched_unverified`, `unverified` | escolha DEFAULT/USER/PRESET |
| `blast_tsv_size_manifest` / `blast_tsv_size_observed` | tamanho do TSV | byte | o arquivo | número ou `não verificado` | número de hits |
| `blast_tsv_sha256_manifest` / `blast_tsv_sha256_observed` | hash do TSV | SHA-256 | o arquivo | hex ou `não verificado` | hash do banco |
| `blastn_word_size`, `blast_evalue`, `blast_task` | parâmetro copiado só após a conferência | o parâmetro | a busca ligada | valor ou `não verificado` | parâmetro padrão inventado |
| `blast_database` | caminho do banco no manifesto ligado | caminho | o banco da busca | caminho ou `não verificado` | nome configurado `DB` |
| `blast_database_generation_id` | geração lida do manifesto | texto | o manifesto de geração | valor ou `não verificado` | versão de accession |
| `blast_database_source_fasta_sha256` | hash do FASTA fonte | SHA-256 | o FASTA declarado | hex ou `não verificado` | hash do TSV |
| `blast_database_taxonomy` | taxonomia só se o manifesto já traz | texto | o manifesto | texto ou `não verificado` | táxon novo |
| `blast_database_accession_version` | accession.version só se o manifesto já traz | accession.version | o manifesto | texto ou `não verificado` | accession inferida do FASTA |
| `*_origin_code` | classe de quem escolheu o valor | código | o parâmetro | `EXTERNAL_UNVERIFIED` ou `PRESET` no roteador interno executado | que o número seja desconhecido |

## Braço curto

| Campo | Significado | Unidade | Denominador | Estados | Não significa |
|---|---|---|---|---|---|
| `short_fragment_mode_requested` | se o modo foi pedido | execução | a amostra | `true`, `false`, `não verificado` | que o BLAST curto rodou |
| `short_fragment_mode_executed` | se houve FASTA curto com conteúdo ligado | execução | a amostra | `true`, `false`, `não verificado` | recuperação de 20–100 pb demonstrada |
| `short_fragment_mode_state` | leitura do par anterior | execução | a amostra | `executed`, `skipped`, `requested`, `não verificado` | política `fragment_recovery_20_100_v1` |
| `short_fragment_mode_reason` | motivo do estado | texto | a amostra | frase | limiar novo |
| `short_fragment_blast_requested` | se o BLAST curto foi pedido | execução | a amostra | `true`, `false`, `não verificado` | execução |
| `short_fragment_blast_executed` | se o TSV curto tem conteúdo | execução | a amostra | `true`, `false`, `não verificado` | hit biológico |
| `short_fragment_blast_state` | leitura do par | execução | a amostra | os mesmos de `mode_state` | braço demonstrado |
| `short_fragment_blast_reason` | motivo | texto | a amostra | frase | parâmetro efetivo |
| `read_rescue_requested` | se o fluxo solicitou resgate | execução | a amostra | `true`, `false`, `não verificado` | que o FASTA exista |
| `read_rescue_executed` | se o FASTA de resgate tem conteúdo | execução | a amostra | `true`, `false`, `não verificado` | candidato promovido |
| `read_rescue_state` | leitura do par | execução | a amostra | `executed`, `skipped`, `requested`, `não verificado` | resgate implícito |
| `read_rescue_reason` | motivo observado pelo fluxo | texto | a amostra | frase | motivo inventado na ausência da flag |
| `short_arm_executed` | verdadeiro se algum dos três executou | execução | a amostra | `true`, `false`, `não verificado` | que os três tenham rodado |
| `candidate_recovery_policy` | nome declarado | texto | a execução | `fragment_recovery_20_100_v1` ou `legacy_query_input` | execução do braço |
| `candidate_recovery_policy_role` | papel desse nome | texto | a execução | `politica_declarada` | resultado |

## Domínio de validação na saída

| Campo | Significado | Unidade | Denominador | Estados | Não significa |
|---|---|---|---|---|---|
| `validation_domain` | frase fixa do domínio ainda não decidido | texto | a execução | `PENDENTE DE DECISÃO DO AUTOR` | domínio preenchido |
| `validation_domain_not_evaluated` | lista do que esta execução não decide | texto | a execução | a frase dos oito campos | que esses campos tenham sido medidos |

## Leitura de documento antigo e RPM de lote

Documento gerado por `0694ec6` tem schema `2.0` e não tem `metrics.unavailable_metric_encoding`. Nesse caso o validador aceita `0` em métrica não medida como placeholder antigo. Documento novo grava `unavailable_metric_encoding=null` e recusa esse `0`. A lista de candidatos não muda.

No coletor de lote, `rpm_post_qc` era `0.00000000` quando `unique_templates` vinha do placeholder. Agora, template não medido (`null`) produz `NA`. Denominador pós-QC medido como zero continua erro. `NA` não é zero medido.

## Notas sobre comparadores

Não são resultado do Gene-In. A ajuda do CZ ID descreve filtro de alinhamentos de nucleotídeo menores que 36 pb. O manual do Kraken 2 registra k = 35 e que sequência mais curta que k não é classificada. Com esse padrão, Kraken 2 não é comparador para 20–34 pb. O sumário do Manual Terrestre da WOAH lista o capítulo 1.1.7 (maio de 2016) como normas de sequenciamento de alto rendimento, bioinformática e genômica computacional, e o 1.1.6 como validação de ensaios. Este repositório não alega conformidade.
