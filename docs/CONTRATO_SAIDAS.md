# Contrato de saídas

Este documento fixa a leitura das saídas. Não altera limiar, perfil, classificação nem a lista de candidatos. Códigos internos antigos permanecem no JSON para compatibilidade. Relatório e interface não os exibem como alegação biológica.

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
| `REVIEW` / `WEAK_RECOVERABLE` | mesma tabela | candidato que permanece para auditoria humana | descarte silencioso |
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

Precedente de leitura, não resultado deste programa: CheckV separa vírus não determinado; geNomad pode registrar `fdr` como `NA`. A regra local é a mesma ideia: indisponível não é zero.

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

## Melhor hit

Onde o relatório mostra um melhor hit, a ordenação existente é bitscore, depois e-value, depois identidade. São escores de ranqueamento, não probabilidade. O contrato não cria coluna nova na tabela científica. Empate explícito do melhor hit não é um campo já gravado; ver a lista de melhorias fora deste PR.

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

`fragment_recovery_20_100_v1` é política declarada. `short_fragment_mode_*`, `short_fragment_blast_*` e `read_rescue_*` separam solicitado, executado e não verificado, com motivo. Solicitado não é executado.

`validation_domain` no JSON e no relatório é a frase `PENDENTE DE DECISÃO DO AUTOR`, mais o texto do que não foi decidido.

## Domínio e comparadores

Os campos de domínio estão em [validacao.md](validacao.md). Não há valor sugerido.

Nota de comparador, não resultado do Gene-In: alinhamentos de nucleotídeo menores que 36 pb são filtrados no pipeline descrito pela ajuda do CZ ID; o Kraken 2 com k = 35 não classifica sequência mais curta que k. Com o padrão, não é comparador para 20–34 pb. Este repositório não declara outra ferramenta como validação dessa faixa e não alega conformidade com o Manual Terrestre da WOAH.
